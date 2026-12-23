// Add accessible selection states and inline feedback to the existing forms.
function syncChoiceStates() {
  document.querySelectorAll(".role-tab, .yn button, #blood-chips button").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.classList.contains("selected")));
  });
}

document.querySelectorAll(".med-q").forEach((row) => {
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", row.querySelector("span").textContent);
});
const bloodChips = document.getElementById("blood-chips");
bloodChips.setAttribute("role", "group");
bloodChips.setAttribute("aria-label", "Blood type");
document.querySelector(".role-tabs").setAttribute("role", "group");
document.querySelector(".role-tabs").setAttribute("aria-label", "Account role");
syncChoiceStates();

const choiceObserver = new MutationObserver(syncChoiceStates);
document.querySelectorAll(".role-tab, .yn button, #blood-chips button").forEach((button) => {
  choiceObserver.observe(button, { attributes: true, attributeFilter: ["class"] });
});

function fieldFeedback(field, message) {
  const id = field.id + "-feedback";
  let feedback = document.getElementById(id);
  if (!feedback) {
    feedback = document.createElement("span");
    feedback.id = id;
    feedback.className = "field-error";
    feedback.setAttribute("role", "alert");
    field.insertAdjacentElement("afterend", feedback);
  }
  feedback.textContent = message;
  if (message) {
    field.setAttribute("aria-invalid", "true");
    const ids = new Set((field.getAttribute("aria-describedby") || "").split(" ").filter(Boolean));
    ids.add(id);
    field.setAttribute("aria-describedby", [...ids].join(" "));
  } else {
    field.removeAttribute("aria-invalid");
  }
}

document.addEventListener("invalid", (event) => {
  const field = event.target;
  if (field.id && field.matches("input, select, textarea")) fieldFeedback(field, field.validationMessage);
}, true);
document.addEventListener("input", (event) => {
  const field = event.target;
  if (field.id && field.hasAttribute("aria-invalid")) fieldFeedback(field, "");
});

document.getElementById("profile-form").addEventListener("submit", (event) => {
  const field = document.getElementById("profile-city");
  const valid = [...document.getElementById("city-list").options]
    .some((option) => option.value.toLowerCase() === field.value.trim().toLowerCase());
  if (!valid) {
    event.preventDefault();
    event.stopImmediatePropagation();
    fieldFeedback(field, "Choose a city from the list.");
    field.focus();
  } else fieldFeedback(field, "");
}, true);

const medicalForm = document.getElementById("medical-form");
const medicalError = document.createElement("p");
medicalError.className = "field-error";
medicalError.id = "medical-feedback";
medicalError.setAttribute("role", "alert");
medicalForm.prepend(medicalError);
medicalForm.addEventListener("submit", (event) => {
  const missing = [...medicalForm.querySelectorAll(".med-q")].filter((row) => !row.querySelector(".selected"));
  const noBlood = !bloodChips.querySelector(".selected");
  const noConfirm = !document.getElementById("med-confirm").checked;
  medicalForm.querySelectorAll(".med-q").forEach((row) => row.classList.toggle("missing", missing.includes(row)));
  medicalForm.querySelectorAll(".med-q").forEach((row) => {
    if (missing.includes(row)) row.setAttribute("aria-describedby", medicalError.id);
    else row.removeAttribute("aria-describedby");
  });
  if (missing.length || noBlood || noConfirm) {
    event.preventDefault();
    event.stopImmediatePropagation();
    medicalError.textContent = "Answer each question, select a blood type, and confirm your answers.";
    (missing[0]?.querySelector("button") || (noBlood ? bloodChips.querySelector("button") : document.getElementById("med-confirm"))).focus();
  } else medicalError.textContent = "";
}, true);
medicalForm.addEventListener("click", () => { medicalError.textContent = ""; });

// The existing availability menu supports keyboard selection.
const availabilityButton = document.getElementById("avail-btn");
const availabilityMenu = document.getElementById("avail-menu");
const availabilityOptions = [...availabilityMenu.querySelectorAll("li")];
function syncAvailabilityOptions() {
  availabilityOptions.forEach((option) => option.setAttribute("aria-selected", String(option.classList.contains("selected"))));
}
availabilityOptions.forEach((option) => { option.tabIndex = -1; });
syncAvailabilityOptions();
const availabilityObserver = new MutationObserver(syncAvailabilityOptions);
availabilityOptions.forEach((option) => availabilityObserver.observe(option, { attributes: true, attributeFilter: ["class"] }));
function closeAvailability() {
  availabilityMenu.hidden = true;
  availabilityButton.setAttribute("aria-expanded", "false");
}
availabilityButton.addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    availabilityMenu.hidden = false;
    availabilityButton.setAttribute("aria-expanded", "true");
    availabilityOptions[event.key === "ArrowDown" ? 0 : availabilityOptions.length - 1].focus();
  }
});
availabilityMenu.addEventListener("keydown", (event) => {
  const index = availabilityOptions.indexOf(document.activeElement);
  if (event.key === "Escape") {
    event.preventDefault();
    closeAvailability();
    availabilityButton.focus();
  } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    availabilityOptions[(index + (event.key === "ArrowDown" ? 1 : -1) + availabilityOptions.length) % availabilityOptions.length].focus();
  } else if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    document.activeElement.click();
    closeAvailability();
    availabilityButton.focus();
  }
});
document.addEventListener("click", () => {
  if (availabilityMenu.hidden) availabilityButton.setAttribute("aria-expanded", "false");
});
document.addEventListener("focusin", (event) => {
  if (!availabilityMenu.contains(event.target) && event.target !== availabilityButton) closeAvailability();
});
