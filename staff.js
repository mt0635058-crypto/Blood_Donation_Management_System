const staffContent = document.getElementById("staff-content");
const staffNav = document.getElementById("staff-nav");
const staffFeedback = document.getElementById("staff-feedback");
let staffData = null;
let currentPanel = "overview";
function htmlText(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function staffNotice(message, error = false) {
  staffFeedback.textContent = message;
  staffFeedback.classList.toggle("is-error", error);
}
async function staffApi(path, method = "GET", data) {
  const response = await fetch("/api" + path, {
    method, credentials: "same-origin",
    headers: data ? {"Content-Type":"application/json"} : {},
    body: data ? JSON.stringify(data) : undefined
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(result.error || "The request could not be completed.");
    error.status = response.status;
    throw error;
  }
  return result;
}
function heading(title, detail = "") {
  return '<h1 tabindex="-1">' + htmlText(title) + '</h1><p class="staff-muted">' + htmlText(detail) + '</p>';
}
function card(content) { return '<section class="staff-card">' + content + '</section>'; }
function field(label, name, options) {
  return '<label class="staff-field">' + htmlText(label) + '<select name="' + name + '" required><option value="">Choose</option>' +
    options.map(([value, text]) => '<option value="' + htmlText(value) + '">' + htmlText(text) + '</option>').join("") + '</select></label>';
}
function action(kind, id, label, options) {
  return '<form data-action="' + kind + '" data-id="' + Number(id) + '">' +
    field("Decision", "status", options.map(v => [v,v])) +
    '<label class="staff-check"><input type="checkbox" required> Confirm this change</label>' +
    '<button class="staff-button primary" type="submit">' + htmlText(label) + '</button></form>';
}
function details(entries) {
  return '<dl class="staff-details">' + entries.map(([k,v]) => '<dt>' + htmlText(k) + '</dt><dd>' + htmlText(v) + '</dd>').join("") + '</dl>';
}
function list(items, render, empty = "No records found.") {
  return items.length ? items.map(render).join("") : card(htmlText(empty));
}
function panels() {
  return staffData.role === "Coordinator"
    ? [["overview","Overview"],["requests","Blood requests"],["responses","Donor responses"],["bookings","Bookings"]]
    : [["overview","Overview"],["reviews","Medical form review"],["donations","Donation status"]];
}
function renderStaff() {
  const links = panels();
  document.getElementById("staff-role").textContent = staffData.role === "Coordinator" ? "Blood Donation Coordinator" : "Medical Staff";
  staffNav.innerHTML = links.map(([key,label]) => '<button type="button" data-panel="' + key + '"' +
    (key === currentPanel ? ' aria-current="page"' : "") + '>' + label + '</button>').join("");
  staffContent.innerHTML = renderWorkflow(currentPanel);
}
async function loadStaff() {
  try {
    staffData = await staffApi("/staff/workspace");
    renderStaff();
  } catch (error) {
    if (error.status === 401 || error.status === 403) {
      staffContent.innerHTML = heading("Access required", "Sign in with an authorized staff account.") + '<a href="/">Go to sign in</a>';
      staffNav.replaceChildren();
    } else {
      staffContent.innerHTML = '<p>Unable to load the workspace.</p><button class="staff-button" id="staff-retry">Retry</button>';
      document.getElementById("staff-retry").onclick = loadStaff;
    }
    staffNotice(error.message || "Connection failed.", true);
    throw error;
  }
}
staffNav.addEventListener("click", event => {
  const button = event.target.closest("[data-panel]");
  if (!button || !staffData) return;
  currentPanel = button.dataset.panel;
  staffNotice("");
  renderStaff();
  staffContent.querySelector("h1")?.focus();
});
staffContent.addEventListener("click", event => {
  const button = event.target.closest("[data-go]");
  if (!button || !staffData || !panels().some(([key]) => key === button.dataset.go)) return;
  currentPanel = button.dataset.go;
  staffNotice("");
  renderStaff();
  staffContent.querySelector("h1")?.focus();
});
document.getElementById("staff-logout").addEventListener("click", async () => {
  try { await staffApi("/auth/logout", "POST", {}); window.location.href = "/"; }
  catch (error) { staffNotice(error.message, true); }
});
document.addEventListener("DOMContentLoaded", () => { loadStaff().catch(() => {}); });
