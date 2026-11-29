
from collections import deque
from datetime import date


# ==================================================
# 1. DATA STRUCTURES
# ==================================================

class BloodRequest:

    def __init__(self, request_id, blood_type, quantity,
                 location, hospital, required_date):

        self.request_id = request_id
        self.blood_type = blood_type
        self.quantity = quantity
        self.location = location
        self.hospital = hospital
        self.required_date = required_date
        self.status = "Pending"


class DonorResponse:

    def __init__(self, request_id, donor_id, response_status, response_date):

        self.request_id = request_id
        self.donor_id = donor_id
        self.response_status = response_status
        self.response_date = response_date


# ==================================================
# 2. GLOBAL OBJECTS
# ==================================================

# Queue (FIFO)
blood_requests = deque()

# Donor responses
donor_responses = []

# Donors (Singly Linked List)
donors = []


# ==================================================
# 3. INPUT VALIDATION
# ==================================================

def read_number(message):

    while True:

        value = input(message).strip()

        if value.isdigit() and int(value) > 0:
            return int(value)

        print("Invalid number. Try again.")


# ==================================================
# 4. VIEW AVAILABLE BLOOD REQUESTS
# ==================================================

def view_available_requests():

    available = False

    print("\n====== AVAILABLE BLOOD REQUESTS ======")

    for request in blood_requests:

        if request.status == "Pending":

            print("\nRequest ID:", request.request_id)
            print("Blood Type:", request.blood_type)
            print("Quantity:", request.quantity)
            print("Location:", request.location)
            print("Hospital:", request.hospital)
            print("Required Date:", request.required_date)
            print("Status:", request.status)

            available = True

    if not available:
        print("No available blood requests.")


# ==================================================
# 5. ACCEPT OR REJECT BLOOD REQUEST
# ==================================================

def respond_to_blood_request():

    donor_id = read_number("Enter Donor ID: ")

    request_id = read_number("Enter Request ID: ")

    selected_request = None

    for request in blood_requests:

        if request.request_id == request_id:
            selected_request = request
            break

    if selected_request is None:
        print("Blood request not found.")
        return

    if selected_request.status != "Pending":
        print("This request is no longer available.")
        return

    print("\n1. Accept Request")
    print("2. Reject Request")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        response_status = "Accepted"

    elif choice == "2":
        response_status = "Rejected"

    else:
        print("Invalid choice.")
        return

    response_date = date.today()

    response = DonorResponse(
        request_id,
        donor_id,
        response_status,
        response_date
    )

    # Save response
    donor_responses.append(response)

    print("\nResponse submitted successfully.")
    print("Request ID:", request_id)
    print("Donor ID:", donor_id)
    print("Response Status:", response_status)
    print("Response Date:", response_date)


# ==================================================
# 6. VIEW DONOR RESPONSES
# ==================================================

def view_donor_responses():

    if not donor_responses:
        print("No donor responses found.")
        return

    print("\n====== DONOR RESPONSES ======")

    for response in donor_responses:

        print("\nRequest ID:", response.request_id)
        print("Donor ID:", response.donor_id)
        print("Response Status:", response.response_status)
        print("Response Date:", response.response_date)


# ==================================================
# 7. MAIN MENU
# ==================================================

def main():

    while True:

        print("\n====== DONOR RESPONSE MANAGEMENT ======")

        print("1. View Available Blood Requests")
        print("2. Accept or Reject Blood Request")
        print("3. View Donor Responses")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            view_available_requests()

        elif choice == "2":
            respond_to_blood_request()

        elif choice == "3":
            view_donor_responses()

        elif choice == "0":
            print("Thank you for using the system.")
            break

        else:
            print("Invalid choice. Try again.")


# ==================================================
# 8. START PROGRAM
# ==================================================

if __name__ == "__main__":
    main()
