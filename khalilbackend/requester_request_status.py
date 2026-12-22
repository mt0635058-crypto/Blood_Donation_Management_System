
# ==========================================
# 1. BLOOD REQUEST CLASS
# ==========================================

class BloodRequest:

    def __init__(self, request_id, requester_id,
                 blood_type, quantity):

        self.request_id = request_id
        self.requester_id = requester_id
        self.blood_type = blood_type
        self.quantity = quantity
        self.status = "Pending"


# ==========================================
# 2. REQUEST MANAGEMENT
# ==========================================

class RequestManagement:

    def __init__(self):
        self.requests = []

    # Create Request
    def add_request(self, request_id, requester_id,
                    blood_type, quantity):

        for request in self.requests:

            if request.request_id == request_id:
                print("Request ID already exists.")
                return

        if quantity <= 0:
            print("Invalid quantity.")
            return

        new_request = BloodRequest(
            request_id,
            requester_id,
            blood_type,
            quantity
        )

        self.requests.append(new_request)

        print("Blood request added successfully.")
        print("Status: Pending")

    # Search Request
    def search_request(self, request_id):

        for request in self.requests:

            if request.request_id == request_id:
                return request

        return None


# ==========================================
# 3. REQUEST STATUS MANAGEMENT
# ==========================================

class RequestStatusManagement:

    def __init__(self, request_management):
        self.request_management = request_management

        # Define allowed status transitions
        self.transitions = {
            "Pending": ["Approved", "Rejected", "Cancelled"],
            "Approved": ["Processing", "Cancelled"],
            "Processing": ["Completed"],
            "Completed": [],
            "Rejected": [],
            "Cancelled": []
        }

    # Update Request Status
    def update_status(self, user, request_id, new_status):

        if user is None:
            print("Access Denied: Please login first.")
            return

        request = self.request_management.search_request(
            request_id
        )

        if request is None:
            print("Request not found.")
            return

        # Check Request Ownership
        if user.role == "Requester":

            if request.requester_id != user.user_id:
                print("Access Denied: This is not your request.")
                return

            # Requesters can only cancel their requests
            if new_status != "Cancelled":
                print("Access Denied: Requesters can only cancel requests.")
                return

        # Check Staff Authorization
        elif user.role not in ["Coordinator", "Admin"]:
            print("Access Denied: Unauthorized role.")
            return

        # Validate New Status
        if new_status not in self.transitions:
            print("Invalid status.")
            return

        # Validate Status Transition
        if new_status not in self.transitions[request.status]:
            print("Invalid status transition.")
            print("Current Status:", request.status)
            print("Requested Status:", new_status)
            return

        # Update Status
        request.status = new_status

        print("Request status updated successfully.")
        print("New Status:", request.status)


# ==========================================
# 4. TESTING
# ==========================================

def test_request_status():

    from types import SimpleNamespace

    requests = RequestManagement()

    status_management = RequestStatusManagement(requests)

    # Create Users
    requester1 = SimpleNamespace(
        user_id=101,
        role="Requester"
    )

    requester2 = SimpleNamespace(
        user_id=102,
        role="Requester"
    )

    coordinator = SimpleNamespace(
        user_id=1,
        role="Coordinator"
    )

    normal_user = SimpleNamespace(
        user_id=103,
        role="User"
    )

    # Add Blood Requests
    requests.add_request(1, 101, "O+", 2)
    requests.add_request(2, 102, "A+", 3)

    # Test 1: Coordinator approves request
    print("\nTest 1: Coordinator approving request")
    status_management.update_status(
        coordinator, 1, "Approved"
    )

    # Test 2: Coordinator processes request
    print("\nTest 2: Coordinator processing request")
    status_management.update_status(
        coordinator, 1, "Processing"
    )

    # Test 3: Coordinator completes request
    print("\nTest 3: Coordinator completing request")
    status_management.update_status(
        coordinator, 1, "Completed"
    )

    # Test 4: Requester cancels own pending request
    print("\nTest 4: Requester cancelling own request")
    status_management.update_status(
        requester2, 2, "Cancelled"
    )

    # Test 5: Requester tries to modify another request
    print("\nTest 5: Requester modifying another request")
    status_management.update_status(
        requester2, 1, "Cancelled"
    )

    # Test 6: Normal user tries to approve request
    print("\nTest 6: Unauthorized user approving request")
    status_management.update_status(
        normal_user, 1, "Approved"
    )

    # Test 7: Invalid transition
    print("\nTest 7: Invalid status transition")
    status_management.update_status(
        coordinator, 1, "Pending"
    )


# ==========================================
# 5. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    test_request_status()
