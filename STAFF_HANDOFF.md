# Phase 2 frontend handoff

## Scope

* #50: Coordinator overview with pending reviews, donor responses and scheduled bookings.
* #51: Medical form summaries and explicit review decisions with confirmation and follow-up notes.
* #52: Appointment creation, booking list and confirmed status updates.
* #53: Medical staff view and confirmed donation outcomes.
* #56: Responsive layout, keyboard focus and selection states, and inline form feedback.

## Run

Open `index.html` in a browser and select **Staff workspace**, or open `staff.html` directly. The workspace uses fictional in-memory data and resets on refresh. Use **Sample data state** to demonstrate loading, empty and error views. Enable **Simulate save error** to exercise failed saves.

## Integration

The integration owner should replace the collections in `staff.js` and local mutations in `staff-workflows.js` with the corresponding API calls. Connect the staff entry point to the application's staff navigation. The preview has no live API or persistent storage. No database migration is included.

## Verification

JavaScript syntax was checked for the existing and new scripts. The staff logic tests cover overview and review rendering, booking creation, a failed save, donation outcomes, and loading, empty and error states. Run them with `node --test tests/staff-ui.test.cjs`.

The following screens were reviewed in the frontend source for responsive styles and labels. Visual browser verification remains outstanding.

* Home and navigation, sign-in and sign-up
* Donor profile, medical form and dashboard
* Staff overview, review, bookings and donation status
