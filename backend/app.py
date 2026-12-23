"""Flask API for the Blood Donation Management System."""

import os
import re
import secrets
import sys
import click
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory, session
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash
from mysql.connector import Error

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")
from database import get_db_connection  # noqa: E402
from requesters import requesters  # noqa: E402
from staff_workflows import create_staff_workflows  # noqa: E402
from account_recovery import create_recovery, password_stamp, limited, clear_limit  # noqa: E402
from staff_accounts import provision_accounts, migrate_staff_roles  # noqa: E402
from deployment_settings import validate_demo_environment  # noqa: E402
from workflow_rules import OPEN_REQUESTS, lock_request, lock_donor, require_approved, booking_capacity  # noqa: E402

DEMO_DEPLOYMENT = validate_demo_environment(os.environ)

app = Flask(__name__, static_folder=None)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
DUMMY_PASSWORD_HASH = generate_password_hash(secrets.token_urlsafe(32))
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=DEMO_DEPLOYMENT or os.getenv("FLASK_COOKIE_SECURE", "false").lower() == "true",
    MAX_CONTENT_LENGTH=32 * 1024,
    PERMANENT_SESSION_LIFETIME=timedelta(days=14),
)

origins = [item.strip() for item in os.getenv(
    "CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000,http://localhost:5500,http://127.0.0.1:5500"
).split(",") if item.strip()]
if DEMO_DEPLOYMENT:
    origins = [os.environ["PUBLIC_BASE_URL"].rstrip("/")]
CORS(app, resources={r"/api/*": {"origins": origins}}, supports_credentials=True)
app.register_blueprint(requesters)

ROLES = {"Blood donor": "Donor", "Blood requester": "Requester", "Donor": "Donor", "Requester": "Requester"}
CITIES = {
    "Cairo", "Giza", "Alexandria", "Dakahlia", "Red Sea", "Beheira", "Fayoum", "Gharbia", "Ismailia",
    "Menoufia", "Minya", "Qalyubia", "New Valley", "Suez", "Aswan", "Assiut", "Beni Suef", "Port Said",
    "Damietta", "Sharqia", "South Sinai", "Kafr El Sheikh", "Matrouh", "Luxor", "Qena", "North Sinai", "Sohag",
}


class ApiError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


@app.after_request
def protect_response_cache(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.errorhandler(ApiError)
def handle_api_error(error):
    return jsonify({"error": error.message}), error.status


@app.errorhandler(Error)
def handle_database_error(error):
    app.logger.error("Database operation failed (%s).", type(error).__name__)
    return jsonify({"error": "Database operation failed. Check the database configuration and schema."}), 503


@app.errorhandler(500)
def handle_server_error(_error):
    return jsonify({"error": "An unexpected server error occurred."}), 500


def db_cursor(dictionary=False):
    connection = get_db_connection()
    if connection is None:
        raise ApiError("Database is unavailable. Check backend/.env and MySQL.", 503)
    try:
        return connection, connection.cursor(dictionary=dictionary)
    except Exception:
        connection.close()
        raise


app.register_blueprint(create_staff_workflows(db_cursor, ApiError))
app.register_blueprint(create_recovery(db_cursor, ApiError, app.secret_key))


def _session_is_current(user_id, stamp):
    if not isinstance(stamp, str):
        return False
    connection, cursor = db_cursor()
    try:
        cursor.execute("SELECT Password_Hash FROM users WHERE User_ID=%s", (user_id,))
        row = cursor.fetchone()
        return bool(row and secrets.compare_digest(password_stamp(row[0]), stamp))
    finally:
        cursor.close()
        connection.close()


def json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("A JSON object is required.")
    return data


@app.before_request
def protect_session_routes():
    # Reject cross-origin browser writes outside the configured local origins.
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.path.startswith("/api/"):
        origin = request.headers.get("Origin")
        if origin and origin.rstrip("/") not in {request.host_url.rstrip("/"), *origins}:
            raise ApiError("Origin is not allowed.", 403)
    public_auth = {"/api/auth/login", "/api/auth/register", "/api/auth/logout",
                   "/api/auth/forgot-password", "/api/auth/reset-password", "/api/auth/support"}
    if request.path.startswith("/api/") and request.path not in public_auth and session.get("user_id"):
        if not _session_is_current(session["user_id"], session.get("auth_stamp")):
            session.clear()
            if request.path != "/api/stats":
                raise ApiError("Please sign in again.", 401)
    expected = None
    if request.path.startswith("/api/donor/"):
        expected = "Donor"
    elif request.path.startswith("/api/requester/") or request.path == "/api/donors/search":
        expected = "Requester"
    if not expected:
        return
    user_id = session.get("user_id")
    if not user_id:
        raise ApiError("Authentication required.", 401)
    if session.get("user_role") != expected:
        raise ApiError("Access denied.", 403)
    connection, cursor = db_cursor()
    try:
        cursor.execute("SELECT user_role FROM users WHERE User_ID=%s", (user_id,))
        row = cursor.fetchone()
        if not row or row[0] != expected:
            session.clear()
            raise ApiError("Please sign in again.", 401)
    finally:
        cursor.close()
        connection.close()



@app.cli.command("migrate-staff-roles")
def migrate_staff_roles_command():
    """Extend the legacy users role enum for staff accounts."""
    connection = get_db_connection()
    if connection is None:
        raise click.ClickException("Database is unavailable.")
    try:
        changed = migrate_staff_roles(connection)
    except (ValueError, Error) as error:
        raise click.ClickException("Role migration failed. Inspect the column definition before retrying.") from error
    finally:
        connection.close()
    click.echo("Staff roles added." if changed else "Staff roles already supported.")


@app.cli.command("create-staff")
@click.option("--email", prompt=True)
@click.option("--first-name", prompt=True)
@click.option("--last-name", prompt=True)
@click.option("--role", type=click.Choice(["Coordinator", "Medical Staff"]), prompt=True)
@click.password_option()
def create_staff(email, first_name, last_name, role, password):
    """Create a staff account from the trusted server console."""
    connection = get_db_connection()
    if connection is None:
        raise click.ClickException("Database is unavailable.")
    try:
        created = provision_accounts(connection, [(email, first_name, last_name, role, password)])[0]
    except (ValueError, Error) as error:
        raise click.ClickException("Could not provision the account. Check its details and database.") from error
    finally:
        connection.close()
    click.echo("Staff account created." if created else "Staff account already matches.")


@app.cli.command("provision-staff")
def provision_staff():
    """Provision both staff roles from private environment variables."""
    accounts = [
        (os.getenv("LIFELINE_COORDINATOR_EMAIL"), os.getenv("LIFELINE_COORDINATOR_FIRST_NAME", "Coordinator"),
         os.getenv("LIFELINE_COORDINATOR_LAST_NAME", "Staff"), "Coordinator", os.getenv("LIFELINE_COORDINATOR_PASSWORD")),
        (os.getenv("LIFELINE_MEDICAL_EMAIL"), os.getenv("LIFELINE_MEDICAL_FIRST_NAME", "Medical"),
         os.getenv("LIFELINE_MEDICAL_LAST_NAME", "Staff"), "Medical Staff", os.getenv("LIFELINE_MEDICAL_PASSWORD")),
    ]
    connection = get_db_connection()
    if connection is None:
        raise click.ClickException("Database is unavailable.")
    try:
        results = provision_accounts(connection, accounts)
    except (ValueError, Error) as error:
        raise click.ClickException("Staff provisioning failed. Check private settings and existing accounts.") from error
    finally:
        connection.close()
    click.echo("Staff accounts checked. Created: " + str(sum(results)) + ".")



def current_user(required=True):
    user_id = session.get("user_id")
    if not user_id and required:
        raise ApiError("Authentication required.", 401)
    return user_id


def user_summary(row):
    return {"id": row[0], "firstName": row[1], "lastName": row[2], "email": row[3], "role": row[4]}


@app.get("/")
def home():
    return send_from_directory(PROJECT_DIR, "index.html")


@app.get("/<path:asset>")
def frontend_asset(asset):
    if asset in {"script.js", "style.css", "blood-request.html", "forms.css", "forms.js", "staff.html", "staff.css", "staff.js", "staff-workflows.js", "accessibility.css", "accessibility.js", "policies.html", "support.html", "recovery.js", "demo-notice.js", "demo-notice.css"}:
        return send_from_directory(PROJECT_DIR, asset)
    raise ApiError("Not found.", 404)


@app.get("/api/health")
def health():
    return jsonify({"message": "Blood Donation Management System API", "status": "running", "demo": DEMO_DEPLOYMENT, "revision": os.getenv("RENDER_GIT_COMMIT") if DEMO_DEPLOYMENT else None})


@app.get("/api/ready")
def ready():
    connection, cursor = db_cursor()
    try:
        # Check schema availability without retrieving any user data.
        cursor.execute("SELECT User_ID FROM users LIMIT 0")
        cursor.fetchall()
        cursor.execute("SELECT Booking_ID FROM booking LIMIT 0")
        cursor.fetchall()
        return jsonify({"status": "ready"})
    finally:
        cursor.close()
        connection.close()


@app.get("/db-check")
def db_check():
    connection, cursor = db_cursor()
    try:
        cursor.execute("SELECT 1")
        cursor.fetchone()
        return jsonify({"status": "Success"})
    finally:
        cursor.close()
        connection.close()


@app.post("/api/auth/register")
def register():
    data = json_object()
    fields = ("firstName", "lastName", "email", "phone", "dateOfBirth", "role")
    if any(not isinstance(data.get(field), str) for field in fields):
        raise ApiError("Complete all registration fields.")
    first = data["firstName"].strip()
    last = data["lastName"].strip()
    email = data["email"].strip().lower()
    password = data.get("password", "")
    phone = data["phone"].strip()
    dob = data["dateOfBirth"].strip()
    role = ROLES.get(data["role"])
    if data.get("termsAccepted") is not True:
        raise ApiError("Review and accept the project terms and privacy policy.")
    if not first or len(first) > 50 or not last or len(last) > 50:
        raise ApiError("Enter a first and last name (up to 50 characters each).")
    if len(email) > 100 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ApiError("Enter a valid email address.")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise ApiError("Password must contain 8 to 128 characters.")
    if (not re.fullmatch(r"[+0-9 ()-]{7,20}", phone)
            or not 7 <= len(re.sub(r"[^0-9]", "", phone)) <= 15):
        raise ApiError("Enter a phone number up to 20 characters.")
    try:
        birth_date = date.fromisoformat(dob)
        if birth_date.year < 1000 or birth_date >= date.today():
            raise ValueError
    except ValueError:
        raise ApiError("Enter a valid date of birth in the past.")
    if not role:
        raise ApiError("Choose Blood donor or Blood requester.")

    password_hash = generate_password_hash(password)
    connection, cursor = db_cursor()
    try:
        cursor.execute(
            "INSERT INTO users (First_Name, Last_Name, Email, Password_Hash, user_role, Phone, Date_of_Birth) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (first, last, email, password_hash, role, phone, birth_date),
        )
        connection.commit()
        user_id = cursor.lastrowid
        session.clear()
        session["user_id"] = user_id
        session["user_role"] = role
        session["auth_stamp"] = password_stamp(password_hash)
        return jsonify({"user": {"id": user_id, "firstName": first, "lastName": last, "email": email, "role": role}}), 201
    except Error as error:
        connection.rollback()
        if getattr(error, "errno", None) == 1062:
            raise ApiError("An account with this email already exists.", 409)
        raise
    finally:
        cursor.close()
        connection.close()


@app.post("/api/auth/login")
def login():
    data = json_object()
    email = data.get("email", "")
    password = data.get("password", "")
    if not isinstance(email, str) or not email.strip() or len(email) > 100 or not isinstance(password, str) or len(password) > 128:
        raise ApiError("Email and password are required.")
    email = email.strip().lower()
    login_key = ("login", request.remote_addr, email)
    if limited(login_key, maximum=10):
        raise ApiError("Too many sign-in attempts. Try again later.", 429)
    connection, cursor = db_cursor()
    try:
        cursor.execute(
            "SELECT User_ID, First_Name, Last_Name, Email, user_role, Password_Hash FROM users WHERE Email = %s",
            (email,),
        )
        row = cursor.fetchone()
        matches = check_password_hash(row[5] if row else DUMMY_PASSWORD_HASH, password)
        if not row or not matches:
            raise ApiError("Incorrect email or password. Please try again.", 401)
        clear_limit(login_key)
        session.clear()
        session.permanent = data.get("remember") is True
        session["user_id"] = row[0]
        session["user_role"] = row[4]
        session["auth_stamp"] = password_stamp(row[5])
        return jsonify({"user": user_summary(row)})
    finally:
        cursor.close()
        connection.close()


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"message": "Signed out."})


@app.get("/api/auth/me")
def me():
    user_id = current_user()
    connection, cursor = db_cursor()
    try:
        cursor.execute("SELECT User_ID, First_Name, Last_Name, Email, user_role FROM users WHERE User_ID = %s", (user_id,))
        row = cursor.fetchone()
        if not row:
            session.clear()
            raise ApiError("Account no longer exists.", 401)
        return jsonify({"user": user_summary(row)})
    finally:
        cursor.close()
        connection.close()


@app.get("/api/donor/profile")
def donor_profile():
    user_id = current_user()
    if session.get("user_role") != "Donor":
        raise ApiError("This feature is available to donor accounts.", 403)
    connection, cursor = db_cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT d.DONOR_ID, d.City, d.Blood_Type, d.Availability_Status, m.Review_Status "
            "FROM donor_profile d LEFT JOIN medical_form m ON m.Donor_ID = d.DONOR_ID "
            "WHERE d.DONOR_ID = %s ORDER BY m.Form_ID DESC LIMIT 1", (user_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return jsonify({"profile": None, "draft": session.get("pending_donor_profile")})
        return jsonify({"profile": {
            "city": row["City"], "bloodType": row["Blood_Type"],
            "availability": (row["Availability_Status"] or "Available").lower(),
            "screeningStatus": (row["Review_Status"] or "Pending").lower(),
        }})
    finally:
        cursor.close()
        connection.close()


@app.put("/api/donor/profile")
def save_donor_profile():
    user_id = current_user()
    if session.get("user_role") != "Donor":
        raise ApiError("This feature is available to donor accounts.", 403)
    data = json_object()
    city = data.get("city")
    raw_availability = data.get("availability")
    availability = {"available": "Available", "unavailable": "Unavailable"}.get(raw_availability) if isinstance(raw_availability, str) else None
    if not isinstance(city, str) or city not in CITIES or not availability:
        raise ApiError("Choose a supported city and availability status.")
    connection, cursor = db_cursor(dictionary=True)
    try:
        cursor.execute("SELECT User_ID FROM users WHERE User_ID=%s FOR UPDATE", (user_id,))
        cursor.fetchone()
        cursor.execute("SELECT Availability_Status FROM donor_profile WHERE DONOR_ID=%s FOR UPDATE", (user_id,))
        row = cursor.fetchone()
        if row is None:
            session["pending_donor_profile"] = {"city": city, "availability": availability.lower()}
            return jsonify({"profile": {"city": city, "availability": availability.lower()}, "stored": False}), 202
        if row["Availability_Status"] != availability:
            profile = lock_donor(cursor, user_id, ApiError)
            require_approved(profile, ApiError)
        cursor.execute("UPDATE donor_profile SET City=%s, Availability_Status=%s WHERE DONOR_ID=%s", (city, availability, user_id))
        connection.commit()
        return jsonify({"profile": {"city": city, "availability": availability.lower()}})
    finally:
        cursor.close()
        connection.close()


@app.get("/api/donor/overview")
def donor_overview():
    user_id = current_user()
    if session.get("user_role") != "Donor":
        raise ApiError("This feature is available to donor accounts.", 403)
    connection, cursor = db_cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT d.City, d.Blood_Type, d.Availability_Status, m.Review_Status "
            "FROM donor_profile d LEFT JOIN medical_form m ON m.Donor_ID = d.DONOR_ID "
            "WHERE d.DONOR_ID = %s ORDER BY m.Form_ID DESC LIMIT 1", (user_id,),
        )
        profile = cursor.fetchone()
        cursor.execute(
            "SELECT COUNT(*) AS total, MAX(b.Appointment_Date) AS last_date "
            "FROM donor_response r JOIN booking b ON b.Response_ID = r.Response_ID "
            "WHERE r.Donor_ID = %s AND b.Donation_Status = 'Completed'", (user_id,),
        )
        donations = cursor.fetchone()
        matching_requests = []
        if profile and profile["Availability_Status"] == "Available" and profile["Review_Status"] == "Approved":
            cursor.execute(
                "SELECT br.Request_ID, br.Blood_Type, br.Quantity, br.Hospital_Name, br.Location, br.Required_Date "
                "FROM blood_request br WHERE br.Request_Status IN ('Approved','Processing') AND br.Required_Date>=CURDATE() "
                "AND br.Blood_Type=%s AND br.Location=%s AND br.Requester_ID<>%s "
                "AND (SELECT COUNT(*) FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
                "WHERE r.Request_ID=br.Request_ID AND (b.Booking_Status IN ('Pending','Confirmed') OR b.Donation_Status='Completed')) < br.Quantity "
                "AND NOT EXISTS (SELECT 1 FROM donor_response dr WHERE dr.Request_ID=br.Request_ID AND dr.Donor_ID=%s AND dr.Response_Status<>'Pending') "
                "ORDER BY br.Required_Date LIMIT 20",
                (profile["Blood_Type"], profile["City"], user_id, user_id),
            )
            matching_requests = [{
                "id": row["Request_ID"], "bloodType": row["Blood_Type"], "units": row["Quantity"],
                "name": "Blood request", "place": f"{row['Hospital_Name'] or 'Hospital not specified'} · {row['Location']}",
                "needed": row["Required_Date"].isoformat() if row["Required_Date"] else "Date not specified",
                "urgent": False,
            } for row in cursor.fetchall()]
        return jsonify({"donor": {
            "city": profile["City"] if profile else "",
            "bloodType": profile["Blood_Type"] if profile else "",
            "availability": (profile["Availability_Status"] or "Available").lower() if profile else "available",
            "screeningStatus": (profile["Review_Status"] or "Pending").lower() if profile else "pending",
            "formSubmitted": bool(profile and profile["Review_Status"]),
            "totalDonations": donations["total"] or 0,
            "lastDonation": {"date": donations["last_date"].isoformat(), "place": ""} if donations["last_date"] else None,
            "screeningReviewedAt": None,
            "answers": {}, "requests": matching_requests,
        }, "limitations": ["Donation date uses booking.Appointment_Date because the schema has no separate completion timestamp."]})
    finally:
        cursor.close()
        connection.close()


@app.get("/api/donor/activity")
def donor_activity():
    user_id = current_user()
    if session.get("user_role") != "Donor":
        raise ApiError("This feature is available to donor accounts.", 403)
    connection, cursor = db_cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT r.Response_Status, r.Response_Date, br.Blood_Type, br.Hospital_Name, br.Location "
            "FROM donor_response r JOIN blood_request br ON br.Request_ID=r.Request_ID "
            "WHERE r.Donor_ID=%s ORDER BY r.Response_Date DESC", (user_id,)
        )
        responses = [{
            "status": row["Response_Status"], "date": row["Response_Date"].isoformat() if row["Response_Date"] else "",
            "bloodType": row["Blood_Type"], "hospital": row["Hospital_Name"], "location": row["Location"],
        } for row in cursor.fetchall()]
        cursor.execute(
            "SELECT b.Booking_Status, b.Donation_Status, b.Appointment_Date, br.Blood_Type, br.Hospital_Name, br.Location "
            "FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
            "JOIN blood_request br ON br.Request_ID=r.Request_ID "
            "WHERE r.Donor_ID=%s ORDER BY b.Appointment_Date DESC", (user_id,)
        )
        bookings = [{
            "status": row["Booking_Status"], "donationStatus": row["Donation_Status"],
            "date": row["Appointment_Date"].isoformat() if row["Appointment_Date"] else "",
            "bloodType": row["Blood_Type"], "hospital": row["Hospital_Name"], "location": row["Location"],
        } for row in cursor.fetchall()]
        return jsonify({"responses": responses, "bookings": bookings})
    finally:
        cursor.close()
        connection.close()


@app.put("/api/donor/availability")
def update_availability():
    user_id = current_user()
    value = json_object().get("availability")
    value = {"available": "Available", "unavailable": "Unavailable"}.get(value) if isinstance(value, str) else None
    if not value:
        raise ApiError("Choose available or unavailable.")
    connection, cursor = db_cursor(dictionary=True)
    try:
        profile = lock_donor(cursor, user_id, ApiError)
        require_approved(profile, ApiError)
        cursor.execute("UPDATE donor_profile SET Availability_Status=%s WHERE DONOR_ID=%s", (value, user_id))
        connection.commit()
        return jsonify({"availability": value.lower()})
    finally:
        cursor.close()
        connection.close()


@app.post("/api/donor/medical-form")
def submit_medical_form():
    user_id = current_user()
    if session.get("user_role") != "Donor":
        raise ApiError("This feature is available to donor accounts.", 403)
    data = json_object()
    answers = data.get("answers")
    blood_type = str(data.get("bloodType", "")).replace("−", "-").strip()
    if data.get("consent") is not True:
        raise ApiError("Consent is required before submitting the medical form.")
    if blood_type not in {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}:
        raise ApiError("Choose a valid blood type.")
    if not isinstance(answers, dict) or set(answers) != {str(i) for i in range(1, 10)} or any(
        not isinstance(answers[str(i)], str) or answers[str(i)] not in {"yes", "no"} for i in range(1, 10)
    ):
        raise ApiError("Answer all nine medical questions with Yes or No.")
    draft = session.get("pending_donor_profile")
    connection, cursor = db_cursor()
    try:
        cursor.execute("SELECT User_ID FROM users WHERE User_ID=%s FOR UPDATE", (user_id,))
        cursor.fetchone()
        cursor.execute("SELECT Review_Status FROM medical_form WHERE Donor_ID=%s ORDER BY Form_ID DESC LIMIT 1", (user_id,))
        latest = cursor.fetchone()
        if latest and latest[0] == "Pending":
            raise ApiError("A medical form is already awaiting review.", 409)
        cursor.execute("SELECT 1 FROM donor_profile WHERE DONOR_ID=%s FOR UPDATE", (user_id,))
        profile_exists = cursor.fetchone() is not None
        if profile_exists:
            cursor.execute("UPDATE donor_profile SET Blood_Type=%s WHERE DONOR_ID=%s", (blood_type, user_id))
        else:
            if not draft or draft.get("city") not in CITIES:
                raise ApiError("Complete the donor city profile before submitting the medical form.", 409)
            availability = {"available": "Available", "unavailable": "Unavailable"}.get(draft.get("availability"), "Unavailable")
            cursor.execute(
                "INSERT INTO donor_profile (DONOR_ID, City, Blood_Type, Availability_Status) VALUES (%s,%s,%s,%s)",
                (user_id, draft["city"], blood_type, availability),
            )
        values = (
            user_id,
            answers["6"].title(), answers["8"].title(), answers["4"].title(), answers["9"].title(),
            answers["1"].title(), answers["2"].title(), answers["3"].title(), answers["5"].title(), answers["7"].title(),
        )
        cursor.execute(
            "INSERT INTO medical_form (Donor_ID, Current_Medications, Previous_Illnesses, Chronic_Diseases, "
            "Previous_Surgeries, Age_Eligibility, Weight_Eligibility, Recent_Blood_Donation, Blood_Disorders, "
            "Recent_Dental_Procedures) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values,
        )
        connection.commit()
        session.pop("pending_donor_profile", None)
        return jsonify({"formId": cursor.lastrowid, "reviewStatus": "Pending"}), 201
    except Error:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


@app.post("/api/donor/responses")
def respond_to_request():
    user_id = current_user()
    data = json_object()
    request_id = data.get("requestId")
    if type(request_id) is not int or request_id < 1:
        raise ApiError("A valid request ID is required.")
    answer = data.get("response")
    response = {"accept": "Accepted", "decline": "Rejected"}.get(answer) if isinstance(answer, str) else None
    if response is None:
        raise ApiError("Choose accept or decline.")
    connection, cursor = db_cursor(dictionary=True)
    try:
        req = lock_request(cursor, request_id, ApiError)
        donor = lock_donor(cursor, user_id, ApiError)
        require_approved(donor, ApiError, available=True)
        if (req["Request_Status"] not in OPEN_REQUESTS or not req["Required_Date"]
            or req["Required_Date"] < date.today() or req["Blood_Type"] != donor["Blood_Type"]
            or req["Location"] != donor["City"] or req["Requester_ID"] == user_id):
            raise ApiError("This request is unavailable or does not match your profile.", 409)
        if not booking_capacity(cursor, req):
            raise ApiError("This request already has enough active or completed bookings.", 409)
        # The request lock serializes all responses to this request.
        cursor.execute("SELECT Response_ID, Response_Status FROM donor_response WHERE Request_ID=%s AND Donor_ID=%s", (request_id, user_id))
        prior = cursor.fetchall()
        if len(prior) > 1:
            raise ApiError("Duplicate historical responses require staff review.", 409)
        existing = prior[0] if prior else None
        if existing and existing["Response_Status"] != "Pending":
            raise ApiError("You have already responded to this request.", 409)
        if existing:
            cursor.execute("UPDATE donor_response SET Response_Status=%s, Response_Date=NOW() WHERE Response_ID=%s", (response, existing["Response_ID"]))
        else:
            cursor.execute("INSERT INTO donor_response (Request_ID, Donor_ID, Response_Status) VALUES (%s,%s,%s)", (request_id, user_id, response))
        connection.commit()
        return jsonify({"requestId": request_id, "response": response}), 201
    finally:
        cursor.close()
        connection.close()


@app.get("/api/stats")
def stats():
    connection, cursor = db_cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS donors FROM donor_profile")
        donors = cursor.fetchone()["donors"]
        cursor.execute(
            "SELECT COUNT(*) AS donors FROM donor_profile d "
            "WHERE d.Availability_Status='Available' AND "
            "(SELECT m.Review_Status FROM medical_form m WHERE m.Donor_ID=d.DONOR_ID ORDER BY m.Form_ID DESC LIMIT 1)='Approved'"
        )
        active_donors = cursor.fetchone()["donors"]
        cursor.execute("SELECT COUNT(*) AS donations FROM booking WHERE Donation_Status='Completed'")
        donations = cursor.fetchone()["donations"]
        return jsonify({"communityDonors": donors, "activeDonors": active_donors, "completedDonations": donations, "hospitalPartners": None})
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
