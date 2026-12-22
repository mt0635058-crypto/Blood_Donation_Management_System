
from datetime import date


# ==========================================
# 1. DONOR ACTIVITY CLASSES
# ==========================================

class DonorResponse:

    def __init__(self, response_id, donor_id, request_id,
                 response_date, status):

        self.response_id = response_id
        self.donor_id = donor_id
        self.request_id = request_id
        self.response_date = response_date
        self.status = status


class DonorBooking:

    def __init__(self, booking_id, donor_id,
                 booking_date, status):

        self.booking_id = booking_id
        self.donor_id = donor_id
        self.booking_date = booking_date
        self.status = status


# ==========================================
# 2. DONOR ACTIVITY MANAGEMENT
# ==========================================

class DonorActivityManagement:

    def __init__(self):

        self.responses = []
        self.bookings = []

    # Add Donor Response
    def add_response(self, response_id, donor_id,
                     request_id, status):

        response = DonorResponse(
            response_id,
            donor_id,
            request_id,
            date.today(),
            status
        )

        self.responses.append(response)

        print("Donor response added successfully.")

    # Add Donor Booking
    def add_booking(self, booking_id, donor_id, status):

        booking = DonorBooking(
            booking_id,
            donor_id,
            date.today(),
            status
        )

        self.bookings.append(booking)

        print("Donor booking added successfully.")


# ==========================================
# 3. DONOR ACTIVITY HISTORY
# ==========================================

class DonorActivityHistory:

    def __init__(self, activity_management):

        self.activity_management = activity_management

    def view_history(self, signed_in_donor):

        # Check Login
        if signed_in_donor is None:
            print("Access Denied: Please login first.")
            return

        print("\n====== DONOR ACTIVITY HISTORY ======")

        print("Donor ID:", signed_in_donor.user_id)

        # Display Donor Responses
        print("\n--- DONOR RESPONSES ---")

        found_response = False

        for response in self.activity_management.responses:

            if response.donor_id == signed_in_donor.user_id:

                print("Response ID:", response.response_id)
                print("Request ID:", response.request_id)
                print("Date:", response.response_date)
                print("Status:", response.status)

                found_response = True

        if not found_response:
            print("No responses found.")

        # Display Donor Bookings
        print("\n--- DONOR BOOKINGS ---")

        found_booking = False

        for booking in self.activity_management.bookings:

            if booking.donor_id == signed_in_donor.user_id:

                print("Booking ID:", booking.booking_id)
                print("Date:", booking.booking_date)
                print("Status:", booking.status)

                found_booking = True

        if not found_booking:
            print("No bookings found.")


# ==========================================
# 4. TESTING
# ==========================================

def test_donor_activity_history():

    from types import SimpleNamespace

    activity = DonorActivityManagement()

    history = DonorActivityHistory(activity)

    # Create Donors
    donor1 = SimpleNamespace(
        user_id=101,
        username="donor1",
        role="User"
    )

    donor2 = SimpleNamespace(
        user_id=102,
        username="donor2",
        role="User"
    )

    # Add Donor Responses
    activity.add_response(1, 101, 501, "Accepted")
    activity.add_response(2, 102, 502, "Pending")
    activity.add_response(3, 101, 503, "Rejected")

    # Add Donor Bookings
    activity.add_booking(1, 101, "Confirmed")
    activity.add_booking(2, 102, "Pending")
    activity.add_booking(3, 101, "Cancelled")

    # Test 1: Donor 101 views own history
    print("\nTest 1: Donor 101 viewing own history")
    history.view_history(donor1)

    # Test 2: Donor 102 views own history
    print("\nTest 2: Donor 102 viewing own history")
    history.view_history(donor2)

    # Test 3: Unauthenticated access
    print("\nTest 3: Unauthenticated access")
    history.view_history(None)


# ==========================================
# 5. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    test_donor_activity_history()
