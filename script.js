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
let authGeneration = 0;
const API_BASE = location.protocol !== "file:" && location.port !== "5500" && location.port !== "5501" ? "/api" : "http://127.0.0.1:5000/api";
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
  const generation = authGeneration;
  api("/donor/overview").then(({ donor: data }) => {
    if (generation !== authGeneration) return;
    Object.assign(donor, newDonor(), data);
    renderOverview();
  }).catch((error) => { if (generation === authGeneration) showToast(error.message); });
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
      const section = control.getAttribute("href").slice(1);
      if (section) {
        if (views.home.hidden) {
          event.preventDefault();
          showView("home");
          document.getElementById(section)?.scrollIntoView({ behavior: "smooth" });
        }
        return;
      }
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
  document.getElementById("nav-workspace").hidden = !session.loggedIn || !["Donor","Requester"].includes(session.role);
  document.getElementById("staff-link").hidden = !["Coordinator", "Medical Staff"].includes(session.role);
}

function afterAuth(isSignup) {
  authGeneration++;
  session.loggedIn = true;
  updateNav();
  if (["Coordinator", "Medical Staff"].includes(session.role)) { window.location.href = "staff.html"; return; }
  session.intent = null;
  if (session.role === "Donor") startDonorFlow();
  else if (session.role === "Requester") openRequesterDashboard();
  else showView("choose");
}

document.getElementById("nav-workspace").addEventListener("click", () => {
  if (session.role === "Donor") startDonorFlow();
  else if (session.role === "Requester") openRequesterDashboard();
});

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
  try { await api("/auth/logout", { method: "POST", body: "{}" }); }
  catch (error) { showToast(error.message); return; }
  authGeneration++;
  Object.assign(session, { name: "", email: "", role: "", intent: null, loggedIn: false });
  Object.assign(donor, newDonor());
  trackedRequests = [];
  requestStatus = "All";
  for (const id of ["requester-name", "requester-contact", "requester-request-list", "donor-results",
      "donor-search-message", "request-list", "blood-request-list", "donor-response-history",
      "donor-booking-history", "donor-profile-account", "donor-profile-screening", "donor-profile-feedback"]) {
    document.getElementById(id).replaceChildren();
  }
  document.getElementById("donor-profile-form").reset();
  renderOverview();
  renderMedicalPanel();
  renderRequesterRequests([]);
  document.getElementById("requester-requests-message").textContent = "";
  document.getElementById("request-search").value = "";
  document.getElementById("donor-search-form").reset();
  updateNav();
  showView("home");
}

document.getElementById("signin-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const restoreButton = setSubmitLoading(event.currentTarget, "Signing in…");
  const email = document.getElementById("signin-email").value.trim();
  const password = document.getElementById("signin-password").value;
  try {
    const { user } = await api("/auth/login", { method: "POST", body: JSON.stringify({ email, password, remember: document.getElementById("remember-me").checked }) });
    authGeneration++;
    session.email = user.email; session.name = user.firstName; session.role = user.role;
    document.getElementById("signin-form").reset();
    if (session.role === "Donor") {
      const result = await api("/donor/profile");
      Object.assign(donor, newDonor(), result.profile || {}, { formSubmitted: Boolean(result.profile) });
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
      phone: document.getElementById("signup-phone").value.trim(), dateOfBirth: document.getElementById("signup-dob").value, role,
      termsAccepted: document.getElementById("signup-terms").checked
    }) });
    session.name = user.firstName; session.email = user.email; session.role = user.role;
    Object.assign(donor, newDonor()); document.getElementById("med-confirm").checked = false;
    document.getElementById("signup-form").reset(); selectRole(role); afterAuth(true);
  } catch (error) { showAuthError("signup-error", error.message); }
  finally { restoreButton(); }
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

async function loadRequesterDashboard() {
  const generation = authGeneration;
  const message = document.getElementById("requester-requests-message");
  message.textContent = "Loading your profile and requests…";
  try {
    const [{ profile }, { requests }] = await Promise.all([api("/requester/profile"), api("/requester/requests")]);
    if (generation !== authGeneration) return;
    document.getElementById("requester-name").textContent = `${profile.firstName} ${profile.lastName}`;
    document.getElementById("requester-contact").textContent = `${profile.email} · ${profile.phone || "Phone not provided"}`;
    renderRequesterRequests(requests);
    message.textContent = requests.length ? "Your requests are shown below." : "You have not submitted any blood requests yet.";
  } catch (error) { if (generation === authGeneration) message.textContent = error.message; }
}

let trackedRequests = [];
let requestStatus = "All";
function renderRequesterRequests(requests) {
  trackedRequests = requests;
  document.getElementById("total-requests").textContent = requests.length;
  document.getElementById("pending-requests").textContent = requests.filter(r => r.status === "Pending").length;
  document.getElementById("cancelled-requests").textContent = requests.filter(r => r.status === "Cancelled").length;
  const search = document.getElementById("request-search").value.trim().toLowerCase();
  requests = requests.filter(r => (requestStatus === "All" || r.status === requestStatus) && (r.hospitalName || "").toLowerCase().includes(search));
  const list = document.getElementById("requester-request-list");
  list.replaceChildren();
  for (const item of requests) {
    const card = document.createElement("article");
    card.className = "requester-request";
    const details = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = `${item.bloodType} · ${item.quantity} unit${item.quantity === 1 ? "" : "s"} · ${item.status}`;
    const meta = document.createElement("p");
    meta.textContent = `${item.hospitalName || "Hospital not specified"} · ${item.location} · Needed ${item.requiredDate || "date not set"}`;
    details.append(title, meta); card.append(details);
    const responseButton = document.createElement("button");
    responseButton.type = "button";
    responseButton.className = "button button-outline button-small";
    responseButton.textContent = "View responses";
    const responseList = document.createElement("div");
    responseList.hidden = true;
    responseButton.addEventListener("click", async () => {
      if (!responseList.hidden) { responseList.hidden = true; return; }
      responseList.hidden = false;
      responseList.textContent = "Loading responses...";
      try {
        const { responses } = await api(`/requests/${item.id}/responses`);
        responseList.replaceChildren();
        if (!responses.length) responseList.textContent = "No responses yet.";
        for (const response of responses) {
          const row = document.createElement("p");
          row.textContent = "Response " + response.Response_ID + " · " + response.Response_Status;
          responseList.append(row);
        }
      } catch (error) { responseList.textContent = error.message; }
    });
    card.append(responseButton, responseList);
    if (item.status === "Pending") {
      const cancel = document.createElement("button");
      cancel.className = "button button-outline button-small"; cancel.type = "button"; cancel.textContent = "Cancel request";
      cancel.addEventListener("click", async () => {
        cancel.disabled = true;
        try { await api(`/requester/requests/${item.id}`, { method: "PUT", body: JSON.stringify({ status: "Cancelled" }) }); await loadRequesterDashboard(); }
        catch (error) { cancel.disabled = false; showToast(error.message); }
      });
      card.append(cancel);
    }
    list.append(card);
  }
}

document.getElementById("request-search").addEventListener("input", () => renderRequesterRequests(trackedRequests));
document.querySelectorAll(".request-filter").forEach(button => button.addEventListener("click", () => {
  requestStatus = button.dataset.status;
  document.querySelectorAll(".request-filter").forEach(b => {
    b.classList.toggle("active", b === button);
    b.setAttribute("aria-pressed", String(b === button));
  });
  renderRequesterRequests(trackedRequests);
}));

document.getElementById("donor-search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("donor-search-message");
  const results = document.getElementById("donor-results");
  const generation = authGeneration;
  message.textContent = "Searching approved, available donors…"; results.replaceChildren();
  const params = new URLSearchParams();
  const bloodType = document.getElementById("donor-search-type").value;
  const location = searchCity.value;
  if (bloodType) params.set("bloodType", bloodType);
  if (location) params.set("location", location);
  try {
    const { donors } = await api(`/donors/search?${params.toString()}`);
    if (generation !== authGeneration) return;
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
  const generation = authGeneration;
  const restoreButton = setSubmitLoading(event.currentTarget, "Saving profile…");
  try {
    const { profile } = await api("/donor/profile", { method: "PUT", body: JSON.stringify({ city, availability: selected.dataset.availability }) });
    if (generation !== authGeneration) return;
    Object.assign(donor, profile); openDashboard("medical");
  } catch (error) { showToast(error.message); }
  finally { restoreButton(); }
});

/* ---------- Dashboard ---------- */

const panels = {
  overview: document.getElementById("overview-panel"),
  blood: document.getElementById("blood-panel"),
  profile: document.getElementById("donor-profile-panel"),
  medical: document.getElementById("medical-panel"),
  donations: document.getElementById("donations-panel")
};

async function renderDonorActivity() {
  const generation = authGeneration;
  const responses = document.getElementById("donor-response-history");
  const bookings = document.getElementById("donor-booking-history");
  responses.textContent = bookings.textContent = "Loading activity…";
  try {
    const data = await api("/donor/activity");
    if (generation !== authGeneration) return;
    document.getElementById("donor-response-count").textContent = data.responses.length;
    document.getElementById("donor-accepted-count").textContent = data.responses.filter(r => r.status === "Accepted").length;
    document.getElementById("donor-booking-count").textContent = data.bookings.length;
    function render(container, items, kind) {
      container.replaceChildren();
      if (!items.length) { container.textContent = "No " + kind + " yet."; return; }
      for (const item of items) {
        const card = document.createElement("article");
        card.className = "activity-card";
        const title = document.createElement("h3");
        title.textContent = item.bloodType + " · " + item.status;
        const detail = document.createElement("p");
        detail.textContent = (item.hospital || "Hospital not specified") + " · " + (item.location || "") + " · " + (item.date || "");
        card.append(title, detail);
        if (item.donationStatus) {
          const status = document.createElement("p");
          status.textContent = "Donation: " + item.donationStatus.replaceAll("_", " ");
          card.append(status);
        }
        container.append(card);
      }
    }
    render(responses, data.responses, "responses");
    render(bookings, data.bookings, "bookings");
  } catch (error) {
    if (generation === authGeneration) responses.textContent = bookings.textContent = error.message;
  }
}

function openDashboard(panel) {
  document.getElementById("dash-name").textContent = session.name;
  document.getElementById("dash-avatar").textContent = (session.name || "?").charAt(0).toUpperCase();
  showView("dashboard");
  showPanel(panel);
}


function showPanel(name) {
  Object.entries(panels).forEach(([key, el]) => { el.hidden = key !== name; });
  document.querySelectorAll(".side-link").forEach(link => link.classList.toggle("active", link.dataset.panel === name));
  if (name === "overview" || name === "blood") loadDonorData();
  if (name === "profile") loadDonorProfile();
  if (name === "medical") renderMedicalPanel();
  if (name === "donations") renderDonorActivity();
  window.scrollTo({ top: 0 });
}
document.querySelectorAll(".side-link").forEach(link => link.addEventListener("click", () => {
  if (panels[link.dataset.panel]) showPanel(link.dataset.panel);
  else showToast("This section is unavailable.");
}));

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

  const eligibility = document.getElementById("eligibility-card");
  if (eligibility) {
    eligibility.hidden = !approved;
    document.getElementById("eligibility-title").textContent = "Screening approved";
    document.getElementById("eligibility-note").textContent = "Medical staff must confirm eligibility for each donation.";
  }
  // Requests
  document.getElementById("requests-sub").textContent =
    "Compatible with " + (donor.bloodType || "your blood type") +
    (donor.city ? " · " + donor.city : "");
  renderRequestList(document.getElementById("request-list"));
  renderRequestList(document.getElementById("blood-request-list"));
}

function renderRequestList(list) {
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
    const reviewed = ["approved", "rejected"].includes(donor.screeningStatus);
    document.getElementById("new-medical-form").hidden = !reviewed;
    document.getElementById("med-review-message").textContent = reviewed
      ? "Latest review: " + donor.screeningStatus + ". Submit a new form when an updated review is needed."
      : "Your form is awaiting review by medical staff.";
    return;
  }
  // keep what is selected while switching between pages (not saved anywhere)
  document.querySelectorAll(".med-q").forEach((row) => {
    const a = donor.answers[row.dataset.q];
    row.querySelectorAll("button").forEach((b) => b.classList.toggle("selected", b.dataset.a === a));
  });
  document.querySelectorAll("#blood-chips button").forEach((b) => b.classList.toggle("selected", b.dataset.bt === donor.bloodType));
}

document.getElementById("new-medical-form").addEventListener("click", () => {
  donor.formSubmitted = false;
  donor.answers = {};
  document.getElementById("med-confirm").checked = false;
  renderMedicalPanel();
});

async function loadDonorProfile() {
  const generation = authGeneration;
  const feedback = document.getElementById("donor-profile-feedback");
  feedback.textContent = "Loading profile…";
  try {
    const { profile } = await api("/donor/profile");
    if (generation !== authGeneration) return;
    if (!profile) throw new Error("Complete your donor profile first.");
    Object.assign(donor, profile);
    document.getElementById("donor-profile-account").textContent = session.name + " · " + session.email + " · " + (profile.bloodType || "");
    document.getElementById("donor-profile-screening").textContent = "Screening: " + (profile.screeningStatus || "pending");
    document.getElementById("donor-profile-city").value = profile.city || "";
    feedback.textContent = "";
  } catch (error) { feedback.textContent = error.message; }
}
document.getElementById("donor-profile-form").addEventListener("submit", async event => {
  event.preventDefault();
  const feedback = document.getElementById("donor-profile-feedback");
  const typed = document.getElementById("donor-profile-city").value.trim().toLowerCase();
  const city = CITIES.find(value => value.toLowerCase() === typed);
  if (!city) { feedback.textContent = "Choose a supported city."; return; }
  const restore = setSubmitLoading(event.currentTarget, "Saving…");
  const generation = authGeneration;
  try {
    const result = await api("/donor/profile", { method: "PUT", body: JSON.stringify({city, availability: donor.availability}) });
    if (generation !== authGeneration) return;
    Object.assign(donor, result.profile);
    feedback.textContent = "Profile saved.";
  } catch (error) { feedback.textContent = error.message; }
  finally { restore(); }
});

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

  const generation = authGeneration;
  const restoreButton = setSubmitLoading(event.currentTarget, "Submitting for review…");
  try {
    await api("/donor/medical-form", { method: "POST", body: JSON.stringify({ answers: donor.answers, bloodType: donor.bloodType, consent: true }) });
    if (generation !== authGeneration) return;
    donor.formSubmitted = true; donor.screeningStatus = "pending"; renderMedicalPanel();
  } catch (error) { showToast(error.message); }
  finally { restoreButton(); }
});

document.getElementById("go-overview").addEventListener("click", () => {
  clearTimeout(redirectTimer);
  showPanel("overview");
});

async function restoreSession() {
  const generation = authGeneration;
  try {
    const { user } = await api("/auth/me");
    if (generation !== authGeneration) return;
    authGeneration++;
    session.name = user.firstName; session.email = user.email; session.role = user.role; session.loggedIn = true;
    updateNav();
    if (user.role === "Donor") {
      const currentGeneration = authGeneration;
      const result = await api("/donor/profile");
      if (currentGeneration !== authGeneration) return;
      Object.assign(donor, newDonor(), result.profile || result.draft || {}, { formSubmitted: Boolean(result.profile) });
      startDonorFlow();
    } else if (user.role === "Requester") {
      openRequesterDashboard();
    } else if (["Coordinator", "Medical Staff"].includes(user.role)) { window.location.href = "staff.html"; }
    else { updateNav(); showView("home"); }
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
  document.querySelector(".stats-status").textContent = "Live statistics from Lifeline.";
}).catch(() => {
  document.querySelector(".stats-status").textContent = "Statistics are unavailable until the database is connected.";
});
restoreSession();
