"use strict";
const params = new URLSearchParams(location.search);
const fragment = new URLSearchParams(location.hash.slice(1));
const token = fragment.get("reset");
const mode = token ? "reset" : params.get("mode") === "forgot" ? "forgot" : "support";
if (token) history.replaceState(null, "", location.pathname);
document.getElementById(mode + "-panel").hidden = false;
const feedback = document.getElementById("recovery-feedback");
async function submitRecovery(path, payload, form) {
  const button = form.querySelector("button");
  button.disabled = true;
  feedback.textContent = "Working…";
  try {
    const response = await fetch("/api/auth/" + path, {
      method: "POST", credentials: "same-origin",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Request failed.");
    feedback.textContent = result.message;
    form.reset();
    if (path === "reset-password") form.hidden = true;
  } catch (error) { feedback.textContent = error.message || "Connection failed."; }
  finally { button.disabled = false; }
}
document.getElementById("forgot-form").addEventListener("submit", event => {
  event.preventDefault();
  submitRecovery("forgot-password", {email: document.getElementById("forgot-email").value.trim()}, event.currentTarget);
});
document.getElementById("reset-form").addEventListener("submit", event => {
  event.preventDefault();
  const password = document.getElementById("reset-password").value;
  if (password !== document.getElementById("reset-confirm").value) { feedback.textContent = "Passwords do not match."; return; }
  submitRecovery("reset-password", {token, password}, event.currentTarget);
});
document.getElementById("support-form").addEventListener("submit", event => {
  event.preventDefault();
  submitRecovery("support", {email: document.getElementById("support-email").value.trim(), message: document.getElementById("support-message").value}, event.currentTarget);
});