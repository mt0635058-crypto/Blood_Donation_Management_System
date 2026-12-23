"""Requester profile, blood request, and donor search endpoints."""

from datetime import date

from flask import Blueprint, jsonify, request, session
from mysql.connector import Error

from database import get_db_connection

requesters = Blueprint("requesters", __name__, url_prefix="/api")

CITIES = {
    "Cairo", "Giza", "Alexandria", "Dakahlia", "Red Sea", "Beheira", "Fayoum", "Gharbia", "Ismailia",
    "Menoufia", "Minya", "Qalyubia", "New Valley", "Suez", "Aswan", "Assiut", "Beni Suef", "Port Said",
    "Damietta", "Sharqia", "South Sinai", "Kafr El Sheikh", "Matrouh", "Luxor", "Qena", "North Sinai", "Sohag",
}
BLOOD_TYPES = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}


def fail(message, status):
    return jsonify({"error": message}), status


def requester_id():
    user_id = session.get("user_id")
    if not user_id:
        return None, fail("Authentication required.", 401)
    if session.get("user_role") != "Requester":
        return None, fail("This feature is available to requester accounts.", 403)
    return user_id, None


def connection_or_error():
    connection = get_db_connection()
    if connection is None:
        return None, fail("Database is unavailable. Check backend/.env and MySQL.", 503)
    return connection, None


@requesters.get("/requester/profile")
def profile():
    user_id, error = requester_id()
    if error:
        return error
    connection, error = connection_or_error()
    if error:
        return error
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT User_ID, First_Name, Last_Name, Email, Phone, Date_of_Birth "
            "FROM users WHERE User_ID=%s AND user_role='Requester'", (user_id,),
        )
        row = cursor.fetchone()
        if not row:
            return fail("Requester account was not found.", 404)
        dob = row["Date_of_Birth"]
        return jsonify({"profile": {
            "id": row["User_ID"], "firstName": row["First_Name"], "lastName": row["Last_Name"],
            "email": row["Email"], "phone": row["Phone"], "dateOfBirth": dob.isoformat() if dob else None,
        }})
    finally:
        cursor.close()
        connection.close()


@requesters.route("/requester/requests", methods=["GET", "POST"])
def manage_requests():
    user_id, error = requester_id()
    if error:
        return error
    connection, error = connection_or_error()
    if error:
        return error
    cursor = connection.cursor(dictionary=True)
    try:
        if request.method == "GET":
            cursor.execute(
                "SELECT Request_ID, Blood_Type, Quantity, Location, Hospital_Name, Required_Date, Request_Date, Request_Status "
                "FROM blood_request WHERE Requester_ID=%s ORDER BY Request_Date DESC", (user_id,),
            )
            rows = cursor.fetchall()
            for row in rows:
                for key in ("Required_Date", "Request_Date"):
                    if row[key] is not None:
                        row[key] = row[key].isoformat(sep=" ") if hasattr(row[key], "hour") else row[key].isoformat()
            return jsonify({"requests": [{
                "id": r["Request_ID"], "bloodType": r["Blood_Type"], "quantity": r["Quantity"],
                "location": r["Location"], "hospitalName": r["Hospital_Name"], "requiredDate": r["Required_Date"],
                "requestDate": r["Request_Date"], "status": r["Request_Status"],
            } for r in rows]})

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return fail("A JSON object is required.", 400)
        blood_type = str(data.get("bloodType", "")).replace("−", "-").strip()
        quantity = data.get("quantity")
        location = data.get("location")
        hospital_value = data.get("hospitalName")
        hospital = hospital_value.strip() if isinstance(hospital_value, str) else ""
        required = str(data.get("requiredDate", "")).strip()
        if blood_type not in BLOOD_TYPES:
            return fail("Choose a valid blood type.", 400)
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1 or quantity > 1000:
            return fail("Quantity must be a whole number from 1 to 1000.", 400)
        if not isinstance(location, str) or location not in CITIES:
            return fail("Choose a supported governorate.", 400)
        if not hospital or len(hospital) > 150:
            return fail("Hospital name is required and must be at most 150 characters.", 400)
        try:
            required_date = date.fromisoformat(required)
            if required_date < date.today():
                raise ValueError
        except ValueError:
            return fail("Choose today or a future required date.", 400)
        cursor.execute(
            "INSERT INTO blood_request (Requester_ID, Blood_Type, Quantity, Location, Hospital_Name, Required_Date) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (user_id, blood_type, quantity, location, hospital, required_date),
        )
        connection.commit()
        return jsonify({"request": {"id": cursor.lastrowid, "bloodType": blood_type, "quantity": quantity,
                                    "location": location, "hospitalName": hospital, "requiredDate": required,
                                    "status": "Pending"}}), 201
    except Error:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


@requesters.put("/requester/requests/<int:request_id>")
def update_request(request_id):
    user_id, error = requester_id()
    if error:
        return error
    data = request.get_json(silent=True)
    new_status = data.get("status") if isinstance(data, dict) else None
    if new_status != "Cancelled":
        return fail("Only cancellation of a pending request is available in Phase 1.", 400)
    connection, error = connection_or_error()
    if error:
        return error
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT Request_Status FROM blood_request WHERE Request_ID=%s AND Requester_ID=%s FOR UPDATE", (request_id, user_id))
        row = cursor.fetchone()
        if not row:
            return fail("Request was not found.", 404)
        if row[0] != "Pending":
            return fail("Only pending requests can be cancelled.", 409)
        cursor.execute(
            "SELECT b.Booking_ID FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
            "WHERE r.Request_ID=%s AND (b.Booking_Status IN ('Pending','Confirmed') OR b.Donation_Status='Completed') "
            "LIMIT 1 FOR UPDATE", (request_id,),
        )
        if cursor.fetchone():
            return fail("A request with active or completed bookings cannot be cancelled.", 409)
        cursor.execute("UPDATE blood_request SET Request_Status='Cancelled' WHERE Request_ID=%s AND Requester_ID=%s", (request_id, user_id))
        connection.commit()
        return jsonify({"id": request_id, "status": "Cancelled"})
    except Error:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


@requesters.get("/donors/search")
def search_donors():
    _, error = requester_id()
    if error:
        return error
    blood_type = request.args.get("bloodType", "").replace("−", "-").strip()
    location = request.args.get("location", "").strip()
    if blood_type and blood_type not in BLOOD_TYPES:
        return fail("Choose a valid blood type.", 400)
    if location and location not in CITIES:
        return fail("Choose a supported governorate.", 400)
    filters = [
        "d.Availability_Status='Available'",
        "(SELECT m.Review_Status FROM medical_form m WHERE m.Donor_ID=d.DONOR_ID ORDER BY m.Form_ID DESC LIMIT 1)='Approved'",
    ]
    params = []
    if blood_type:
        filters.append("d.Blood_Type=%s")
        params.append(blood_type)
    if location:
        filters.append("d.City=%s")
        params.append(location)
    connection, error = connection_or_error()
    if error:
        return error
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT d.DONOR_ID, u.First_Name, u.Last_Name, d.City, d.Blood_Type "
            "FROM donor_profile d JOIN users u ON u.User_ID=d.DONOR_ID WHERE " + " AND ".join(filters) +
            " ORDER BY d.City, u.First_Name LIMIT 100", tuple(params),
        )
        donors = cursor.fetchall()
        return jsonify({"donors": [{
            "id": r["DONOR_ID"], "name": f"{r['First_Name']} {r['Last_Name']}",
            "city": r["City"], "bloodType": r["Blood_Type"],
        } for r in donors]})
    finally:
        cursor.close()
        connection.close()
