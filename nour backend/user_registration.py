from datetime import date, datetime


# ==================================================
# 1. DATA STRUCTURES
# ==================================================

class User:

    def __init__(self, user_id, first_name, last_name, email,
                 password, phone, date_of_birth, user_role):

        self.user_id = user_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.password = password
        self.phone = phone
        self.date_of_birth = date_of_birth
        self.user_role = user_role
        self.next = None


class DonorProfile:

    def __init__(self, donor_id, user_id):

        self.donor_id = donor_id
        self.user_id = user_id


# ==================================================
# 2. GLOBAL OBJECTS
# ==================================================

# Singly Linked List (SLL)
users_head = None

# DONOR_PROFILE records
donor_profiles = []

next_user_id = 1
next_donor_id = 1


# ==================================================
# 3. INPUT VALIDATION
# ==================================================

def read_name(message):

    while True:

        name = input(message).strip()

        if name and name.replace(" ", "").isalpha():
            return name

        print("Invalid name. Try again.")


def read_email():

    while True:

        email = input("Enter Email: ").strip().lower()

        if "@" in email and "." in email.split("@")[-1]:
            return email

        print("Invalid email address.")


def read_password():

    while True:

        password = input("Enter Password: ")

        if len(password) >= 8:
            return password

        print("Password must contain at least 8 characters.")


def read_phone():

    while True:

        phone = input("Enter Phone Number: ").strip()

        if phone.isdigit() and len(phone) >= 10:
            return phone

        print("Invalid phone number.")


def read_date_of_birth():

    while True:

        dob = input("Enter Date of Birth (YYYY-MM-DD): ").strip()

        try:

            birth_date = datetime.strptime(dob, "%Y-%m-%d").date()

            if birth_date >= date.today():
                print("Date of birth must be in the past.")
                continue

            return birth_date

        except ValueError:

            print("Invalid date format. Try again.")


def read_user_role():

    while True:

        print("\nSelect User Role:")
        print("1. Donor")
        print("2. Hospital")
        print("3. Admin")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            return "Donor"

        elif choice == "2":
            return "Hospital"

        elif choice == "3":
            return "Admin"

        else:
            print("Invalid choice.")


# ==================================================
# 4. SEARCH USER
# ==================================================

def search_user(email):

    global users_head

    temp = users_head

    while temp:

        if temp.email == email:
            return temp

        temp = temp.next

    return None


# ==================================================
# 5. REGISTER ACCOUNT
# ==================================================

def register_account():

    global users_head
    global next_user_id
    global next_donor_id

    print("\n====== USER REGISTRATION ======")

    first_name = read_name("Enter First Name: ")

    last_name = read_name("Enter Last Name: ")

    email = read_email()

    if search_user(email):
        print("Email already registered.")
        return

    password = read_password()

    phone = read_phone()

    dob = read_date_of_birth()

    user_role = read_user_role()

    new_user = User(
        next_user_id,
        first_name,
        last_name,
        email,
        password,
        phone,
        dob,
        user_role
    )

    # Insert into Singly Linked List
    if users_head is None:

        users_head = new_user

    else:

        temp = users_head

        while temp.next:
            temp = temp.next

        temp.next = new_user

    print("\nAccount registered successfully!")
    print("User ID:", next_user_id)
    print("User Role:", user_role)

    # Create DONOR_PROFILE for donor accounts
    if user_role == "Donor":

        new_profile = DonorProfile(
            next_donor_id,
            next_user_id
        )

        donor_profiles.append(new_profile)

        print("Donor Profile created successfully.")
        print("Donor ID:", next_donor_id)

        next_donor_id += 1

    next_user_id += 1


# ==================================================
# 6. VIEW REGISTERED USERS
# ==================================================

def view_users():

    if users_head is None:

        print("No registered users found.")
        return

    print("\n====== REGISTERED USERS ======")

    temp = users_head

    while temp:

        print("\nUser ID:", temp.user_id)
        print("First Name:", temp.first_name)
        print("Last Name:", temp.last_name)
        print("Email:", temp.email)
        print("Phone:", temp.phone)
        print("Date of Birth:", temp.date_of_birth)
        print("User Role:", temp.user_role)

        temp = temp.next


# ==================================================
# 7. VIEW DONOR PROFILES
# ==================================================

def view_donor_profiles():

    if not donor_profiles:

        print("No donor profiles found.")
        return

    print("\n====== DONOR PROFILES ======")

    for profile in donor_profiles:

        print("\nDonor ID:", profile.donor_id)
        print("User ID:", profile.user_id)


# ==================================================
# 8. MAIN MENU
# ==================================================

def main():

    while True:

        print("\n====== USER REGISTRATION MANAGEMENT ======")

        print("1. Register Account")
        print("2. View Registered Users")
        print("3. View Donor Profiles")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            register_account()

        elif choice == "2":
            view_users()

        elif choice == "3":
            view_donor_profiles()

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