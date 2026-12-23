// Run with: node --test tests/staff-ui.test.cjs
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function createPreview() {
  const listeners = {};
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) {
      elements.set(id, {
        id, innerHTML: "", textContent: "", value: "ready", checked: false,
        handlers: {}, classList: { toggle() {} },
        addEventListener(type, fn) { (this.handlers[type] ||= []).push(fn); },
        querySelectorAll() { return []; }, querySelector() { return null; },
        append() {}, setAttribute() {}, removeAttribute() {}, focus() {}
      });
    }
    return elements.get(id);
  }
  const document = {
    getElementById: element,
    createElement: () => ({ dataset: {}, setAttribute() {} }),
    addEventListener(type, fn) { (listeners[type] ||= []).push(fn); }
  };
  class FormDataStub {
    constructor(form) { this.values = form.values; }
    get(key) { return this.values[key] ?? null; }
  }
  const context = vm.createContext({ document, FormData: FormDataStub, Date, console });
  for (const file of ["staff.js", "staff-workflows.js"]) {
    vm.runInContext(fs.readFileSync(path.join(__dirname, "..", file), "utf8"), context, { filename: file });
  }
  listeners.DOMContentLoaded.forEach((fn) => fn());
  const run = (source) => vm.runInContext(source, context);
  const submit = (form) => {
    form.closest = () => null;
    const event = { target: form, preventDefault() {} };
    element("staff-content").handlers.submit.forEach((fn) => fn(event));
  };
  return { element, run, submit };
}

test("overview and review decisions render", () => {
  const app = createPreview();
  assert.match(app.element("staff-content").innerHTML, /Coordinator overview/);
  app.run('showStaffPanel("reviews", false)');
  assert.match(app.element("staff-content").innerHTML, /REV-101/);
  const form = {
    dataset: { review: "REV-101" }, values: { decision: "Approved", confirm: "on", note: "" },
    reportValidity: () => true
  };
  app.element("staff-content").handlers.submit[0]({
    target: { closest: () => form }, preventDefault() {}
  });
  assert.equal(app.run('staffData.reviews[0].status'), "Approved");
});

test("booking creation, simulated failure and donation outcome", () => {
  const app = createPreview();
  app.run('showStaffPanel("bookings", false)');
  const form = {
    id: "booking-create", dataset: {}, values: { donor: "Sam Taylor", hospital: "North Hospital", date: "2099-01-10", time: "11:00" },
    matches: () => true, reportValidity: () => true
  };
  app.element("simulate-save-error").checked = true;
  app.submit(form);
  assert.equal(app.run("staffData.bookings.length"), 2);
  app.element("simulate-save-error").checked = false;
  app.submit(form);
  assert.equal(app.run("staffData.bookings.length"), 3);
  const donation = {
    dataset: { donation: "DN-103" }, values: { status: "Collected" },
    matches: () => true, reportValidity: () => true
  };
  app.run('showStaffPanel("donations", false)');
  app.submit(donation);
  assert.equal(app.run("staffData.donations[2].status"), "Collected");
  assert.equal(app.run("staffData.bookings[2].status"), "Completed");
});

test("loading, empty and error states render", () => {
  const app = createPreview();
  for (const [mode, expected] of [["loading", "Loading"], ["empty", "No records"], ["error", "Unable to load"]]) {
    app.run('sampleMode = "' + mode + '"; renderStaffPanel()');
    assert.match(app.element("staff-content").innerHTML, new RegExp(expected));
  }
});
