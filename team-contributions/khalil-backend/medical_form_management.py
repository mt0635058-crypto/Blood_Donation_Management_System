
# ==================================================
# 1. MEDICAL FORM CLASS
# ==================================================

class MedicalForm:

    def __init__(self, form_id, donor_id, answers):
        self.form_id = form_id
        self.donor_id = donor_id
        self.answers = answers
        self.review_status = "Pending"


# ==================================================
# 2. MEDICAL FORM MANAGEMENT
# ==================================================

class MedicalFormManagement:

    def __init__(self):
        self.forms = []
        self.next_form_id = 1

    # ----------------------------------------------
    # MEDICAL QUESTIONS
    # ----------------------------------------------

    def get_medical_questions(self):

        return [
            "Are you feeling healthy today?",
            "Have you had fever or infection recently?",
            "Do you have any chronic medical conditions?",
            "Are you currently taking any medication?",
            "Have you had any surgery recently?",
            "Have you received a blood transfusion before?",
            "Are you pregnant or breastfeeding?",
            "Have you experienced problems during a previous blood donation?"
        ]

    # ----------------------------------------------
    # VALIDATE MEDICAL ANSWERS
    # ----------------------------------------------

    def validate_answers(self, answers):

        if len(answers) != 8:
            print("All questions must be answered.")
            return False

        for answer in answers:

            if answer not in ["yes", "no"]:
                print("Invalid answer. Enter Yes or No.")
                return False

        return True

    # ----------------------------------------------
    # SUBMIT MEDICAL FORM
    # ----------------------------------------------

    def submit_medical_form(self, donor_id):

        questions = self.get_medical_questions()

        print("\n====== DONOR MEDICAL FORM ======")

        answers = []

        for question in questions:

            while True:

                answer = input(
                    question + " (Yes/No): "
                ).strip().lower()

                if answer in ["yes", "no"]:
                    answers.append(answer)
                    break

                print("Invalid answer. Try again.")

        if not self.validate_answers(answers):
            print("Medical form submission failed.")
            return

        new_form = MedicalForm(
            self.next_form_id,
            donor_id,
            answers
        )

        self.forms.append(new_form)

        self.next_form_id += 1

        print("Medical form submitted successfully.")
        print("Review Status: Pending")

    # ----------------------------------------------
    # SEARCH MEDICAL FORM
    # ----------------------------------------------

    def search_medical_form(self, form_id):

        for form in self.forms:

            if form.form_id == form_id:
                return form

        return None

    # ----------------------------------------------
    # RETRIEVE MEDICAL FORM STATUS
    # ----------------------------------------------

    def get_medical_form_status(self, donor_id):

        for form in reversed(self.forms):

            if form.donor_id == donor_id:

                print("Form ID:", form.form_id)
                print("Review Status:", form.review_status)

                return form.review_status

        print("No medical form found.")
        return None

    # ----------------------------------------------
    # VIEW MEDICAL FORM DETAILS
    # ----------------------------------------------

    def view_medical_form(self, donor_id):

        questions = self.get_medical_questions()

        for form in reversed(self.forms):

            if form.donor_id == donor_id:

                print("\n====== MEDICAL FORM DETAILS ======")

                print("Form ID:", form.form_id)
                print("Donor ID:", form.donor_id)

                for i in range(len(questions)):

                    print(
                        questions[i],
                        "Answer:",
                        form.answers[i].capitalize()
                    )

                print("Review Status:", form.review_status)

                return

        print("No medical form found.")

    # ----------------------------------------------
    # UPDATE REVIEW STATUS
    # ----------------------------------------------

    def update_review_status(self, form_id, status):

        form = self.search_medical_form(form_id)

        if form is None:
            print("Medical form not found.")
            return

        if status not in ["Pending", "Approved", "Rejected"]:
            print("Invalid review status.")
            return

        form.review_status = status

        print("Medical form status updated successfully.")
# ==================================================
# 3. MAIN
# ==================================================

medical_management = MedicalFormManagement()

while True:

    print("\n====== MEDICAL FORM MENU ======")
    print("1. Submit Medical Form")
    print("2. View Medical Form")
    print("3. Check Medical Form Status")
    print("4. Update Review Status")
    print("5. Exit")

    choice = input("Enter your choice: ")

    if choice == "1":

        donor_id = input("Enter Donor ID: ")

        medical_management.submit_medical_form(donor_id)

    elif choice == "2":

        donor_id = input("Enter Donor ID: ")

        medical_management.view_medical_form(donor_id)

    elif choice == "3":

        donor_id = input("Enter Donor ID: ")

        medical_management.get_medical_form_status(donor_id)

    elif choice == "4":

        form_id = int(input("Enter Form ID: "))

        print("1. Pending")
        print("2. Approved")
        print("3. Rejected")

        status_choice = input("Choose new status: ")

        if status_choice == "1":
            status = "Pending"
        elif status_choice == "2":
            status = "Approved"
        elif status_choice == "3":
            status = "Rejected"
        else:
            print("Invalid choice.")
            continue

        medical_management.update_review_status(form_id, status)

    elif choice == "5":

        print("Exiting Medical Form Management.")
        break

    else:

        print("Invalid choice. Try again.")
