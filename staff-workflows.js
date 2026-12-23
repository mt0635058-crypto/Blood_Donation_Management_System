const reviewFields = [
  "Current_Medications","Previous_Illnesses","Chronic_Diseases","Previous_Surgeries",
  "Age_Eligibility","Weight_Eligibility","Recent_Blood_Donation","Blood_Disorders","Recent_Dental_Procedures"
];
const requestTransitions = {Pending:["Approved","Rejected","Cancelled"],Approved:["Cancelled"],Processing:["Completed"]};
const bookingTransitions = {Pending:["Confirmed","Rejected","Cancelled"],Confirmed:["Cancelled"]};
const donationTransitions = {Not_Started:["In_Progress","Cancelled"],In_Progress:["Completed","Cancelled"]};
function renderWorkflow(panel) {
  if (panel === "overview") {
    const coordinator = staffData.role === "Coordinator";
    const links = coordinator
      ? [["requests","Blood requests",staffData.requests.length],["responses","Donor responses",staffData.responses.length],["bookings","Bookings",staffData.bookings.length]]
      : [["reviews","Pending medical forms",staffData.forms.length],["donations","Donation status",staffData.bookings.length]];
    return heading(coordinator ? "Coordinator overview" : "Medical staff overview",
      coordinator ? "Review blood requests, arrange appointments for accepted responses, and manage bookings."
      : "Review pending donor forms and record donation outcomes for confirmed appointments.") +
      '<div class="staff-grid">' + links.map(([key,label,count]) => card('<h2>' + label + '</h2><span class="staff-count">' + count +
      '</span><button type="button" class="staff-button" data-go="' + key + '">Open</button>')).join("") + '</div>';
  }
  const allowed = staffData.role === "Coordinator" ? ["requests","responses","bookings"] : ["reviews","donations"];
  if (!allowed.includes(panel)) return heading("Access denied");
  if (panel === "reviews") return heading("Medical form review", "Review each pending form before recording a decision.") +
    list(staffData.forms, f => card('<h2>Form ' + Number(f.Form_ID) + '</h2>' +
      details([["Donor", f.First_Name + " " + f.Last_Name],["Blood type",f.Blood_Type],
        ...reviewFields.map(k => [k.replaceAll("_"," "), f[k]])]) +
      action("review", f.Form_ID, "Save review", ["Approved","Rejected"])), "No pending forms.");
  if (panel === "requests") return heading("Blood requests") +
    list(staffData.requests, r => card('<h2>Request ' + Number(r.Request_ID) + '</h2>' +
      details([["Hospital",r.Hospital_Name],["Location",r.Location],["Blood type",r.Blood_Type],["Quantity",r.Quantity],["Required date",r.Required_Date],["Status",r.Request_Status]]) +
      (requestTransitions[r.Request_Status] ? action("request", r.Request_ID, "Update request", requestTransitions[r.Request_Status]).replace("Confirm this change", r.Request_Status === "Processing" ? "I confirm the requested quantity has been fulfilled" : "Confirm this change") : "")));
  if (panel === "responses") return heading("Donor responses") +
    list(staffData.responses, r => card('<h2>Response ' + Number(r.Response_ID) + '</h2>' +
      details([["Donor",r.First_Name + " " + r.Last_Name],["Hospital",r.Hospital_Name],["Request",r.Request_ID],["Status",r.Response_Status]]) +
      (r.Response_Status === "Pending" ? action("response", r.Response_ID, "Reject pending response", ["Rejected"]) : "") +
      (r.Response_Status === "Accepted" && ["Approved","Processing"].includes(r.Request_Status) && !r.Booking_ID
        ? '<form data-action="create-booking" data-id="' + Number(r.Response_ID) + '"><label class="staff-field">Appointment<input type="datetime-local" name="appointment" required></label><button class="staff-button primary">Create booking</button></form>' : "")));
  if (panel === "bookings") return heading("Bookings") +
    list(staffData.bookings, b => card('<h2>Booking ' + Number(b.Booking_ID) + '</h2>' +
      details([["Donor",b.First_Name + " " + b.Last_Name],["Hospital",b.Hospital_Name],["Appointment",b.Appointment_Date],["Status",b.Booking_Status]]) +
      (b.Donation_Status === "Not_Started" && bookingTransitions[b.Booking_Status] ? action("booking", b.Booking_ID, "Update booking", bookingTransitions[b.Booking_Status]) : "")));
  if (panel === "donations") return heading("Donation status", "Updates are available for confirmed appointments that have begun.") +
    list(staffData.bookings.filter(b => b.Booking_Status === "Confirmed"), b => card('<h2>Booking ' + Number(b.Booking_ID) + '</h2>' +
      details([["Donor",b.First_Name + " " + b.Last_Name],["Hospital",b.Hospital_Name],["Appointment",b.Appointment_Date],["Donation status",b.Donation_Status]]) +
      (new Date(b.Appointment_Date) <= new Date() && donationTransitions[b.Donation_Status] ? action("donation", b.Booking_ID, "Update donation", donationTransitions[b.Donation_Status])
        .replace("Confirm this change", "I confirm the recorded outcome and that eligibility was assessed before starting") : "")));
  return heading("Workspace");
}
staffContent.addEventListener("submit", async event => {
  const form = event.target.closest("form[data-action]");
  if (!form) return;
  event.preventDefault();
  if (!form.reportValidity()) return;
  const id = Number(form.dataset.id), kind = form.dataset.action;
  const values = new FormData(form), status = values.get("status");
  const routes = {
    review:["/staff/medical-forms/" + id, "PUT", {decision:status}],
    request:["/requests/" + id + "/status", "PUT", {status, confirmFulfilled: status === "Completed" && Boolean(form.querySelector('input[type="checkbox"]')?.checked)}],
    response:["/staff/responses/" + id + "/status", "PUT", {status}],
    booking:["/staff/bookings/" + id + "/status", "PUT", {status}],
    donation:["/staff/bookings/" + id + "/donation-status", "PUT", {status, confirmEligibility: Boolean(form.querySelector('input[type="checkbox"]')?.checked)}],
    "create-booking":["/staff/bookings", "POST", {responseId:id,appointment:values.get("appointment")}]
  };
  if (!routes[kind]) return;
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    await staffApi(...routes[kind]);
    await loadStaff();
    staffNotice("Changes saved.");
  } catch (error) { staffNotice(error.message || "Save failed.", true); button.disabled = false; }
});
