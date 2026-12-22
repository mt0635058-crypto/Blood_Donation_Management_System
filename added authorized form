
from datetime import date


# ==========================================
# 1. MEDICAL FORM CLASS
# ==========================================

class MedicalForm:

    def __init__(self, form_id, donor_id, medical_info):

        self.form_id = form_id
        self.donor_id = donor_id
        self.medical_info = medical_info
        self.status = "Pending"


# ==========================================
# 2. MEDICAL FORM MANAGEMENT
# ==========================================

class MedicalFormManagement:

    def __init__(self):
        self.forms = []

    # Submit Medical Form
    def submit_form(self, form_id, donor_id, medical_info):

        for form in self.forms:
            if form.form_id == form_id:
                print("Form ID already exists.")
                return

        new_form = MedicalForm(
            form_id, donor_id, medical_info
        )

        self.forms.append(new_form)

        print("Medical form submitted successfully.")
        print("Status: Pending")

    # List Pending Forms
    def list_pending_forms(self, staff):

        if staff is None or staff.role not in [
            "Coordinator", "Medical Staff"
        ]:
            print("Access Denied: Authorized staff only.")
            return

        found = False

        print("\n====== PENDING MEDICAL FORMS ======")

        for form in self.forms:

            if form.status == "Pending":

                print("Form ID:", form.form_id)
                print("Donor ID:", form.donor_id)

                found = True

        if not found:
            print("No pending forms found.")

    # View Medical Form Details
    def view_form(self, staff, form_id):

        if staff is None or staff.role not in [
            "Coordinator", "Medical Staff"
        ]:
            print("Access Denied: Medical data is restricted.")
            return None

        for form in self.forms:

            if form.form_id == form_id:

                print("\n====== MEDICAL FORM DETAILS ======")
                print("Form ID:", form.form_id)
                print("Donor ID:", form.donor_id)
                print("Medical Information:", form.medical_info)
                print("Status:", form.status)

                return form

        print("Medical form not found.")
        return None


# ==========================================
# 3. AUDIT TRAIL
# ==========================================

class AuditTrail:

    def __init__(self):
        self.records = []

    def add_record(self, staff, form_id, decision):

        record = {
            "staff": staff.username,
            "form_id": form_id,
            "decision": decision,
            "date": date.today()
        }

        self.records.append(record)

        print("Review action recorded in audit trail.")

    def display_records(self):

        print("\n====== AUDIT TRAIL ======")

        if not self.records:
            print("No review records found.")
            return

        for record in self.records:

            print(
                "Staff:", record["staff"],
                "| Form ID:", record["form_id"],
                "| Decision:", record["decision"],
                "| Date:", record["date"]
            )


# ==========================================
# 4. MEDICAL FORM REVIEW
# ==========================================

class MedicalFormReview:

    def __init__(self, form_management, audit):
        self.form_management = form_management
        self.audit = audit

    def review_form(self, staff, form_id, decision):

        # Check Staff Authorization
        if staff is None or staff.role not in [
            "Coordinator", "Medical Staff"
        ]:
            print("Access Denied: Only authorized staff can review forms.")
            return

        # Validate Decision
        if decision not in ["Approved", "Rejected"]:
            print("Invalid decision. Choose Approved or Rejected.")
            return

        # Find Form
        form = None

        for item in self.form_management.forms:

            if item.form_id == form_id:
                form = item
                break

        if form is None:
            print("Medical form not found.")
            return

        # Validate Status Transition
        if form.status != "Pending":
            print("Review denied: Form has already been reviewed.")
            return

        # Require Explicit Human Decision
        confirm = input(
            "Confirm your decision (yes/no): "
        ).strip().lower()

        if confirm != "yes":
            print("Review cancelled.")
            return

        # Update Form Status
        form.status = decision

        # Save Audit Record
        self.audit.add_record(
            staff, form_id, decision
        )

        print("Medical form reviewed successfully.")
        print("New Status:", form.status)


# ==========================================
# 5. TESTING
# ==========================================

def test_medical_form_review():

    from types import SimpleNamespace

    forms = MedicalFormManagement()
    audit = AuditTrail()

    review = MedicalFormReview(forms, audit)

    # Test Staff Accounts
    coordinator = SimpleNamespace(
        username="coordinator1",
        role="Coordinator"
    )

    medical_staff = SimpleNamespace(
        username="medical1",
        role="Medical Staff"
    )

    normal_user = SimpleNamespace(
        username="user1",
        role="User"
    )

    # Submit Medical Forms
    forms.submit_form(
        1, 101, "Medical information of donor 101"
    )

    forms.submit_form(
        2, 102, "Medical information of donor 102"
    )

    # Test 1: Authorized Staff Listing Pending Forms
    print("\nTest 1: Coordinator viewing pending forms")
    forms.list_pending_forms(coordinator)

    # Test 2: Unauthorized User Viewing Forms
    print("\nTest 2: Normal user viewing pending forms")
    forms.list_pending_forms(normal_user)

    # Test 3: Authorized Staff Viewing Medical Information
    print("\nTest 3: Medical Staff viewing form")
    forms.view_form(medical_staff, 1)

    # Test 4: Unauthorized User Viewing Medical Information
    print("\nTest 4: Normal user viewing medical information")
    forms.view_form(normal_user, 1)

    # Test 5: Explicit Review Decision
    print("\nTest 5: Coordinator reviewing form")
    review.review_form(coordinator, 1, "Approved")

    # Test 6: Attempt to Review the Same Form Again
    print("\nTest 6: Reviewing an already reviewed form")
    review.review_form(medical_staff, 1, "Rejected")

    # Test 7: Invalid Decision
    print("\nTest 7: Invalid review decision")
    review.review_form(coordinator, 2, "Waiting")

    # Test 8: Display Audit Trail
    print("\nTest 8: Display audit records")
    audit.display_records()


# ==========================================
# 6. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    test_medical_form_review()
