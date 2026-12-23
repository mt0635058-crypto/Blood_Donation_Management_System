"""Staff workflows backed by the project database."""

from datetime import date, datetime

from flask import Blueprint, jsonify, request, session

from workflow_rules import (
    OPEN_REQUESTS, REQUEST_TRANSITIONS, BOOKING_TRANSITIONS, DONATION_TRANSITIONS,
    lock_request, lock_donor, require_approved, booking_context, reopen_after_cancel, booking_capacity,
)

staff = Blueprint("staff_workflows", __name__, url_prefix="/api")


def iso_values(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: iso_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [iso_values(item) for item in value]
    return value


def create_staff_workflows(db_cursor, api_error):
    def authorize(cursor, roles):
        user_id = session.get("user_id")
        if not user_id:
            raise api_error("Authentication required.", 401)
        cursor.execute("SELECT user_role FROM users WHERE User_ID=%s", (user_id,))
        row = cursor.fetchone()
        if not row or row["user_role"] not in roles:
            raise api_error("Access denied.", 403)
        return user_id, row["user_role"]

    def payload():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise api_error("A JSON object is required.")
        return data

    @staff.get("/staff/medical-forms")
    def pending_forms():
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Medical Staff"})
            cursor.execute(
                "SELECT m.* FROM medical_form m WHERE m.Review_Status='Pending' "
                "AND m.Form_ID=(SELECT MAX(m2.Form_ID) FROM medical_form m2 WHERE m2.Donor_ID=m.Donor_ID) ORDER BY m.Form_ID"
            )
            return jsonify({"forms": cursor.fetchall()})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/medical-forms/<int:form_id>")
    def review_form(form_id):
        decision = payload().get("decision")
        if decision not in ("Approved", "Rejected"):
            raise api_error("Choose Approved or Rejected.")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Medical Staff"})
            cursor.execute("SELECT Donor_ID FROM medical_form WHERE Form_ID=%s", (form_id,))
            row = cursor.fetchone()
            if not row:
                raise api_error("Form not found.", 404)
            donor = lock_donor(cursor, row["Donor_ID"], api_error)
            latest = donor["latest_form"]
            if not latest or latest["Form_ID"] != form_id or latest["Review_Status"] != "Pending":
                raise api_error("Only the latest pending form can be reviewed.", 409)
            cursor.execute(
                "UPDATE medical_form SET Review_Status=%s WHERE Form_ID=%s AND Review_Status='Pending'",
                (decision, form_id),
            )
            if cursor.rowcount != 1:
                raise api_error("Pending form not found.", 409)
            connection.commit()
            return jsonify({"formId": form_id, "reviewStatus": decision})
        finally:
            cursor.close()
            connection.close()

    @staff.get("/requests/<int:request_id>/responses")
    def list_responses(request_id):
        connection, cursor = db_cursor(dictionary=True)
        try:
            user_id, role = authorize(cursor, {"Requester", "Coordinator"})
            cursor.execute("SELECT Requester_ID FROM blood_request WHERE Request_ID=%s", (request_id,))
            row = cursor.fetchone()
            if not row or (role == "Requester" and row["Requester_ID"] != user_id):
                raise api_error("Request not found.", 404)
            cursor.execute(
                "SELECT Response_ID, Donor_ID, Response_Status, Response_Date FROM donor_response WHERE Request_ID=%s",
                (request_id,),
            )
            return jsonify({"responses": iso_values(cursor.fetchall())})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/requests/<int:request_id>/status")
    def request_status(request_id):
        data = payload()
        status = data.get("status")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            req = lock_request(cursor, request_id, api_error)
            if not isinstance(status, str) or status not in REQUEST_TRANSITIONS.get(req["Request_Status"], set()):
                raise api_error("Invalid request status transition.", 409)
            cursor.execute(
                "SELECT b.Booking_Status, b.Donation_Status FROM booking b "
                "JOIN donor_response r ON r.Response_ID=b.Response_ID WHERE r.Request_ID=%s FOR UPDATE",
                (request_id,),
            )
            bookings = cursor.fetchall()
            if status == "Approved" and (not req["Required_Date"] or req["Required_Date"] < datetime.now().date()):
                raise api_error("An expired request cannot be approved.", 409)
            if status == "Processing" and not any(b["Booking_Status"] == "Confirmed" for b in bookings):
                raise api_error("A confirmed booking is required.", 409)
            if status == "Cancelled" and any(
                b["Booking_Status"] in ("Pending", "Confirmed") and b["Donation_Status"] != "Cancelled"
                for b in bookings
            ):
                raise api_error("Resolve active bookings before cancelling the request.", 409)
            if status == "Completed":
                if data.get("confirmFulfilled") is not True:
                    raise api_error("Confirm that the requested quantity has been fulfilled.", 400)
                if not any(b["Booking_Status"] == "Confirmed" and b["Donation_Status"] == "Completed" for b in bookings):
                    raise api_error("A completed donation is required.", 409)
                if any(b["Booking_Status"] == "Pending" or
                       (b["Booking_Status"] == "Confirmed" and b["Donation_Status"] in ("Not_Started", "In_Progress"))
                       for b in bookings):
                    raise api_error("Resolve outstanding bookings before completing the request.", 409)
            cursor.execute("UPDATE blood_request SET Request_Status=%s WHERE Request_ID=%s", (status, request_id))
            connection.commit()
            return jsonify({"id": request_id, "status": status})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/responses/<int:response_id>/status")
    def response_status(response_id):
        status = payload().get("status")
        if status != "Rejected":
            raise api_error("Only the donor can accept a request.", 400)
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            cursor.execute("SELECT Request_ID, Donor_ID FROM donor_response WHERE Response_ID=%s", (response_id,))
            link = cursor.fetchone()
            if not link:
                raise api_error("Response not found.", 404)
            req = lock_request(cursor, link["Request_ID"], api_error)
            if req["Request_Status"] not in OPEN_REQUESTS:
                raise api_error("The request is not open.", 409)
            cursor.execute(
                "UPDATE donor_response SET Response_Status=%s WHERE Response_ID=%s AND Response_Status='Pending'",
                (status, response_id),
            )
            if cursor.rowcount != 1:
                raise api_error("Pending response not found.", 409)
            connection.commit()
            return jsonify({"responseId": response_id, "status": status})
        finally:
            cursor.close()
            connection.close()

    @staff.post("/staff/bookings")
    def create_booking():
        data = payload()
        response_id = data.get("responseId")
        try:
            appointment = datetime.fromisoformat(data.get("appointment", ""))
            if appointment.tzinfo or appointment <= datetime.now():
                raise ValueError
        except (ValueError, TypeError):
            raise api_error("Provide a future local appointment date and time.")
        if type(response_id) is not int or response_id < 1:
            raise api_error("A valid response ID is required.")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            cursor.execute("SELECT Request_ID, Donor_ID FROM donor_response WHERE Response_ID=%s", (response_id,))
            link = cursor.fetchone()
            if not link:
                raise api_error("Response not found.", 404)
            req = lock_request(cursor, link["Request_ID"], api_error)
            donor = lock_donor(cursor, link["Donor_ID"], api_error)
            require_approved(donor, api_error, available=True)
            if req["Request_Status"] not in OPEN_REQUESTS or not req["Required_Date"] or appointment.date() > req["Required_Date"]:
                raise api_error("The request is closed or the appointment is after its required date.", 409)
            if donor["Blood_Type"] != req["Blood_Type"] or donor["City"] != req["Location"]:
                raise api_error("The donor no longer matches the request.", 409)
            if not booking_capacity(cursor, req):
                raise api_error("All requested units already have active or completed bookings.", 409)
            cursor.execute("SELECT Response_Status FROM donor_response WHERE Response_ID=%s FOR UPDATE", (response_id,))
            response = cursor.fetchone()
            if not response or response["Response_Status"] != "Accepted":
                raise api_error("An accepted response is required.", 409)
            cursor.execute(
                "SELECT Booking_ID FROM booking WHERE Response_ID=%s AND "
                "(Booking_Status IN ('Pending','Confirmed') OR Donation_Status='Completed') LIMIT 1 FOR UPDATE",
                (response_id,),
            )
            if cursor.fetchone():
                raise api_error("An active or completed booking already exists.", 409)
            cursor.execute(
                "SELECT b.Booking_ID FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
                "WHERE r.Donor_ID=%s AND b.Appointment_Date=%s AND b.Booking_Status IN ('Pending','Confirmed') "
                "AND b.Donation_Status<>'Cancelled' LIMIT 1",
                (link["Donor_ID"], appointment),
            )
            if cursor.fetchone():
                raise api_error("The donor already has a booking at this time.", 409)
            cursor.execute("INSERT INTO booking (Response_ID, Appointment_Date) VALUES (%s,%s)", (response_id, appointment))
            booking_id = cursor.lastrowid
            connection.commit()
            return jsonify({"bookingId": booking_id, "status": "Pending"}), 201
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/bookings/<int:booking_id>/status")
    def booking_status(booking_id):
        status = payload().get("status")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            req, donor, booking = booking_context(cursor, booking_id, api_error)
            if not isinstance(status, str) or status not in BOOKING_TRANSITIONS.get(booking["Booking_Status"], set()):
                raise api_error("Invalid booking status transition.", 409)
            if booking["Donation_Status"] != "Not_Started":
                raise api_error("A booking with a started donation cannot be changed here.", 409)
            if status == "Confirmed":
                if (req["Request_Status"] not in OPEN_REQUESTS or not booking["Appointment_Date"]
                    or booking["Appointment_Date"] <= datetime.now() or not req["Required_Date"]
                    or booking["Appointment_Date"].date() > req["Required_Date"]):
                    raise api_error("The request must be open and the appointment in the future.", 409)
                require_approved(donor, api_error, available=True)
                if donor["Blood_Type"] != req["Blood_Type"] or donor["City"] != req["Location"]:
                    raise api_error("The donor no longer matches the request.", 409)
                cursor.execute("UPDATE blood_request SET Request_Status='Processing' WHERE Request_ID=%s AND Request_Status='Approved'", (req["Request_ID"],))
            donation = "Cancelled" if status in ("Cancelled", "Rejected") else "Not_Started"
            cursor.execute("UPDATE booking SET Booking_Status=%s, Donation_Status=%s WHERE Booking_ID=%s", (status, donation, booking_id))
            if status in ("Cancelled", "Rejected"):
                reopen_after_cancel(cursor, req)
            connection.commit()
            return jsonify({"bookingId": booking_id, "status": status, "donationStatus": donation})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/bookings/<int:booking_id>/donation-status")
    def donation_status(booking_id):
        status = payload().get("status")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Medical Staff"})
            req, donor, booking = booking_context(cursor, booking_id, api_error)
            if (not isinstance(status, str) or booking["Booking_Status"] != "Confirmed"
                or not booking["Appointment_Date"] or booking["Appointment_Date"] > datetime.now()
                or req["Request_Status"] != "Processing"
                or status not in DONATION_TRANSITIONS.get(booking["Donation_Status"], set())):
                raise api_error("Invalid donation status transition.", 409)
            if status == "In_Progress":
                if payload().get("confirmEligibility") is not True:
                    raise api_error("Confirm that medical staff assessed eligibility for this donation.")
                require_approved(donor, api_error)
                if donor["Blood_Type"] != req["Blood_Type"] or donor["City"] != req["Location"]:
                    raise api_error("The donor no longer matches the request.", 409)
            if status == "Cancelled":
                cursor.execute("UPDATE booking SET Donation_Status=%s, Booking_Status='Cancelled' WHERE Booking_ID=%s", (status, booking_id))
            else:
                cursor.execute("UPDATE booking SET Donation_Status=%s WHERE Booking_ID=%s", (status, booking_id))
            if status == "Cancelled":
                reopen_after_cancel(cursor, req)
            connection.commit()
            return jsonify({"bookingId": booking_id, "donationStatus": status})
        finally:
            cursor.close()
            connection.close()

    @staff.get("/staff/workspace")
    def workspace():
        connection, cursor = db_cursor(dictionary=True)
        try:
            _, role = authorize(cursor, {"Coordinator", "Medical Staff"})
            forms, requests, responses = [], [], []
            if role == "Medical Staff":
                cursor.execute(
                    "SELECT m.*, u.First_Name, u.Last_Name, d.Blood_Type "
                    "FROM medical_form m JOIN donor_profile d ON d.DONOR_ID=m.Donor_ID "
                    "JOIN users u ON u.User_ID=d.DONOR_ID WHERE m.Review_Status='Pending' "
                    "AND m.Form_ID=(SELECT MAX(m2.Form_ID) FROM medical_form m2 WHERE m2.Donor_ID=m.Donor_ID) ORDER BY m.Form_ID"
                )
                forms = cursor.fetchall()
            if role == "Coordinator":
                cursor.execute("SELECT Request_ID, Blood_Type, Quantity, Location, Hospital_Name, Required_Date, Request_Status FROM blood_request ORDER BY Request_ID DESC")
                requests = cursor.fetchall()
                cursor.execute(
                    "SELECT r.Response_ID, r.Request_ID, r.Donor_ID, r.Response_Status, "
                    "u.First_Name, u.Last_Name, b.Hospital_Name, b.Blood_Type, b.Request_Status, "
                    "(SELECT MAX(k.Booking_ID) FROM booking k WHERE k.Response_ID=r.Response_ID "
                    "AND (k.Booking_Status IN ('Pending','Confirmed') OR k.Donation_Status='Completed')) AS Booking_ID "
                    "FROM donor_response r JOIN users u ON u.User_ID=r.Donor_ID "
                    "JOIN blood_request b ON b.Request_ID=r.Request_ID ORDER BY r.Response_ID DESC"
                )
                responses = cursor.fetchall()
            cursor.execute(
                "SELECT b.Booking_ID, b.Response_ID, b.Appointment_Date, b.Booking_Status, b.Donation_Status, "
                "u.First_Name, u.Last_Name, q.Hospital_Name, q.Blood_Type "
                "FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
                "JOIN users u ON u.User_ID=r.Donor_ID JOIN blood_request q ON q.Request_ID=r.Request_ID "
                + ("WHERE b.Booking_Status='Confirmed' " if role == "Medical Staff" else "")
                + "ORDER BY b.Appointment_Date DESC"
            )
            bookings = cursor.fetchall()
            return jsonify(iso_values({"role": role, "forms": forms, "requests": requests, "responses": responses, "bookings": bookings}))
        finally:
            cursor.close()
            connection.close()

    return staff
