# Lifeline workflow rules

## Request lifecycle

A requester creates a Pending request. A coordinator approves or rejects it.
Only Approved and Processing requests are visible to matching, available donors
whose latest medical form is approved. The donor explicitly accepts or declines.
A coordinator creates a future booking for an accepted response and confirms
it. Confirmation changes an Approved request to Processing.

A cancelled or rejected booking has a Cancelled donation status. If no
confirmed or completed booking remains, the request returns to Approved.
Medical staff review donor forms and explicitly confirm eligibility for each donation before starting it. Coordinators cannot read medical answers. Medical staff can record donation progress only after a confirmed appointment
has begun and the donor's latest form is approved. A completed donation cannot
be cancelled through the booking endpoint.

A coordinator can complete a Processing request after a completed donation,
after outstanding bookings are resolved, and after explicitly confirming that
the requested quantity was fulfilled. The current schema does not record units
collected per booking. Fulfillment therefore requires a staff confirmation.
The API limits active and completed bookings to the requested quantity as a
conservative reservation rule. Automatic quantity accounting requires an agreed schema change and a process
for recording actual units.

## Concurrency and access

Workflow writes lock the request and donor account before checking current
state. This serializes duplicate responses and conflicting bookings through
the API. Medical form submission and review lock the donor account. The API
checks current database roles for protected donor and requester routes and
staff routes check roles in the database.

## Existing records

Run the SELECT statements in `scripts/audit_workflows.sql` against the
intended database to count legacy inconsistencies. Review any nonzero result
with the responsible team. The application does not silently delete or rewrite
historical records. The CI suite uses a separate disposable MySQL database.
