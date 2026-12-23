const views = {
  home: document.getElementById("home-view"),
  signin: document.getElementById("signin-view"),
  signup: document.getElementById("signup-view"),
  choose: document.getElementById("choose-view"),
  requester: document.getElementById("requester-view"),
  profile: document.getElementById("profile-view"),
  dashboard: document.getElementById("dashboard-view")
};

/* ---------- App state ---------- */
const session = { name: "", email: "", role: "", intent: null, loggedIn: false };
const API_BASE = location.port === "5000" ? "/api" : "http://127.0.0.1:5000/api";
async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      credentials: "include",
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) }
    });
  } catch (_) {
    throw new Error("Cannot reach the server. Start the Flask app and try again.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "The request could not be completed.");
  return body;
}
function newDonor() {
  return {
    city: "",
    availability: "available",          // "available" | "unavailable" (only editable once approved)
    bloodType: "",
    formSubmitted: false,
    answers: {},
    // ---- These come from the database ----
    totalDonations: 0,                  // 0 when the donor never donated
    lastDonation: null,                 // e.g. { date: "2025-03-14", place: "St. Mary's Hospital" } or null
    screeningStatus: "pending",         // "pending" | "approved" | "rejected"
    screeningReviewedAt: null,
    requests: []                        // nearby requests: { bloodType, units, urgent, name, place, needed }
  };
}
const donor = newDonor();

const CITIES = [
  "Cairo", "Giza", "Alexandria", "Dakahlia", "Red Sea", "Beheira", "Fayoum", "Gharbia", "Ismailia",
  "Menoufia", "Minya", "Qalyubia", "New Valley", "Suez", "Aswan", "Assiut", "Beni Suef", "Port Said",
  "Damietta", "Sharqia", "South Sinai", "Kafr El Sheikh", "Matrouh", "Luxor", "Qena", "North Sinai", "Sohag"
];
document.getElementById("city-list").innerHTML = CITIES.map((c) => `<option value="${c}">`).join("");

function loadDonorData() {
  api("/donor/overview").then(({ donor: data }) => {
    Object.assign(donor, newDonor(), data);
    renderOverview();
  }).catch((error) => showToast(error.message));
}

/* ---------- Navigation ---------- */
function showView(name) {
  Object.entries(views).forEach(([key, element]) => { element.hidden = key !== name; });
  document.querySelector(".site-header").hidden = name === "dashboard";
  if (name === "choose") document.getElementById("choose-eyebrow").textContent = "WELCOME, " + (session.name || "FRIEND").toUpperCase();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

document.querySelectorAll("[data-view]").forEach((control) => {
  control.addEventListener("click", (event) => {
    const target = control.dataset.view;
    if (control.tagName === "A" && control.getAttribute("href")?.startsWith("#") && target === "home") {
      // Keep normal home-page section navigation working.
      if (control.getAttribute("href") !== "#") return;
    }
    event.preventDefault();
    if ("intent" in control.dataset) session.intent = control.dataset.intent || null;
    if (target === "home") session.intent = null;
    if (target === "signup") applySignupIntent();
    clearAuthErrors();
    showView(target);
  });
});

function selectRole(role) {
  document.querySelectorAll(".role-tab").forEach((item) => item.classList.toggle("selected", item.dataset.role === role));
  document.getElementById("signup-role").value = role;
}
document.querySelectorAll(".role-tab").forEach((tab) => tab.addEventListener("click", () => selectRole(tab.dataset.role)));

/* If the person already chose "Become a donor" / "Find a donor" on the home page,
   we don't ask "I'm joining as a" again. */
function applySignupIntent() {
  const picker = document.getElementById("role-picker");
  const subtitle = document.getElementById("signup-subtitle");
  if (session.intent === "donor") {
    selectRole("Blood donor");
    picker.hidden = true;
    subtitle.textContent = "Create your account to become a donor.";
  } else if (session.intent === "requester") {
    selectRole("Blood requester");
    picker.hidden = true;
    subtitle.textContent = "Create your account to find a donor.";
  } else {
    picker.hidden = false;
    subtitle.textContent = "Choose how you’d like to make a difference.";
  }
}

function showAuthError(id, message) { const el = document.getElementById(id); el.textContent = message; el.hidden = false; }
function clearAuthErrors() { document.querySelectorAll(".form-error").forEach((el) => { el.hidden = true; }); }
function setSubmitLoading(form, label) {
  const button = form.querySelector("button[type='submit']");
  if (!button) return () => {};
  const original = button.textContent;
  button.disabled = true; button.textContent = label;
  return () => { button.disabled = false; button.textContent = original; };
}
document.querySelectorAll("#signin-form input, #signup-form input").forEach((i) => i.addEventListener("input", clearAuthErrors));

const toast = document.getElementById("toast");
let toastTimer;
function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 3200);
}

/* ---------- Auth ---------- */
function titleCase(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }

function updateNav() {
  document.querySelector(".nav-guest").hidden = session.loggedIn;
  document.getElementById("nav-user").hidden = !session.loggedIn;
  document.getElementById("nav-name").textContent = session.name;
}

function afterAuth(isSignup) {
  session.loggedIn = true;
  updateNav();
  const wantsDonor = session.role === "Donor" && (session.intent === "donor" || isSignup);
  session.intent = null;
  if (wantsDonor) startDonorFlow();
  else if (session.role === "Requester") openRequesterDashboard();
  else showView("choose");
}

function openRequesterDashboard() {
  showView("requester");
  loadRequesterDashboard();
}

/* Become a donor: profile (city) -> medical form -> overview. Returning donors skip finished steps. */
function startDonorFlow() {
  if (donor.formSubmitted) openDashboard("overview");
  else if (!donor.city) showView("profile");
  else openDashboard("medical");
}

async function signOut() {
  try { await api("/auth/logout", { method: "POST", body: "{}" }); } catch (error) { showToast(error.message); }
  Object.assign(session, { name: "", email: "", role: "", intent: null, loggedIn: false });
  Object.assign(donor, newDonor());
  updateNav();
  showView("home");
}

document.getElementById("signin-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const restoreButton = setSubmitLoading(event.currentTarget, "Signing in…");
  const email = document.getElementById("signin-email").value.trim();
  const password = document.getElementById("signin-password").value;
  try {
    const { user } = await api("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
    session.email = user.email; session.name = user.firstName; session.role = user.role;
    document.getElementById("signin-form").reset();
    if (session.role === "Donor") {
      const result = await api("/donor/profile");
      Object.assign(donor, newDonor(), result.profile || {});
    }
    afterAuth(false);
  } catch (error) { showAuthError("signin-error", error.message); }
  finally { restoreButton(); }
});

document.getElementById("signup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const restoreButton = setSubmitLoading(event.currentTarget, "Creating account…");
  const email = document.getElementById("signup-email").value.trim();
  const firstName = titleCase(document.getElementById("signup-first-name").value.trim());
  const lastName = titleCase(document.getElementById("signup-last-name").value.trim());
  const role = document.getElementById("signup-role").value;
  try {
    const { user } = await api("/auth/register", { method: "POST", body: JSON.stringify({
      firstName, lastName, email, password: document.getElementById("signup-password").value,
      phone: document.getElementById("signup-phone").value.trim(), dateOfBirth: document.getElementById("signup-dob").value, role
    }) });
    session.name = user.firstName; session.email = user.email; session.role = user.role;
    Object.assign(donor, newDonor()); document.getElementById("med-confirm").checked = false;
    document.getElementById("signup-form").reset(); selectRole(role); afterAuth(true);
  } catch (error) { showAuthError("signup-error", error.message); }
  finally { restoreButton(); }
});

document.getElementById("forgot-link").addEventListener("click", (event) => {
  event.preventDefault();
  showToast("Password reset is not available yet. Please contact support.");
});
document.getElementById("nav-signout").addEventListener("click", signOut);
document.getElementById("dash-signout").addEventListener("click", signOut);

/* ---------- After sign in: find a donor / become a donor ---------- */
document.querySelectorAll("[data-choice]").forEach((btn) => btn.addEventListener("click", () => {
  if (btn.dataset.choice === "donor") startDonorFlow();
  else if (session.role === "Requester") openRequesterDashboard();
  else showToast("Sign in or create a requester account to continue.");
}));

/* ---------- Requester profile, requests, and donor search ---------- */
const searchCity = document.getElementById("donor-search-city");
searchCity.innerHTML += CITIES.map((city) => `<option value="${city}">${city}</option>`).join("");


/* =========================================
   FEATURE 1: ADVANCED REQUEST TRACKING
   Local sample data for frontend handoff
========================================= */

const sampleRequesterProfile = {
    firstName: "Alex",
    lastName: "Morgan",
    email: "alex.morgan@example.test",
    phone: "+20 100 000 0000"
};

let sampleRequesterRequests = [
    {
        id: 101,
        bloodType: "O+",
        quantity: 2,
        hospitalName: "Al Salam International Hospital",
        location: "Maadi",
        requiredDate: "2026-12-25",
        status: "Pending"
    },
    {
        id: 102,
        bloodType: "A+",
        quantity: 3,
        hospitalName: "Dar Al Fouad Hospital",
        location: "6th of October",
        requiredDate: "2026-12-27",
        status: "Cancelled"
    },
    {
        id: 103,
        bloodType: "B+",
        quantity: 1,
        hospitalName: "Cairo University Hospital",
        location: "Giza",
        requiredDate: "2026-12-28",
        status: "Pending"
    },
    {
        id: 104,
        bloodType: "AB+",
        quantity: 2,
        hospitalName: "Ain Shams University Hospital",
        location: "Abbassia",
        requiredDate: "2026-12-29",
        status: "Pending"
    }
];

let allRequesterRequests = [];
let selectedRequestStatus = "All";

/* Load requester dashboard using fictional local data */

function loadRequesterDashboard() {

    const profile = sampleRequesterProfile;

    document.getElementById("requester-name").textContent =
        `${profile.firstName} ${profile.lastName}`;

    document.getElementById("requester-contact").textContent =
        `${profile.email} · ${profile.phone}`;

    renderRequesterRequests(sampleRequesterRequests);

    document.getElementById("requester-requests-message").textContent =
        "Your requests are shown below.";

}

/* Update request statistics and display requests */

function renderRequesterRequests(requests) {

    allRequesterRequests = requests;

    document.getElementById("total-requests").textContent =
        requests.length;

    document.getElementById("pending-requests").textContent =
        requests.filter(request => request.status === "Pending").length;

    document.getElementById("cancelled-requests").textContent =
        requests.filter(request => request.status === "Cancelled").length;

    displayFilteredRequests();

}

/* Search and filter requests */

function displayFilteredRequests() {

    const list = document.getElementById("requester-request-list");

    const searchValue = document.getElementById("request-search")
        .value.trim().toLowerCase();

    const filteredRequests = allRequesterRequests.filter(request => {

        const matchesStatus =
            selectedRequestStatus === "All" ||
            request.status === selectedRequestStatus;

        const matchesHospital =
            request.hospitalName.toLowerCase().includes(searchValue);

        return matchesStatus && matchesHospital;

    });

    list.replaceChildren();

    if (filteredRequests.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.className = "dash-muted";

        emptyMessage.textContent =
            "No matching blood requests found. Try changing your search or filter.";

        list.append(emptyMessage);

        return;

    }

    filteredRequests.forEach(item => {

        const card = document.createElement("article");

        card.className = "requester-request";

        const details = document.createElement("div");

        const title = document.createElement("strong");

        title.textContent =
            `${item.bloodType} · ${item.quantity} units needed`;

        const hospital = document.createElement("p");

        hospital.textContent =
            `Hospital: ${item.hospitalName}`;

        const location = document.createElement("p");

        location.textContent =
            `Location: ${item.location}`;

        const date = document.createElement("p");

        date.textContent =
            `Required Date: ${item.requiredDate}`;

        const status = document.createElement("span");

        status.className =
            "request-status status-" + item.status.toLowerCase();

        status.textContent = item.status;

        details.append(title, hospital, location, date, status);

        card.append(details);

        /* Cancel pending requests */

        if (item.status === "Pending") {

            const cancelButton = document.createElement("button");

            cancelButton.type = "button";

            cancelButton.className =
                "button button-outline button-small";

            cancelButton.textContent = "Cancel Request";

            cancelButton.addEventListener("click", () => {

                cancelButton.disabled = true;

                const requestIndex = sampleRequesterRequests.findIndex(
                    request => request.id === item.id
                );

                if (requestIndex !== -1) {

                    sampleRequesterRequests[requestIndex].status =
                        "Cancelled";

                    renderRequesterRequests(sampleRequesterRequests);

                    document.getElementById(
                        "requester-requests-message"
                    ).textContent = "Request cancelled successfully.";

                }

            });

            card.append(cancelButton);

        }

        list.append(card);

    });

}

/* Hospital search */

document.getElementById("request-search")
    .addEventListener("input", displayFilteredRequests);

/* Status filters */

document.querySelectorAll(".request-filter")
    .forEach(button => {

        button.addEventListener("click", () => {

            selectedRequestStatus = button.dataset.status;

            document.querySelectorAll(".request-filter")
                .forEach(filter => {
                    filter.classList.remove("active");
                });

            button.classList.add("active");

            displayFilteredRequests();

        });

    });


document.getElementById("donor-search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("donor-search-message");
  const results = document.getElementById("donor-results");
  message.textContent = "Searching approved, available donors…"; results.replaceChildren();
  const params = new URLSearchParams();
  const bloodType = document.getElementById("donor-search-type").value;
  const location = searchCity.value;
  if (bloodType) params.set("bloodType", bloodType);
  if (location) params.set("location", location);
  try {
    const { donors } = await api(`/donors/search?${params.toString()}`);
    message.textContent = donors.length ? `${donors.length} matching donor${donors.length === 1 ? "" : "s"} found.` : "No approved, available donors match those filters.";
    for (const donor of donors) {
      const card = document.createElement("article"); card.className = "donor-result";
      const name = document.createElement("strong"); name.textContent = donor.name;
      const info = document.createElement("span"); info.textContent = `${donor.bloodType} · ${donor.city}`;
      card.append(name, info); results.append(card);
    }
  } catch (error) { message.textContent = error.message; }
});

/* ---------- Donor profile ---------- */
document.querySelectorAll(".choice-tab").forEach((tab) => tab.addEventListener("click", () => {
  document.querySelectorAll(".choice-tab").forEach((t) => t.classList.remove("selected"));
  tab.classList.add("selected");
}));

document.getElementById("profile-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const selected = document.querySelector(".choice-tab.selected");
  if (!selected) { showToast("Please choose your availability status."); return; }
  const typed = document.getElementById("profile-city").value.trim().toLowerCase();
  const city = CITIES.find((c) => c.toLowerCase() === typed);
  if (!city) { showToast("Please choose your city from the list."); return; }
  const restoreButton = setSubmitLoading(event.currentTarget, "Saving profile…");
  try {
    const { profile } = await api("/donor/profile", { method: "PUT", body: JSON.stringify({ city, availability: selected.dataset.availability }) });
    Object.assign(donor, profile); openDashboard("medical");
  } catch (error) { showToast(error.message); }
  finally { restoreButton(); }
});

/* ---------- Dashboard ---------- */

/* =========================================
   FEATURE 2: DONOR RESPONSE AND BOOKING HISTORY
   Fictional local sample data
========================================= */

/* Sample donor responses */

const sampleDonorResponses = [

    {
        id: 201,
        bloodType: "O+",
        units: 2,
        hospital: "Al Salam International Hospital",
        location: "Maadi, Cairo",
        requestDate: "2026-12-15",
        responseDate: "2026-12-16",
        status: "Accepted"
    },

    {
        id: 202,
        bloodType: "A+",
        units: 1,
        hospital: "Dar Al Fouad Hospital",
        location: "6th of October, Giza",
        requestDate: "2026-12-17",
        responseDate: "2026-12-18",
        status: "Declined"
    },

    {
        id: 203,
        bloodType: "B+",
        units: 3,
        hospital: "Cairo University Hospital",
        location: "Giza",
        requestDate: "2026-12-19",
        responseDate: "2026-12-20",
        status: "Pending"
    },

    {
        id: 204,
        bloodType: "AB+",
        units: 1,
        hospital: "Ain Shams University Hospital",
        location: "Abbassia, Cairo",
        requestDate: "2026-12-20",
        responseDate: "2026-12-21",
        status: "Accepted"
    }

];


/* Sample booking history */

const sampleDonorBookings = [

    {
        id: 301,
        bloodType: "O+",
        hospital: "Al Salam International Hospital",
        appointmentDate: "2026-12-25",
        appointmentTime: "10:00 AM",
        status: "Confirmed"
    },

    {
        id: 302,
        bloodType: "AB+",
        hospital: "Ain Shams University Hospital",
        appointmentDate: "2026-12-27",
        appointmentTime: "12:30 PM",
        status: "Pending"
    },

    {
        id: 303,
        bloodType: "A+",
        hospital: "Dar Al Fouad Hospital",
        appointmentDate: "2026-12-10",
        appointmentTime: "09:00 AM",
        status: "Completed"
    }

];


/* Dashboard panels */

const panels = {

    overview: document.getElementById("overview-panel"),

    medical: document.getElementById("medical-panel"),

    donations: document.getElementById("donations-panel")

};


/* Display a status badge safely */

function createActivityStatus(status) {

    const badge = document.createElement("span");

    badge.className =
        "activity-status status-" + status.toLowerCase();

    badge.textContent = status;

    return badge;

}


/* Create a detail line */

function createActivityDetail(label, value) {

    const paragraph = document.createElement("p");

    paragraph.className = "activity-detail";

    paragraph.textContent = label + ": " + value;

    return paragraph;

}


/* Display response history */

function renderResponseHistory() {

    const container = document.getElementById(
        "donor-response-history"
    );

    container.replaceChildren();

    if (sampleDonorResponses.length === 0) {

        const empty = document.createElement("div");

        empty.className = "empty-state";

        const title = document.createElement("strong");

        title.textContent = "No response history yet";

        const message = document.createElement("p");

        message.textContent =
            "Your responses to blood donation requests will appear here.";

        empty.append(title, message);

        container.append(empty);

        return;

    }

    sampleDonorResponses.forEach(response => {

        const card = document.createElement("article");

        card.className = "activity-card";

        const header = document.createElement("div");

        header.className = "activity-card-header";

        const title = document.createElement("h3");

        title.textContent =
            `${response.bloodType} · ${response.units} unit(s)`;

        header.append(
            title,
            createActivityStatus(response.status)
        );

        const details = document.createElement("div");

        details.className = "activity-details";

        details.append(
            createActivityDetail("Hospital", response.hospital),
            createActivityDetail("Location", response.location),
            createActivityDetail("Request date", response.requestDate),
            createActivityDetail("Response date", response.responseDate)
        );

        card.append(header, details);

        container.append(card);

    });

}


/* Display booking history */

function renderBookingHistory() {

    const container = document.getElementById(
        "donor-booking-history"
    );

    container.replaceChildren();

    if (sampleDonorBookings.length === 0) {

        const empty = document.createElement("div");

        empty.className = "empty-state";

        const title = document.createElement("strong");

        title.textContent = "No booking history yet";

        const message = document.createElement("p");

        message.textContent =
            "Your donation appointments will appear here when booked.";

        empty.append(title, message);

        container.append(empty);

        return;

    }

    sampleDonorBookings.forEach(booking => {

        const card = document.createElement("article");

        card.className = "activity-card";

        const header = document.createElement("div");

        header.className = "activity-card-header";

        const title = document.createElement("h3");

        title.textContent =
            `${booking.bloodType} Donation Appointment`;

        header.append(
            title,
            createActivityStatus(booking.status)
        );

        const details = document.createElement("div");

        details.className = "activity-details";

        details.append(
            createActivityDetail("Hospital", booking.hospital),
            createActivityDetail(
                "Appointment date",
                booking.appointmentDate
            ),
            createActivityDetail(
                "Appointment time",
                booking.appointmentTime
            )
        );

        card.append(header, details);

        container.append(card);

    });

}


/* Main donor activity renderer */

function renderDonorActivity() {

    try {

        document.getElementById(
            "donor-response-count"
        ).textContent = sampleDonorResponses.length;

        document.getElementById(
            "donor-accepted-count"
        ).textContent = sampleDonorResponses.filter(
            response => response.status === "Accepted"
        ).length;

        document.getElementById(
            "donor-booking-count"
        ).textContent = sampleDonorBookings.length;

        renderResponseHistory();

        renderBookingHistory();

    } catch (error) {

        const responseContainer = document.getElementById(
            "donor-response-history"
        );

        const bookingContainer = document.getElementById(
            "donor-booking-history"
        );

        [responseContainer, bookingContainer].forEach(container => {

            container.replaceChildren();

            const errorMessage = document.createElement("p");

            errorMessage.className = "activity-error";

            errorMessage.setAttribute("role", "alert");

            errorMessage.textContent =
                "Unable to load your activity. Please try again later.";

            container.append(errorMessage);

        });

        console.error("Donor activity error:", error);

    }

}


function openDashboard(panel) {
  document.getElementById("dash-name").textContent = session.name;
  document.getElementById("dash-avatar").textContent = (session.name || "?").charAt(0).toUpperCase();
  showView("dashboard");
  showPanel(panel);
}


function showPanel(name) {

    Object.entries(panels).forEach(([key, el]) => {

        el.hidden = key !== name;

    });

    document.querySelectorAll(".side-link").forEach(link => {

        link.classList.toggle(
            "active",
            link.dataset.panel === name
        );

    });

    if (name === "overview") {

        loadDonorData();

    }

    if (name === "medical") {

        renderMedicalPanel();

    }

    if (name === "donations") {

        renderDonorActivity();

    }

    window.scrollTo({ top: 0 });

}



document.querySelectorAll(".side-link").forEach(link => {

    link.addEventListener("click", () => {

        const panelName = link.dataset.panel;

        if (panels[panelName]) {

            showPanel(panelName);

        } else {

            showToast(
                "This section will be available soon."
            );

        }

    });

});


/* Availability dropdown */
const availBtn = document.getElementById("avail-btn");
const availMenu = document.getElementById("avail-menu");
availBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  availMenu.hidden = !availMenu.hidden;
  availBtn.setAttribute("aria-expanded", String(!availMenu.hidden));
});
availMenu.querySelectorAll("li").forEach((li) => li.addEventListener("click", async () => {
  try {
    const { availability } = await api("/donor/availability", { method: "PUT", body: JSON.stringify({ availability: li.dataset.availability }) });
    donor.availability = availability;
    availMenu.hidden = true; renderOverview();
  } catch (error) { showToast(error.message); }
}));
document.addEventListener("click", () => { availMenu.hidden = true; });

function formatDate(iso) {
  const d = new Date(iso);
  return { short: d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }), year: d.getFullYear() };
}

function renderOverview() {
  document.getElementById("greeting").textContent = "Hello, " + (session.name || "there");

  // Availability: only approved donors can switch it. Until then the banner shows the review status.
  const approved = donor.screeningStatus === "approved";
  const on = donor.availability === "available";
  const banner = document.getElementById("avail-banner");
  const picker = document.getElementById("avail-picker");
  const pill = document.getElementById("avail-pill");
  picker.hidden = !approved;
  pill.hidden = approved;
  if (approved) {
    banner.classList.toggle("off", !on);
    document.getElementById("avail-title").textContent = on ? "You’re available to help" : "You’re currently unavailable";
    document.getElementById("avail-text").textContent = on
      ? "Your profile is visible to matching requesters" + (donor.city ? " in " + donor.city : "") + "."
      : "Your profile is hidden from requesters. Switch back whenever you’re ready.";
    document.getElementById("avail-btn-label").textContent = on ? "Available" : "Unavailable";
    availMenu.querySelectorAll("li").forEach((li) => li.classList.toggle("selected", li.dataset.availability === donor.availability));
  } else if (donor.screeningStatus === "rejected") {
    banner.classList.add("off");
    document.getElementById("avail-title").textContent = "We couldn’t approve your application";
    document.getElementById("avail-text").textContent = "Please contact our care team to learn more.";
    pill.textContent = "Not approved";
  } else {
    banner.classList.remove("off");
    document.getElementById("avail-title").textContent = "Your application is under review";
    document.getElementById("avail-text").textContent = "Our care team is reviewing your medical form. You’ll be able to set your availability once you’re approved.";
    pill.textContent = "Under review";
  }

  // Stats (driven by database values)
  const total = donor.totalDonations || 0;
  document.getElementById("stat-total").textContent = String(total).padStart(2, "0");
  document.getElementById("stat-total-note").textContent = total ? "Thank you for showing up" : "No donations yet";

  const last = donor.lastDonation;
  if (last) {
    const f = formatDate(last.date);
    document.getElementById("stat-last").textContent = f.short;
    document.getElementById("stat-last-note").textContent = f.year + (last.place ? " · " + last.place : "");
  } else {
    document.getElementById("stat-last").textContent = "No donation yet";
    document.getElementById("stat-last-note").textContent = "Your first donation will appear here";
  }

  const status = donor.screeningStatus;
  const labels = { pending: "Pending", approved: "Approved", rejected: "Not approved" };
  document.getElementById("stat-screening").textContent = labels[status] || "Pending";
  document.getElementById("stat-screening-note").textContent =
    status === "pending" ? "Awaiting review by our care team"
    : donor.screeningReviewedAt ? "Reviewed " + formatDate(donor.screeningReviewedAt).short + " " + formatDate(donor.screeningReviewedAt).year
    : "Reviewed by our care team";

  // Requests
  document.getElementById("requests-sub").textContent =
    "Compatible with " + (donor.bloodType || "your blood type") +
    (donor.city ? " · " + donor.city : "");
  const list = document.getElementById("request-list");
  if (!donor.requests.length) {
    list.innerHTML = '<div class="empty-state"><strong>No requests near you yet</strong>When someone nearby needs your blood type, it will appear here.</div>';
  } else {
    list.innerHTML = donor.requests.map((r) => `
      <article class="req-card">
        <div class="req-top"><h3>${escapeHtml(r.bloodType)} · ${r.units} unit${r.units > 1 ? "s" : ""} needed</h3><span class="tag">Standard</span></div>
        <strong>${escapeHtml(r.name)}</strong><p>${escapeHtml(r.place)}</p><p>${escapeHtml(r.needed)}</p>
        <div class="req-actions"><button class="button button-primary" data-request-id="${Number(r.id)}" data-response="accept" type="button">Accept request</button><button class="button button-outline" data-request-id="${Number(r.id)}" data-response="decline" type="button">Decline</button></div>
      </article>`).join("");
    list.querySelectorAll("[data-response]").forEach((button) => button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await api("/donor/responses", { method: "POST", body: JSON.stringify({ requestId: Number(button.dataset.requestId), response: button.dataset.response }) });
        loadDonorData();
      } catch (error) { button.disabled = false; showToast(error.message); }
    }));
  }
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
}

/* ---------- Medical form ---------- */
const questionGroups = [
  { title: "01&nbsp; Eligibility and health", items: [
    "Are you between 18 and 65 years old?",
    "Do you weigh at least 50 kg (110 lbs)?",
    "Have you donated blood in the last 3 months?",
    "Do you have any chronic medical conditions, such as heart disease, hypertension, or diabetes?",
    "Have you ever suffered from anemia or any blood disorders?",
    "Are you currently taking any medications, such as antibiotics, blood thinners, or acne treatments?" ] },
  { title: "02&nbsp; Recent procedures and exposure", items: [
    "Have you had any recent dental procedures or extractions?" ] },
  { title: "03&nbsp; Medical history", items: [
    "Have you had any previous illnesses?",
    "Have you had any previous surgeries?" ] }
];

function buildQuestions() {
  let n = 0;
  document.getElementById("med-questions").innerHTML = questionGroups.map((g) =>
    `<h3 class="med-section">${g.title}</h3>` + g.items.map((q) => {
      n += 1;
      return `<div class="med-q" data-q="${n}"><span>${n}. ${q}</span><div class="yn"><button type="button" data-a="yes">Yes</button><button type="button" data-a="no">No</button></div></div>`;
    }).join("")).join("");
  document.querySelectorAll(".med-q .yn button").forEach((b) => b.addEventListener("click", () => {
    const row = b.closest(".med-q");
    row.querySelectorAll("button").forEach((x) => x.classList.remove("selected"));
    b.classList.add("selected");
    row.classList.remove("missing");
    donor.answers[row.dataset.q] = b.dataset.a;
  }));
}
buildQuestions();

document.querySelectorAll("#blood-chips button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#blood-chips button").forEach((x) => x.classList.remove("selected"));
  b.classList.add("selected");
  donor.bloodType = b.dataset.bt;
}));

function renderMedicalPanel() {
  const wrap = document.getElementById("med-form-wrap");
  const success = document.getElementById("med-success");
  wrap.hidden = donor.formSubmitted;
  success.hidden = !donor.formSubmitted;
  if (donor.formSubmitted) {
    success.querySelector("h2").textContent = "Your form has been submitted";
    return;
  }
  // keep what is selected while switching between pages (not saved anywhere)
  document.querySelectorAll(".med-q").forEach((row) => {
    const a = donor.answers[row.dataset.q];
    row.querySelectorAll("button").forEach((b) => b.classList.toggle("selected", b.dataset.a === a));
  });
  document.querySelectorAll("#blood-chips button").forEach((b) => b.classList.toggle("selected", b.dataset.bt === donor.bloodType));
}

let redirectTimer;
document.getElementById("medical-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const total = document.querySelectorAll(".med-q").length;
  let missing = false;
  document.querySelectorAll(".med-q").forEach((row) => {
    const bad = !donor.answers[row.dataset.q];
    row.classList.toggle("missing", bad);
    if (bad) missing = true;
  });
  if (missing || Object.keys(donor.answers).length < total) { showToast("Please answer all the questions."); return; }
  if (!donor.bloodType) { showToast("Please select your blood type."); return; }
  if (!document.getElementById("med-confirm").checked) { showToast("Please confirm your answers to continue."); return; }

  const restoreButton = setSubmitLoading(event.currentTarget, "Submitting for review…");
  try {
    await api("/donor/medical-form", { method: "POST", body: JSON.stringify({ answers: donor.answers, bloodType: donor.bloodType, consent: true }) });
    donor.formSubmitted = true; donor.screeningStatus = "pending"; renderMedicalPanel();
  } catch (error) { showToast(error.message); }
  finally { restoreButton(); }
});

document.getElementById("go-overview").addEventListener("click", () => {
  clearTimeout(redirectTimer);
  showPanel("overview");
});

async function restoreSession() {
  try {
    const { user } = await api("/auth/me");
    session.name = user.firstName; session.email = user.email; session.role = user.role; session.loggedIn = true;
    updateNav();
    if (user.role === "Donor") {
      const result = await api("/donor/profile");
      Object.assign(donor, newDonor(), result.profile || result.draft || {});
      startDonorFlow();
    } else if (user.role === "Requester") {
      openRequesterDashboard();
    } else { updateNav(); showView("home"); }
  } catch (_) { updateNav(); }
}
if (new URLSearchParams(window.location.search).get("requesterAuth") === "1") {
  session.intent = "requester";
  showView("signin");
}
api("/stats").then(({ communityDonors, activeDonors, completedDonations }) => {
  document.getElementById("stat-community-donors").textContent = communityDonors.toLocaleString();
  document.getElementById("stat-active-donors").textContent = activeDonors.toLocaleString();
  document.getElementById("stat-completed-donations").textContent = completedDonations.toLocaleString();
}).catch(() => {
  document.querySelector(".stats-status").textContent = "Statistics are unavailable until the database is connected.";
});
restoreSession();
