"""Shared transaction helpers and workflow rules for the Lifeline API."""

OPEN_REQUESTS = {"Approved", "Processing"}
REQUEST_TRANSITIONS = {
    "Pending": {"Approved", "Rejected", "Cancelled"},
    "Approved": {"Processing", "Cancelled"},
    "Processing": {"Completed", "Cancelled"},
}
BOOKING_TRANSITIONS = {"Pending": {"Confirmed", "Rejected", "Cancelled"}, "Confirmed": {"Cancelled"}}
DONATION_TRANSITIONS = {"Not_Started": {"In_Progress", "Cancelled"}, "In_Progress": {"Completed", "Cancelled"}}


def lock_request(cursor, request_id, error):
    cursor.execute(
        "SELECT Request_ID, Requester_ID, Blood_Type, Location, Required_Date, Quantity, Request_Status "
        "FROM blood_request WHERE Request_ID=%s FOR UPDATE", (request_id,),
    )
    row = cursor.fetchone()
    if not row:
        raise error("Request not found.", 404)
    return row


def lock_donor(cursor, donor_id, error):
    # The user row also exists before the donor profile is created.
    cursor.execute("SELECT user_role FROM users WHERE User_ID=%s FOR UPDATE", (donor_id,))
    user = cursor.fetchone()
    if not user or user["user_role"] != "Donor":
        raise error("Donor not found.", 404)
    cursor.execute(
        "SELECT City, Blood_Type, Availability_Status FROM donor_profile WHERE DONOR_ID=%s FOR UPDATE",
        (donor_id,),
    )
    profile = cursor.fetchone()
    if not profile:
        raise error("Donor profile not found.", 409)
    cursor.execute(
        "SELECT Form_ID, Review_Status FROM medical_form WHERE Donor_ID=%s ORDER BY Form_ID DESC LIMIT 1 FOR UPDATE",
        (donor_id,),
    )
    profile["latest_form"] = cursor.fetchone()
    return profile


def require_approved(profile, error, available=False):
    form = profile["latest_form"]
    if not form or form["Review_Status"] != "Approved":
        raise error("The latest medical form must be approved.", 403)
    if available and profile["Availability_Status"] != "Available":
        raise error("The donor must be available.", 409)


def booking_context(cursor, booking_id, error):
    # Resolve immutable foreign keys, then lock in request, donor, booking order.
    cursor.execute(
        "SELECT r.Request_ID, r.Donor_ID FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
        "WHERE b.Booking_ID=%s", (booking_id,),
    )
    link = cursor.fetchone()
    if not link:
        raise error("Booking not found.", 404)
    req = lock_request(cursor, link["Request_ID"], error)
    donor = lock_donor(cursor, link["Donor_ID"], error)
    cursor.execute(
        "SELECT Booking_ID, Response_ID, Appointment_Date, Booking_Status, Donation_Status "
        "FROM booking WHERE Booking_ID=%s FOR UPDATE", (booking_id,),
    )
    booking = cursor.fetchone()
    if not booking:
        raise error("Booking not found.", 404)
    return req, donor, booking


def booking_capacity(cursor, req):
    """Each active or completed booking reserves at least one requested unit."""
    cursor.execute(
        "SELECT COUNT(*) AS total FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
        "WHERE r.Request_ID=%s AND (b.Booking_Status IN ('Pending','Confirmed') OR b.Donation_Status='Completed')",
        (req["Request_ID"],),
    )
    return cursor.fetchone()["total"] < req["Quantity"]


def reopen_after_cancel(cursor, req):
    """Return a processing request to Approved when no confirmed or completed booking remains."""
    if req["Request_Status"] != "Processing":
        return
    cursor.execute(
        "SELECT b.Booking_ID FROM booking b JOIN donor_response r ON r.Response_ID=b.Response_ID "
        "WHERE r.Request_ID=%s AND (b.Booking_Status='Confirmed' OR b.Donation_Status='Completed') LIMIT 1",
        (req["Request_ID"],),
    )
    if not cursor.fetchone():
        cursor.execute("UPDATE blood_request SET Request_Status='Approved' WHERE Request_ID=%s", (req["Request_ID"],))
