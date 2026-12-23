"use strict";

const bloodRequestForm = document.getElementById("blood-request-form");
if (bloodRequestForm) {
  const dateInput = document.getElementById("required-date");
  const message = document.getElementById("form-message");
  const submit = bloodRequestForm.querySelector("[type=submit]");
  const today = new Date();
  const localToday = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  dateInput.min = localToday;
  const apiBase = location.protocol !== "file:" && location.port !== "5500" && location.port !== "5501" ? "/api" : "http://127.0.0.1:5000/api";
  fetch(`${apiBase}/auth/me`, { credentials: "include" }).then(async (response) => {
    if (!response.ok) { window.location.replace("/?requesterAuth=1"); return; }
    const result = await response.json();
    if (result.user?.role !== "Requester") window.location.replace("/");
  }).catch(() => setMessage("Cannot reach the server. Start the Flask app and try again.", "error"));

  bloodRequestForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      bloodType: document.getElementById("blood-group").value,
      quantity: Number(document.getElementById("quantity").value),
      location: document.getElementById("location").value,
      hospitalName: document.getElementById("hospital").value.trim(),
      requiredDate: dateInput.value
    };
    if (!Number.isInteger(payload.quantity) || payload.quantity < 1 || !payload.bloodType || !payload.location || !payload.hospitalName || !payload.requiredDate) {
      setMessage("Please complete all fields correctly.", "error");
      return;
    }
    if (payload.requiredDate < localToday) {
      setMessage("Please select today or a future date.", "error");
      return;
    }

    submit.disabled = true;
    submit.textContent = "Submitting…";
    try {
      const response = await fetch(`${apiBase}/requester/requests`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || "The request could not be submitted.");
      setMessage("Your request was saved and is pending review.", "success");
      bloodRequestForm.reset(); dateInput.min = localToday;
      window.setTimeout(() => { window.location.href = "/"; }, 900);
    } catch (error) {
      setMessage(error.message || "The server could not be reached. Please try again.", "error");
    } finally {
      submit.disabled = false;
      submit.textContent = "Submit request";
    }
  });

  function setMessage(text, type) {
    message.textContent = text;
    message.className = `form-message ${type}`;
  }
}
