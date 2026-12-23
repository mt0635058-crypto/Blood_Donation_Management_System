// Local demonstration data. Replace these collections with API responses during integration.
const staffData = {
  reviews: [
    { id: "REV-101", donor: "Alex Morgan", submitted: "2026-12-19", bloodType: "O+", status: "Pending", summary: "Screening form submitted for review." },
    { id: "REV-102", donor: "Sam Taylor", submitted: "2026-12-20", bloodType: "A+", status: "Pending", summary: "Screening form submitted for review." },
    { id: "REV-103", donor: "Jordan Lee", submitted: "2026-12-18", bloodType: "B+", status: "Approved", summary: "Review completed." }
  ],
  responses: [
    { id: "RESP-101", donor: "Alex Morgan", request: "Central Hospital", status: "Accepted" },
    { id: "RESP-102", donor: "Sam Taylor", request: "West Clinic", status: "Pending" }
  ],
  bookings: [
    { id: "BK-101", donor: "Alex Morgan", hospital: "Central Hospital", date: "2026-12-23", time: "10:30", status: "Scheduled" },
    { id: "BK-102", donor: "Jordan Lee", hospital: "West Clinic", date: "2026-12-22", time: "14:00", status: "Completed" }
  ]
};

const staffPanels = {};
let currentStaffPanel = "overview";
let sampleMode = "ready";
const staffContent = document.getElementById("staff-content");
const staffNav = document.getElementById("staff-nav");
const staffFeedback = document.getElementById("staff-feedback");

function htmlText(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function staffNotice(message, error = false) {
  staffFeedback.textContent = message;
  staffFeedback.classList.toggle("is-error", error);
}

function registerStaffPanel(key, label, render) {
  staffPanels[key] = { label, render };
}

function showStaffPanel(key, focus = true) {
  if (!staffPanels[key]) return;
  currentStaffPanel = key;
  staffNotice("");
  staffNav.querySelectorAll("button").forEach((button) => {
    if (button.dataset.panel === key) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  renderStaffPanel();
  if (focus) staffContent.querySelector("h1")?.focus();
}

function staffHeading(title, subtitle) {
  return '<h1 tabindex="-1">' + htmlText(title) + '</h1><p class="staff-muted">' + htmlText(subtitle) + '</p>';
}

function renderStaffPanel() {
  if (sampleMode !== "ready") {
    const states = {
      loading: ["Loading", "Loading sample records…"],
      empty: ["No records", "There are no records to display."],
      error: ["Unable to load records", "The sample request failed. Retry to return to ready state."]
    };
    const [title, message] = states[sampleMode];
    staffContent.innerHTML = staffHeading(staffPanels[currentStaffPanel].label, "") +
      '<section class="staff-card" role="' + (sampleMode === "error" ? "alert" : "status") + '"><h2>' + title + '</h2><p>' + message + '</p>' +
      (sampleMode === "error" ? '<button class="staff-button" data-retry>Retry</button>' : "") + "</section>";
    return;
  }
  staffContent.innerHTML = staffPanels[currentStaffPanel].render();
}

registerStaffPanel("overview", "Coordinator overview", () => {
  const pending = staffData.reviews.filter((review) => review.status === "Pending").length;
  const bookings = staffData.bookings.filter((booking) => booking.status === "Scheduled").length;
  const responses = staffData.responses.map((response) => '<li>' + htmlText(response.donor) + ' · ' + htmlText(response.status) + '</li>').join("");
  const scheduled = staffData.bookings.filter((booking) => booking.status === "Scheduled")
    .map((booking) => '<li>' + htmlText(booking.id) + ' · ' + htmlText(booking.date) + '</li>').join("");
  return staffHeading("Coordinator overview", "Monitor the items that need attention.") +
    '<div class="staff-grid">' +
    '<section class="staff-card"><h2>Pending reviews</h2><span class="staff-count">' + pending + '</span><button class="staff-button" data-go="reviews">View reviews</button></section>' +
    '<section class="staff-card"><h2>Donor responses</h2><span class="staff-count">' + staffData.responses.length + '</span><ul>' + (responses || "<li>No responses</li>") + '</ul></section>' +
    '<section class="staff-card"><h2>Scheduled bookings</h2><span class="staff-count">' + bookings + '</span><ul>' + (scheduled || "<li>No scheduled bookings</li>") + '</ul></section></div>';
});

registerStaffPanel("reviews", "Medical form review", () => {
  const cards = staffData.reviews.map((review) => {
    const id = htmlText(review.id);
    const controls = review.status === "Pending"
      ? '<form data-review="' + id + '"><div class="staff-field"><label for="decision-' + id + '">Decision</label>' +
        '<select id="decision-' + id + '" name="decision" required><option value="">Choose a decision</option><option value="Approved">Approve</option><option value="Follow-up requested">Request follow-up</option></select></div>' +
        '<div class="staff-field"><label for="note-' + id + '">Review note</label><textarea id="note-' + id + '" name="note" rows="2" placeholder="Required for follow-up"></textarea></div>' +
        '<label class="staff-check"><input type="checkbox" name="confirm" required> I confirm this review decision.</label><button class="staff-button primary" type="submit">Save decision</button></form>'
      : '<p class="staff-muted">Reviewed' + (review.note ? " · " + htmlText(review.note) : "") + '</p>';
    return '<article class="staff-card"><div class="staff-row"><h2>' + id + ' · ' + htmlText(review.donor) + '</h2><span class="staff-badge">' + htmlText(review.status) + '</span></div>' +
      '<dl class="staff-details"><dt>Submitted</dt><dd>' + htmlText(review.submitted) + '</dd><dt>Blood type</dt><dd>' + htmlText(review.bloodType) +
      '</dd><dt>Summary</dt><dd>' + htmlText(review.summary) + '</dd></dl>' + controls + '</article>';
  }).join("");
  return staffHeading("Medical form review", "Review the available screening summaries and record an explicit decision.") +
    (cards || '<section class="staff-card">No screening forms to review.</section>');
});

document.addEventListener("DOMContentLoaded", () => {
  Object.entries(staffPanels).forEach(([key, panel]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.panel = key;
    button.textContent = panel.label;
    staffNav.append(button);
  });
  staffNav.addEventListener("click", (event) => {
    const button = event.target.closest("[data-panel]");
    if (button) showStaffPanel(button.dataset.panel);
  });
  document.getElementById("sample-mode").addEventListener("change", (event) => {
    sampleMode = event.target.value;
    staffNotice("");
    renderStaffPanel();
  });
  staffContent.addEventListener("click", (event) => {
    const go = event.target.closest("[data-go]");
    if (go) showStaffPanel(go.dataset.go);
    if (event.target.closest("[data-retry]")) {
      sampleMode = "ready";
      document.getElementById("sample-mode").value = "ready";
      renderStaffPanel();
    }
  });
  staffContent.addEventListener("submit", (event) => {
    const form = event.target.closest("[data-review]");
    if (!form) return;
    event.preventDefault();
    const values = new FormData(form);
    const review = staffData.reviews.find((item) => item.id === form.dataset.review);
    if (!review || review.status !== "Pending" || !form.reportValidity()) return;
    const note = String(values.get("note") || "").trim();
    if (values.get("decision") === "Follow-up requested" && !note) {
      staffNotice("Enter a review note for follow-up.", true);
      form.elements.note.focus();
      return;
    }
    if (typeof staffSaveAvailable === "function" && !staffSaveAvailable()) return;
    review.status = values.get("decision");
    review.note = note;
    renderStaffPanel();
    staffNotice("Review decision saved for this preview.");
    staffContent.querySelector("h1")?.focus();
  });
  showStaffPanel("overview", false);
});
