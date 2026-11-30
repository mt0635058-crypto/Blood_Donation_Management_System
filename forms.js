
// Blood Request Form Functionality

const bloodRequestForm = document.getElementById("blood-request-form");

if (bloodRequestForm) {

  const requiredDateInput = document.getElementById("required-date");
  const formMessage = document.getElementById("form-message");

  // Prevent selecting a past date
  const today = new Date();
  const localToday = new Date(
    today.getTime() - today.getTimezoneOffset() * 60000
  ).toISOString().split("T")[0];

  requiredDateInput.min = localToday;

  bloodRequestForm.addEventListener("submit", function (event) {

    event.preventDefault();

    // Get form values
    const bloodType = document.getElementById("blood-group").value;
    const quantity = Number(document.getElementById("quantity").value);
    const location = document.getElementById("location").value.trim();
    const hospitalName = document.getElementById("hospital").value.trim();
    const requiredDate = requiredDateInput.value;

    // Validate the information
    if (
      !bloodType ||
      !Number.isInteger(quantity) ||
      quantity < 1 ||
      !location ||
      !hospitalName ||
      !requiredDate
    ) {
      showMessage("Please complete all fields correctly.", "error");
      return;
    }

    if (requiredDate < localToday) {
      showMessage("Please select today or a future date.", "error");
      return;
    }

    // Create a demo request
    const bloodRequest = {
      bloodType: bloodType,
      quantity: quantity,
      location: location,
      hospitalName: hospitalName,
      requiredDate: requiredDate,
      requestStatus: "Pending",
      requestDate: new Date().toISOString()
    };

    // Save the demo request in the browser
    try {
      const savedRequests = JSON.parse(
        localStorage.getItem("bloodRequests") || "[]"
      );

    savedRequests.push(bloodRequest);
localStorage.setItem("bloodRequests", JSON.stringify(savedRequests));

showMessage(
  "Your blood request was submitted successfully!",
  "success"
);

// Return to index.html and open the Overview
// Save the request, then navigate to the overview
bloodRequestForm.reset();

setTimeout(() => {
  window.location.assign("./index.html?openOverview=true");
}, 1000);

    } catch (error) {
      showMessage(
        "Something went wrong while saving your request. Please try again.",
        "error"
      );
    }
  });

  function showMessage(message, type) {
    formMessage.textContent = message;
    formMessage.className = "form-message " + type;
  }
}
/* ---------- Open Overview after blood request submission ---------- */

const pageParams = new URLSearchParams(window.location.search);

if (pageParams.get("openOverview") === "true") {
  session.loggedIn = true;
  session.name = "there";

  updateNav();
  openDashboard("overview");
}

