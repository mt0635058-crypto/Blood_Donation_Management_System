
from collections import deque


# ==================================================
# 1. BLOOD REQUEST DATA STRUCTURE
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


# ==================================================
# 2. GLOBAL OBJECTS (QUEUE)
# ==================================================

# Queue (FIFO)
blood_requests = deque()

next_request_id = 1


# ==================================================
# 3. INPUT VALIDATION
# ==================================================

VALID_BLOOD_TYPES = [
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-"
]


def read_number(message):

    while True:

        value = input(message).strip()

        if value.isdigit() and int(value) > 0:
            return int(value)

        print("Invalid number. Try again.")


def read_blood_type():

    while True:

        blood_type = input("Enter Blood Type: ").strip().upper()

        if blood_type in VALID_BLOOD_TYPES:
            return blood_type

        print("Invalid blood type.")


# ==================================================
# 4. CREATE BLOOD REQUEST
# ==================================================

def create_blood_request():

    global next_request_id

    blood_type = read_blood_type()

    quantity = read_number("Enter Required Quantity: ")

    location = input("Enter Location: ")

    hospital = input("Enter Hospital Name: ")

    required_date = input("Enter Required Date (YYYY-MM-DD): ")

    request = BloodRequest(
        next_request_id,
        blood_type,
        quantity,
        location,
        hospital,
        required_date
    )

    # Enqueue (Add request to Queue)
    blood_requests.append(request)

    print("\nBlood request submitted successfully.")
    print("Request ID:", next_request_id)
    print("Request Status: Pending")

    next_request_id += 1


# ==================================================
# 5. TRACK REQUEST STATUS
# ==================================================

def track_request_status():

    request_id = read_number("Enter Request ID: ")

    found = False

    for request in blood_requests:

        if request.request_id == request_id:

            print("\n====== BLOOD REQUEST DETAILS ======")

            print("Request ID:", request.request_id)
            print("Blood Type:", request.blood_type)
            print("Quantity:", request.quantity)
            print("Location:", request.location)
            print("Hospital:", request.hospital)
            print("Required Date:", request.required_date)
            print("Status:", request.status)

            found = True
            break

    if not found:
        print("Request not found.")


# ==================================================
# 6. VIEW ALL SUBMITTED REQUESTS
# ==================================================

def view_blood_requests():

    if not blood_requests:
        print("No blood requests found.")
        return

    print("\n====== ALL BLOOD REQUESTS ======")

    for request in blood_requests:

        print("\nRequest ID:", request.request_id)
        print("Blood Type:", request.blood_type)
        print("Quantity:", request.quantity)
        print("Location:", request.location)
        print("Hospital:", request.hospital)
        print("Required Date:", request.required_date)
        print("Status:", request.status)


# ==================================================
# 7. UPDATE REQUEST STATUS
# ==================================================

def update_request_status():

    request_id = read_number("Enter Request ID: ")

    for request in blood_requests:

        if request.request_id == request_id:

            print("\nCurrent Status:", request.status)

            print("1. Pending")
            print("2. Approved")
            print("3. Rejected")
            print("4. Fulfilled")

            choice = input("Choose New Status: ")

            if choice == "1":
                request.status = "Pending"

            elif choice == "2":
                request.status = "Approved"

            elif choice == "3":
                request.status = "Rejected"

            elif choice == "4":
                request.status = "Fulfilled"

            else:
                print("Invalid choice.")
                return

            print("Request status updated successfully.")
            return

    print("Request not found.")


# ==================================================
# 8. MAIN MENU
# ==================================================

def main():

    while True:

        print("\n====== BLOOD REQUEST MANAGEMENT ======")

        print("1. Create Blood Request")
        print("2. Track Request Status")
        print("3. View All Blood Requests")
        print("4. Update Request Status")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            create_blood_request()

        elif choice == "2":
            track_request_status()

        elif choice == "3":
            view_blood_requests()

        elif choice == "4":
            update_request_status()

        elif choice == "0":
            print("Thank you for using the system.")
            break

        else:
            print("Invalid choice. Try again.")


# ==================================================
# 9. START PROGRAM
# ==================================================

if __name__ == "__main__":
    main()
