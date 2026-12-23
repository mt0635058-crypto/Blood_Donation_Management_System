"""Staff workflows backed by the project database."""

from datetime import datetime

from flask import Blueprint, jsonify, request, session

staff = Blueprint("staff_workflows", __name__, url_prefix="/api")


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
            authorize(cursor, {"Coordinator", "Medical Staff"})
            cursor.execute("SELECT * FROM medical_form WHERE Review_Status='Pending' ORDER BY Form_ID")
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
            authorize(cursor, {"Coordinator", "Medical Staff"})
            cursor.execute("UPDATE medical_form SET Review_Status=%s WHERE Form_ID=%s AND Review_Status='Pending'", (decision, form_id))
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
            cursor.execute("SELECT Response_ID, Donor_ID, Response_Status, Response_Date FROM donor_response WHERE Request_ID=%s", (request_id,))
            return jsonify({"responses": cursor.fetchall()})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/requests/<int:request_id>/status")
    def request_status(request_id):
        status = payload().get("status")
        if not isinstance(status, str):
            raise api_error("A status is required.")
        transitions = {"Pending": {"Approved", "Rejected", "Cancelled"}, "Approved": {"Processing", "Cancelled"}, "Processing": {"Completed"}}
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            cursor.execute("SELECT Request_Status FROM blood_request WHERE Request_ID=%s FOR UPDATE", (request_id,))
            row = cursor.fetchone()
            if not row or status not in transitions.get(row["Request_Status"], set()):
                raise api_error("Invalid request status transition.", 409)
            cursor.execute("UPDATE blood_request SET Request_Status=%s WHERE Request_ID=%s", (status, request_id))
            connection.commit()
            return jsonify({"id": request_id, "status": status})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/responses/<int:response_id>/status")
    def response_status(response_id):
        status = payload().get("status")
        if status not in ("Accepted", "Rejected"):
            raise api_error("Choose Accepted or Rejected.")
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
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
            cursor.execute("SELECT Response_Status FROM donor_response WHERE Response_ID=%s FOR UPDATE", (response_id,))
            row = cursor.fetchone()
            if not row or row["Response_Status"] != "Accepted":
                raise api_error("An accepted response is required.", 409)
            cursor.execute("SELECT Booking_ID FROM booking WHERE Response_ID=%s", (response_id,))
            if cursor.fetchone():
                raise api_error("Booking already exists.", 409)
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
        if not isinstance(status, str):
            raise api_error("A status is required.")
        transitions = {"Pending": {"Confirmed", "Rejected", "Cancelled"}, "Confirmed": {"Cancelled"}}
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Coordinator"})
            cursor.execute("SELECT Booking_Status FROM booking WHERE Booking_ID=%s FOR UPDATE", (booking_id,))
            row = cursor.fetchone()
            if not row or status not in transitions.get(row["Booking_Status"], set()):
                raise api_error("Invalid booking status transition.", 409)
            cursor.execute("UPDATE booking SET Booking_Status=%s WHERE Booking_ID=%s", (status, booking_id))
            connection.commit()
            return jsonify({"bookingId": booking_id, "status": status})
        finally:
            cursor.close()
            connection.close()

    @staff.put("/staff/bookings/<int:booking_id>/donation-status")
    def donation_status(booking_id):
        status = payload().get("status")
        if not isinstance(status, str):
            raise api_error("A status is required.")
        transitions = {"Not_Started": {"In_Progress", "Cancelled"}, "In_Progress": {"Completed", "Cancelled"}}
        connection, cursor = db_cursor(dictionary=True)
        try:
            authorize(cursor, {"Medical Staff"})
            cursor.execute("SELECT Booking_Status, Donation_Status, Appointment_Date FROM booking WHERE Booking_ID=%s FOR UPDATE", (booking_id,))
            row = cursor.fetchone()
            if not row or row["Booking_Status"] != "Confirmed" or row["Appointment_Date"] > datetime.now() or status not in transitions.get(row["Donation_Status"], set()):
                raise api_error("Invalid donation status transition.", 409)
            cursor.execute("UPDATE booking SET Donation_Status=%s WHERE Booking_ID=%s", (status, booking_id))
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
            cursor.execute(
                "SELECT m.*, u.First_Name, u.Last_Name, d.Blood_Type "
                "FROM medical_form m JOIN donor_profile d ON d.DONOR_ID=m.Donor_ID "
                "JOIN users u ON u.User_ID=d.DONOR_ID WHERE m.Review_Status='Pending' ORDER BY m.Form_ID"
            )
            forms = cursor.fetchall()
            requests, responses = [], []
            if role == "Coordinator":
                cursor.execute("SELECT Request_ID, Blood_Type, Quantity, Location, Hospital_Name, Required_Date, Request_Status FROM blood_request ORDER BY Request_ID DESC")
                requests = cursor.fetchall()
                cursor.execute(
                    "SELECT r.Response_ID, r.Request_ID, r.Donor_ID, r.Response_Status, "
                    "u.First_Name, u.Last_Name, b.Hospital_Name, b.Blood_Type, k.Booking_ID "
                    "FROM donor_response r JOIN users u ON u.User_ID=r.Donor_ID "
                    "JOIN blood_request b ON b.Request_ID=r.Request_ID "
                    "LEFT JOIN booking k ON k.Response_ID=r.Response_ID ORDER BY r.Response_ID DESC"
                )
                responses = cursor.fetchall()
            cursor.execute(
                "SELECT b.Booking_ID, b.Response_ID, b.Appointment_Date, b.Booking_Status, b.Donation_Status, "
                "u.First_Name, u.Last_Name, q.Hospital_Name, q.Blood_Type "
                "FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
                "JOIN users u ON u.User_ID=r.Donor_ID JOIN blood_request q ON q.Request_ID=r.Request_ID "
                "ORDER BY b.Appointment_Date DESC"
            )
            bookings = cursor.fetchall()
            return jsonify({"role": role, "forms": forms, "requests": requests,
                            "responses": responses, "bookings": bookings})
        finally:
            cursor.close()
            connection.close()

    return staff
