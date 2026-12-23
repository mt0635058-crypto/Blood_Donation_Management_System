// Replace these local mutations with the integration owner's booking and donation API calls.
staffData.donations = [
  { id: "DN-101", booking: "BK-101", status: "Pending" },
  { id: "DN-102", booking: "BK-102", status: "Collected" }
];
const sampleHospitals = ["Central Hospital", "West Clinic", "North Hospital"];

function staffSaveAvailable() {
  if (document.getElementById("simulate-save-error").checked) {
    staffNotice("The sample save failed. Your entries are still here. Turn off the simulated error and retry.", true);
    return false;
  }
  return true;
}

function localToday() {
  const now = new Date();
  return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
}

function bookingDetails(booking) {
  return '<dl class="staff-details"><dt>Hospital</dt><dd>' + htmlText(booking.hospital) +
    '</dd><dt>Appointment</dt><dd>' + htmlText(booking.date) + " · " + htmlText(booking.time) + '</dd></dl>';
}

registerStaffPanel("bookings", "Booking management", () => {
  const donors = [...new Set(staffData.reviews.map((review) => review.donor))];
  const form = '<section class="staff-card"><h2>Create appointment</h2><form id="booking-create">' +
    '<div class="staff-field"><label for="booking-donor">Donor</label><select id="booking-donor" name="donor" required><option value="">Choose donor</option>' +
    donors.map((donor) => '<option>' + htmlText(donor) + '</option>').join("") + '</select></div>' +
    '<div class="staff-field"><label for="booking-hospital">Hospital</label><select id="booking-hospital" name="hospital" required><option value="">Choose hospital</option>' +
    sampleHospitals.map((hospital) => '<option>' + htmlText(hospital) + '</option>').join("") + '</select></div>' +
    '<div class="staff-fields"><div class="staff-field"><label for="booking-date">Date</label><input id="booking-date" type="date" name="date" min="' + localToday() + '" required></div>' +
    '<div class="staff-field"><label for="booking-time">Time</label><input id="booking-time" type="time" name="time" required></div></div>' +
    '<button class="staff-button primary" type="submit">Create booking</button></form></section>';
  const cards = staffData.bookings.map((booking) => {
    const id = htmlText(booking.id);
    const actions = booking.status === "Scheduled"
      ? '<form data-booking="' + id + '"><div class="staff-field"><label for="status-' + id + '">Update status</label>' +
        '<select id="status-' + id + '" name="status" required><option value="">Choose action</option><option>Completed</option><option>Cancelled</option></select></div>' +
        '<label class="staff-check"><input type="checkbox" name="confirm" required> Confirm booking update</label><button class="staff-button" type="submit">Save status</button></form>'
      : "";
    return '<article class="staff-card"><div class="staff-row"><h2>' + id + ' · ' + htmlText(booking.donor) +
      '</h2><span class="staff-badge">' + htmlText(booking.status) + '</span></div>' + bookingDetails(booking) + actions + '</article>';
  }).join("");
  return staffHeading("Booking management", "Create appointments and update scheduled bookings.") + form +
    '<h2>Booking list</h2>' + (cards || '<section class="staff-card">No bookings yet.</section>');
});

registerStaffPanel("donations", "Medical staff workspace", () => {
  const cards = staffData.donations.map((donation) => {
    const booking = staffData.bookings.find((item) => item.id === donation.booking);
    if (!booking) return "";
    const actions = donation.status === "Pending" && booking.status !== "Cancelled"
      ? '<form data-donation="' + htmlText(donation.id) + '"><div class="staff-field"><label for="donation-' + htmlText(donation.id) + '">Donation outcome</label>' +
        '<select id="donation-' + htmlText(donation.id) + '" name="status" required><option value="">Choose outcome</option><option>Collected</option><option>Deferred</option></select></div>' +
        '<label class="staff-check"><input type="checkbox" name="confirm" required> Confirm donation outcome</label><button class="staff-button primary" type="submit">Save outcome</button></form>'
      : "";
    return '<article class="staff-card"><div class="staff-row"><h2>' + htmlText(donation.id) + ' · ' + htmlText(booking.donor) +
      '</h2><span class="staff-badge">' + htmlText(donation.status) + '</span></div><p>Booking ' + htmlText(booking.id) +
      ' · ' + htmlText(booking.status) + '</p>' + bookingDetails(booking) + actions + '</article>';
  }).join("");
  return staffHeading("Medical staff workspace", "View appointments and record donation outcomes.") +
    (cards || '<section class="staff-card">No donation records yet.</section>');
});

document.addEventListener("DOMContentLoaded", () => {
  staffContent.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("#booking-create, [data-booking], [data-donation]")) return;
    event.preventDefault();
    if (!form.reportValidity()) return;
    const values = new FormData(form);
    if (form.id === "booking-create") {
      const date = String(values.get("date"));
      const time = String(values.get("time"));
      const hospital = String(values.get("hospital"));
      const donor = String(values.get("donor"));
      if (date < localToday() || new Date(date + "T" + time) <= new Date()) {
        staffNotice("Choose a future appointment date and time.", true);
        form.elements.date.focus();
        return;
      }
      if (staffData.bookings.some((item) => item.status === "Scheduled" && item.date === date && item.time === time && item.hospital === hospital)) {
        staffNotice("This hospital already has a booking at that time. Choose another time.", true);
        form.elements.time.focus();
        return;
      }
      if (!staffSaveAvailable()) return;
      const id = "BK-" + (Math.max(100, ...staffData.bookings.map((item) => Number(item.id.split("-")[1]))) + 1);
      staffData.bookings.push({ id, donor, hospital, date, time, status: "Scheduled" });
      staffData.donations.push({ id: "DN-" + id.split("-")[1], booking: id, status: "Pending" });
      staffNotice("Booking created for this preview.");
    } else if (form.dataset.booking) {
      const booking = staffData.bookings.find((item) => item.id === form.dataset.booking);
      const status = values.get("status");
      if (!booking || booking.status !== "Scheduled" || !["Completed", "Cancelled"].includes(status)) return;
      if (!staffSaveAvailable()) return;
      booking.status = status;
      if (status === "Cancelled") {
        const donation = staffData.donations.find((item) => item.booking === booking.id && item.status === "Pending");
        if (donation) donation.status = "Cancelled";
      }
      staffNotice("Booking status updated for this preview.");
    } else {
      const donation = staffData.donations.find((item) => item.id === form.dataset.donation);
      const booking = staffData.bookings.find((item) => item.id === donation?.booking);
      const status = values.get("status");
      if (!donation || donation.status !== "Pending" || !booking || booking.status === "Cancelled" || !["Collected", "Deferred"].includes(status)) return;
      if (!staffSaveAvailable()) return;
      donation.status = status;
      if (status === "Collected") booking.status = "Completed";
      staffNotice("Donation outcome saved for this preview.");
    }
    renderStaffPanel();
    staffContent.querySelector("h1")?.focus();
  });
});
