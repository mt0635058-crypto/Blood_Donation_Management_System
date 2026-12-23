const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function workspace(data) {
  const elements = new Map();
  const document = {
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, {
        addEventListener() {}, classList: {toggle() {}}, querySelector() { return null; }
      });
      return elements.get(id);
    },
    addEventListener() {}
  };
  const context = vm.createContext({document, console});
  for (const file of ["staff.js","staff-workflows.js"]) {
    vm.runInContext(fs.readFileSync(path.join(__dirname,"..",file),"utf8"), context);
  }
  vm.runInContext("staffData = " + JSON.stringify(data), context);
  return expression => vm.runInContext(expression, context);
}
const base = {role:"Coordinator", forms:[],requests:[],responses:[],bookings:[]};
test("coordinator sees request and booking controls", () => {
  const run = workspace({...base, requests:[{Request_ID:7,Request_Status:"Pending",Hospital_Name:"<script>"}]});
  assert.match(run('renderWorkflow("requests")'), /data-action="request"/);
  assert.match(run('renderWorkflow("requests")'), /&lt;script&gt;/);
  assert.match(run("JSON.stringify(panels())"), /bookings/);
});
test("medical staff navigation omits coordinator actions", () => {
  const run = workspace({...base,role:"Medical Staff",bookings:[{Booking_ID:2,Booking_Status:"Confirmed",Donation_Status:"Not_Started",Appointment_Date:"2000-01-01T10:00:00"}]});
  assert.doesNotMatch(run("JSON.stringify(panels())"), /requests|bookings|responses/);
  assert.match(run('renderWorkflow("donations")'), /data-action="donation"/);
});
test("reviews require explicit decisions", () => {
  const run = workspace({...base, role:"Medical Staff", forms:[{Form_ID:9,First_Name:"Test",Last_Name:"Donor"}]});
  const html = run('renderWorkflow("reviews")');
  assert.match(html, /Approved/);
  assert.match(html, /Rejected/);
  assert.match(html, /type="checkbox" required/);
});
test("only accepted unbooked responses offer booking", () => {
  const run = workspace({...base,responses:[{Response_ID:1,Response_Status:"Accepted",Request_Status:"Approved"},{Response_ID:2,Response_Status:"Rejected",Request_Status:"Approved"},{Response_ID:3,Response_Status:"Accepted",Request_Status:"Cancelled"}]});
  const html = run('renderWorkflow("responses")');
  assert.equal((html.match(/data-action="create-booking"/g)||[]).length,1);
});

test("coordinators cannot review medical forms", () => {
  const run = workspace({...base, forms:[{Form_ID:1}]});
  assert.doesNotMatch(run('JSON.stringify(panels())'), /reviews/);
  assert.doesNotMatch(run('renderWorkflow("reviews")'), /data-action="review"/);
});
