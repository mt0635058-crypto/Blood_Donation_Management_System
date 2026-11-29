
from datetime import date
from collections import deque


# ==================================================
# 1. DATA STRUCTURES
# ==================================================

class DonationRecord:
    # Doubly Linked List (DLL)
    def __init__(self, unit_id, donation_date):
        self.unit_id = unit_id
        self.donation_date = donation_date
        self.prev = None
        self.next = None


class Donor:
    # Singly Linked List (SLL)
    def __init__(self, donor_id, name, age, blood_type, phone, address):
        self.donor_id = donor_id
        self.name = name
        self.age = age
        self.blood_type = blood_type
        self.phone = phone
        self.address = address
        self.history_head = None
        self.next = None


class BloodUnit:
    # Binary Search Tree (BST)
    def __init__(self, unit_id, blood_type, expiry_date):
        self.unit_id = unit_id
        self.blood_type = blood_type
        self.expiry_date = expiry_date
        self.available = True
        self.left = None
        self.right = None


# ==================================================
# 2. DONORS (SINGLY LINKED LIST)
# ==================================================

class DonorManagement:

    def __init__(self):
        self.head = None

    def add_donor(self, donor_id, name, age, blood_type, phone, address):

        if self.search_donor(donor_id):
            print("Donor ID already exists.")
            return

        new_donor = Donor(
            donor_id, name, age, blood_type, phone, address
        )

        if self.head is None:
            self.head = new_donor
        else:
            temp = self.head

            while temp.next:
                temp = temp.next

            temp.next = new_donor

        print("Donor added successfully.")

    def search_donor(self, donor_id):

        temp = self.head

        while temp:
            if temp.donor_id == donor_id:
                return temp

            temp = temp.next

        return None

    def remove_donor(self, donor_id):

        if self.head is None:
            print("No donors found.")
            return

        if self.head.donor_id == donor_id:
            self.head = self.head.next
            print("Donor removed.")
            return

        temp = self.head

        while temp.next and temp.next.donor_id != donor_id:
            temp = temp.next

        if temp.next:
            temp.next = temp.next.next
            print("Donor removed.")
        else:
            print("Donor not found.")

    def display_donors(self):

        temp = self.head

        if temp is None:
            print("No donors found.")
            return

        while temp:
            print(
                "ID:", temp.donor_id,
                "| Name:", temp.name,
                "| Age:", temp.age,
                "| Blood Type:", temp.blood_type,
                "| Phone:", temp.phone,
                "| Address:", temp.address
            )

            temp = temp.next


# ==================================================
# 3. BLOOD INVENTORY (BINARY SEARCH TREE)
# ==================================================

class BloodInventory:

    def __init__(self):
        self.root = None

    def insert(self, node, unit_id, blood_type, expiry_date):

        if node is None:
            return BloodUnit(unit_id, blood_type, expiry_date)

        if unit_id < node.unit_id:
            node.left = self.insert(
                node.left, unit_id, blood_type, expiry_date
            )
        else:
            node.right = self.insert(
                node.right, unit_id, blood_type, expiry_date
            )

        return node

    def add_unit(self, unit_id, blood_type, expiry_date):

        if self.search_unit(unit_id):
            print("Blood Unit ID already exists.")
            return

        self.root = self.insert(
            self.root, unit_id, blood_type, expiry_date
        )

        print("Blood unit added successfully.")

    def search(self, node, unit_id):

        if node is None or node.unit_id == unit_id:
            return node

        if unit_id < node.unit_id:
            return self.search(node.left, unit_id)

        return self.search(node.right, unit_id)

    def search_unit(self, unit_id):
        return self.search(self.root, unit_id)

    def remove(self, node, unit_id):

        if node is None:
            return None

        if unit_id < node.unit_id:
            node.left = self.remove(node.left, unit_id)

        elif unit_id > node.unit_id:
            node.right = self.remove(node.right, unit_id)

        else:

            if node.left is None:
                return node.right

            elif node.right is None:
                return node.left

            temp = node.right

            while temp.left:
                temp = temp.left

            node.unit_id = temp.unit_id
            node.blood_type = temp.blood_type
            node.expiry_date = temp.expiry_date
            node.available = temp.available

            node.right = self.remove(node.right, temp.unit_id)

        return node

    def remove_unit(self, unit_id):

        if self.search_unit(unit_id) is None:
            print("Blood unit not found.")
            return

        self.root = self.remove(self.root, unit_id)
        print("Blood unit removed.")

    def display(self, node):

        if node is None:
            return

        self.display(node.left)

        status = "Available" if node.available else "Issued"

        print(
            "Unit ID:", node.unit_id,
            "| Blood Type:", node.blood_type,
            "| Expiry Date:", node.expiry_date,
            "| Status:", status
        )

        self.display(node.right)

    def display_units(self):

        if self.root is None:
            print("No blood units found.")
        else:
            self.display(self.root)


# ==================================================
# 4. DONATION HISTORY (DOUBLY LINKED LIST)
# ==================================================

def add_donation_record(donor, unit_id, donation_date):

    new_record = DonationRecord(unit_id, donation_date)

    if donor.history_head is None:
        donor.history_head = new_record
        return

    temp = donor.history_head

    while temp.next:
        temp = temp.next

    temp.next = new_record
    new_record.prev = temp


def view_donation_history(donor):

    temp = donor.history_head

    if temp is None:
        print("No donation history.")
        return

    while temp:
        print(
            "Unit ID:", temp.unit_id,
            "| Donation Date:", temp.donation_date
        )

        temp = temp.next


# ==================================================
# 5. GLOBAL OBJECTS (STACK AND QUEUE)
# ==================================================

donors = DonorManagement()
inventory = BloodInventory()

# Stack (LIFO)
recent_donations = []

# Queue (FIFO)
blood_requests = deque()

next_request_id = 1


# ==================================================
# 6. INPUT VALIDATION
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
# 7. MENU OPERATIONS
# ==================================================

def add_donor_menu():

    donor_id = read_number("Enter Donor ID: ")

    name = input("Enter Name: ")
    age = read_number("Enter Age: ")

    if age < 18 or age > 65:
        print("Age outside the demonstration's accepted range.")
        return

    blood_type = read_blood_type()
    phone = input("Enter Phone: ")
    address = input("Enter Address: ")

    donors.add_donor(
        donor_id, name, age, blood_type, phone, address
    )


def search_donor_menu():

    donor_id = read_number("Enter Donor ID: ")

    donor = donors.search_donor(donor_id)

    if donor is None:
        print("Donor not found.")
    else:
        print("ID:", donor.donor_id)
        print("Name:", donor.name)
        print("Blood Type:", donor.blood_type)
        print("Phone:", donor.phone)


def add_blood_unit_menu():

    unit_id = read_number("Enter Blood Unit ID: ")
    blood_type = read_blood_type()
    expiry_date = input("Enter Expiry Date (YYYY-MM-DD): ")

    inventory.add_unit(unit_id, blood_type, expiry_date)


def search_blood_unit_menu():

    unit_id = read_number("Enter Blood Unit ID: ")

    unit = inventory.search_unit(unit_id)

    if unit is None:
        print("Blood unit not found.")
    else:
        print("Unit ID:", unit.unit_id)
        print("Blood Type:", unit.blood_type)
        print("Expiry Date:", unit.expiry_date)


# ==================================================
# 8. REGISTER BLOOD DONATION
# ==================================================

def register_blood_donation():

    donor_id = read_number("Enter Donor ID: ")

    donor = donors.search_donor(donor_id)

    if donor is None:
        print("Donor not found.")
        return

    confirm = input(
        "Has the donation been completed and approved by qualified staff? (yes/no): "
    ).strip().lower()

    if confirm != "yes":
        print("Donation not registered.")
        return

    unit_id = read_number("Enter New Blood Unit ID: ")

    if inventory.search_unit(unit_id):
        print("Blood Unit ID already exists.")
        return

    expiry_date = input("Enter Unit Expiry Date (YYYY-MM-DD): ")

    today = date.today()

    inventory.add_unit(unit_id, donor.blood_type, expiry_date)

    add_donation_record(donor, unit_id, today)

    # Push into Stack
    recent_donations.append(
        (donor.name, unit_id, today)
    )

    print("Donation registered successfully.")


# ==================================================
# 9. VIEW DONATION HISTORY
# ==================================================

def view_history_menu():

    donor_id = read_number("Enter Donor ID: ")

    donor = donors.search_donor(donor_id)

    if donor is None:
        print("Donor not found.")
    else:
        view_donation_history(donor)


# ==================================================
# 10. BLOOD REQUEST QUEUE
# ==================================================

def add_blood_request():

    global next_request_id

    hospital = input("Enter Hospital Name: ")
    blood_type = read_blood_type()

    request = {
        "id": next_request_id,
        "hospital": hospital,
        "blood_type": blood_type
    }

    # Enqueue
    blood_requests.append(request)

    print("Request added. ID:", next_request_id)

    next_request_id += 1


def process_blood_request():

    if not blood_requests:
        print("No requests available.")
        return

    request = blood_requests[0]

    print("Hospital:", request["hospital"])
    print("Blood Type:", request["blood_type"])

    print("Exact blood-type matching is used for this classroom simulation.")

    unit_id = read_number("Enter the authorized compatible unit ID: ")

    unit = inventory.search_unit(unit_id)

    if unit is None:
        print("Blood unit not found.")
        return

    if not unit.available:
        print("Blood unit is already issued.")
        return

    if unit.blood_type != request["blood_type"]:
        print("Blood type does not match.")
        return

    confirm = input(
        "Has the unit been authorized for issue by qualified staff? (yes/no): "
    ).strip().lower()

    if confirm != "yes":
        print("Request not processed.")
        return

    unit.available = False

    # Dequeue
    blood_requests.popleft()

    print("Blood request processed successfully.")


# ==================================================
# 11. RECENT DONATIONS (STACK)
# ==================================================

def view_recent_donations():

    if not recent_donations:
        print("No recent donations.")
        return

    print("Recent Donations (Newest First):")

    # Stack: Last In First Out
    for donation in reversed(recent_donations):

        print(
            "Donor:", donation[0],
            "| Unit ID:", donation[1],
            "| Date:", donation[2]
        )


# ==================================================
# 12. MAIN MENU
# ==================================================

def main():

    while True:

        print("\n====== BLOOD DONATION MANAGEMENT SYSTEM ======")

        print("1. Add Donor")
        print("2. Remove Donor")
        print("3. Display All Donors")
        print("4. Search Donor")
        print("5. Add Blood Unit")
        print("6. Remove Blood Unit")
        print("7. Display Blood Inventory")
        print("8. Search Blood Unit")
        print("9. Register Blood Donation")
        print("10. View Donation History")
        print("11. Add Blood Request")
        print("12. Process Blood Request")
        print("13. View Recent Donations")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_donor_menu()

        elif choice == "2":
            donor_id = read_number("Enter Donor ID: ")
            donors.remove_donor(donor_id)

        elif choice == "3":
            donors.display_donors()

        elif choice == "4":
            search_donor_menu()

        elif choice == "5":
            add_blood_unit_menu()

        elif choice == "6":
            unit_id = read_number("Enter Blood Unit ID: ")
            inventory.remove_unit(unit_id)

        elif choice == "7":
            inventory.display_units()

        elif choice == "8":
            search_blood_unit_menu()

        elif choice == "9":
            register_blood_donation()

        elif choice == "10":
            view_history_menu()

        elif choice == "11":
            add_blood_request()

        elif choice == "12":
            process_blood_request()

        elif choice == "13":
            view_recent_donations()

        elif choice == "0":
            print("Thank you for using the system.")
            break

        else:
            print("Invalid choice. Try again.")


# ==================================================
# 13. START PROGRAM
# ==================================================

if __name__ == "__main__":
    main()
