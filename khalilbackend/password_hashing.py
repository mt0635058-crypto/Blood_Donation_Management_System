
import hashlib
import secrets


# ==================================================
# 1. USER DATA STRUCTURE
# ==================================================

class User:

    def __init__(self, user_id, name, email, password_hash, salt):

        self.user_id = user_id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.salt = salt


# ==================================================
# 2. GLOBAL OBJECTS
# ==================================================

# Users list
users = []

next_user_id = 1


# ==================================================
# 3. PASSWORD HASHING
# ==================================================

def hash_password(password, salt):

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        100000
    )

    return password_hash.hex()


# ==================================================
# 4. REGISTER USER
# ==================================================

def register_user():

    global next_user_id

    name = input("Enter Name: ")

    email = input("Enter Email: ").strip().lower()

    # Check duplicate email
    for user in users:

        if user.email == email:
            print("Email already registered.")
            return

    password = input("Enter Password: ")

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    # Generate unique random salt
    salt = secrets.token_bytes(16)

    # Hash password before storing
    password_hash = hash_password(password, salt)

    new_user = User(
        next_user_id,
        name,
        email,
        password_hash,
        salt.hex()
    )

    users.append(new_user)

    print("\nAccount registered successfully.")
    print("User ID:", next_user_id)

    next_user_id += 1


# ==================================================
# 5. VERIFY PASSWORD (LOGIN)
# ==================================================

def verify_password():

    email = input("Enter Email: ").strip().lower()

    password = input("Enter Password: ")

    for user in users:

        if user.email == email:

            salt = bytes.fromhex(user.salt)

            entered_hash = hash_password(password, salt)

            if secrets.compare_digest(
                entered_hash,
                user.password_hash
            ):

                print("Login successful.")
                return

            else:

                print("Incorrect password.")
                return

    print("User not found.")


# ==================================================
# 6. VIEW USERS (WITHOUT PASSWORDS)
# ==================================================

def view_users():

    if not users:
        print("No users found.")
        return

    print("\n====== REGISTERED USERS ======")

    for user in users:

        print("User ID:", user.user_id)
        print("Name:", user.name)
        print("Email:", user.email)
        print("Password: Protected")
        print("------------------------")


# ==================================================
# 7. MAIN MENU
# ==================================================

def main():

    while True:

        print("\n====== PASSWORD SECURITY SYSTEM ======")

        print("1. Register User")
        print("2. Login")
        print("3. View Users")
        print("0. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            register_user()

        elif choice == "2":
            verify_password()

        elif choice == "3":
            view_users()

        elif choice == "0":
            print("Thank you.")
            break

        else:
            print("Invalid choice. Try again.")


# ==================================================
# 8. START PROGRAM
# ==================================================

if __name__ == "__main__":
    main()
