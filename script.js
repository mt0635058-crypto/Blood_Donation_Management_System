const views = {
  home: document.getElementById("home-view"),
  signin: document.getElementById("signin-view"),
  signup: document.getElementById("signup-view"),
  choose: document.getElementById("choose-view"),
  profile: document.getElementById("profile-view"),
  dashboard: document.getElementById("dashboard-view")
};

/* ---------- App state (replace with backend data later) ---------- */
const session = { name: "", email: "", role: "", intent: null, loggedIn: false };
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

/* ---------- Demo accounts store ----------
   TODO(backend): remove. Accounts, passwords and donor data must live on the server.
   This only simulates "already registered" so the sign-in / sign-up errors can be built and tested. */
const USERS_KEY = "lifeline_demo_users";
function getUsers() { try { return JSON.parse(localStorage.getItem(USERS_KEY)) || {}; } catch (e) { return {}; } }
function setUsers(users) { try { localStorage.setItem(USERS_KEY, JSON.stringify(users)); } catch (e) { /* ignore */ } }
function saveDonor() {
  if (!session.email) return;
  const users = getUsers();
  const user = users[session.email.toLowerCase()];
  if (!user) return;
  user.donor = JSON.parse(JSON.stringify(donor));
  setUsers(users);
}
function loadDonorFor(user) {
  Object.assign(donor, newDonor(), user.donor || {});
  if (!donor.formSubmitted) { donor.answers = {}; donor.bloodType = ""; }   // no drafts: unsent forms are not kept
  document.getElementById("med-confirm").checked = false;
}

/* TODO(backend): replace with fetch("/api/donor/overview") and fill `donor`, then call renderOverview(). */
function loadDonorData() { renderOverview(); }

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
  const wantsDonor = session.intent === "donor" || (isSignup && session.role === "Blood donor");
  session.intent = null;
  if (wantsDonor) startDonorFlow();
  else showView("choose");           // find a donor / become a donor
}

/* Become a donor: profile (city) -> medical form -> overview. Returning donors skip finished steps. */
function startDonorFlow() {
  if (donor.formSubmitted) openDashboard("overview");
  else if (!donor.city) showView("profile");
  else openDashboard("medical");
}

function signOut() {
  Object.assign(session, { name: "", email: "", role: "", intent: null, loggedIn: false });
  Object.assign(donor, newDonor());
  updateNav();
  showView("home");
}

document.getElementById("signin-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const email = document.getElementById("signin-email").value.trim();
  const password = document.getElementById("signin-password").value;
  // TODO(backend): verify credentials on the server.
  const user = getUsers()[email.toLowerCase()];
  if (!user || user.password !== password) {
    showAuthError("signin-error", "Incorrect email or password. Please try again.");
    return;
  }
  session.email = email;
  session.name = user.firstName;
  session.role = user.role;
  loadDonorFor(user);
  document.getElementById("signin-form").reset();
  afterAuth(false);
});

document.getElementById("signup-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const email = document.getElementById("signup-email").value.trim();
  const users = getUsers();
  // TODO(backend): create the account on the server.
  if (users[email.toLowerCase()]) {
    showAuthError("signup-error", "An account with this email already exists. Please sign in instead.");
    return;
  }
  const firstName = titleCase(document.getElementById("signup-first-name").value.trim());
  const role = document.getElementById("signup-role").value;
  users[email.toLowerCase()] = { firstName, role, password: document.getElementById("signup-password").value, donor: newDonor() };
  setUsers(users);
  session.name = firstName;
  session.email = email;
  session.role = role;
  Object.assign(donor, newDonor());
  document.getElementById("med-confirm").checked = false;
  document.getElementById("signup-form").reset();
  selectRole(role);
  afterAuth(true);
});

document.getElementById("forgot-link").addEventListener("click", (event) => {
  event.preventDefault();
  showToast("Password reset will be available after connecting the backend.");
});
document.getElementById("nav-signout").addEventListener("click", signOut);
document.getElementById("dash-signout").addEventListener("click", signOut);

/* ---------- After sign in: find a donor / become a donor ---------- */
document.querySelectorAll("[data-choice]").forEach((btn) => btn.addEventListener("click", () => {
  if (btn.dataset.choice === "donor") startDonorFlow();
  else showToast("Find a donor will be available soon.");     // intentionally left empty for now
}));

/* ---------- Donor profile ---------- */

document.getElementById("profile-form").addEventListener("submit", (event) => {
  event.preventDefault();
    const selected = document.querySelector(".choice-tab.selected");   // optional now
  const typed = document.getElementById("profile-city").value.trim().toLowerCase();
  const city = CITIES.find((c) => c.toLowerCase() === typed);
  if (!city) { showToast("Please choose your city from the list."); return; }
  donor.city = city;
    if (selected) donor.availability = selected.dataset.availability;
    saveDonor();   // TODO(backend): save city.
  openDashboard("medical");
});

/* ---------- Dashboard ---------- */
const panels = { overview: document.getElementById("overview-panel"), medical: document.getElementById("medical-panel") };

function openDashboard(panel) {
  document.getElementById("dash-name").textContent = session.name;
  document.getElementById("dash-avatar").textContent = (session.name || "?").charAt(0).toUpperCase();
  showView("dashboard");
  showPanel(panel);
}

function showPanel(name) {
  Object.entries(panels).forEach(([key, el]) => { el.hidden = key !== name; });
  document.querySelectorAll(".side-link").forEach((l) => l.classList.toggle("active", l.dataset.panel === name));
  if (name === "overview") loadDonorData();
  if (name === "medical") renderMedicalPanel();
  window.scrollTo({ top: 0 });
}

document.querySelectorAll(".side-link").forEach((link) => link.addEventListener("click", () => {
  const p = link.dataset.panel;
  if (p === "overview" || p === "medical") showPanel(p);
  else showToast("This section will be available soon.");
}));

/* Availability dropdown */
const availBtn = document.getElementById("avail-btn");
const availMenu = document.getElementById("avail-menu");
availBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  availMenu.hidden = !availMenu.hidden;
  availBtn.setAttribute("aria-expanded", String(!availMenu.hidden));
});
availMenu.querySelectorAll("li").forEach((li) => li.addEventListener("click", () => {
  donor.availability = li.dataset.availability;   // TODO(backend): save availability
  saveDonor();
  availMenu.hidden = true;
  renderOverview();
}));
document.addEventListener("click", () => { availMenu.hidden = true; });

function formatDate(iso) {
  const d = new Date(iso);
  return { short: d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }), year: d.getFullYear() };
}


/* Time needed between two donations (same as the medical form question: "donated in the last 3 months"). */
const DONATION_GAP_MONTHS = 3;
function getEligibility() {
  if (!donor.lastDonation) return { eligible: true, nextDate: null };      // never donated
  const next = new Date(donor.lastDonation.date);
  next.setMonth(next.getMonth() + DONATION_GAP_MONTHS);
  return { eligible: next <= new Date(), nextDate: next };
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
  // Eligibility (only shown to approved donors)
  const elig = getEligibility();
  const eligCard = document.getElementById("eligibility-card");
  eligCard.hidden = !approved;
  eligCard.classList.toggle("ok", elig.eligible);
  if (elig.eligible) {
    document.getElementById("eligibility-title").textContent = "You’re eligible now";
    document.getElementById("eligibility-note").textContent = "You can donate whenever you’re ready.";
  } else {
    const f = formatDate(elig.nextDate.toISOString());
    document.getElementById("eligibility-title").textContent = "You can donate again on " + f.short + " " + f.year;
    document.getElementById("eligibility-note").textContent = "At least " + DONATION_GAP_MONTHS + " months are needed between donations.";
  }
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
        <div class="req-top"><h3>${r.bloodType} · ${r.units} unit${r.units > 1 ? "s" : ""} needed</h3><span class="tag ${r.urgent ? "urgent" : ""}">${r.urgent ? "Urgent" : "Standard"}</span></div>
        <strong>${r.name}</strong><p>${r.place}</p><p>${r.needed}</p>
        <div class="req-actions"><button class="button button-primary" type="button">Accept request</button><button class="button button-outline" type="button">Decline</button></div>
      </article>`).join("");
  }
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
    "Have you had any recent dental procedures or extractions?" ] }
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
document.getElementById("medical-form").addEventListener("submit", (event) => {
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

  // TODO(backend): send the form for review.
  donor.formSubmitted = true;
  donor.screeningStatus = "pending";
  saveDonor();
  renderMedicalPanel();
  clearTimeout(redirectTimer);
  redirectTimer = setTimeout(() => { if (!panels.medical.hidden) showPanel("overview"); }, 4000);
});

document.getElementById("go-overview").addEventListener("click", () => {
  clearTimeout(redirectTimer);
  showPanel("overview");
});
