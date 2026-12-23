# Staff workflows

The Flask application exposes staff routes under `/api`. Access is checked
against the current user's database role. Medical review requires an explicit
decision and only changes pending forms.

For an existing database, back it up and apply
`database/migrations/002_staff_roles.sql` before creating staff accounts.
The migration extends the existing role enum. It does not create accounts.

From the project root, use the trusted server console to create a staff account:

```powershell
python -m flask --app backend/app.py create-staff
```

The command prompts for identity, role and password. Public registration
continues to accept only donor and requester roles. Configure a private
`FLASK_SECRET_KEY` before using staff accounts.

Routes include medical form review, request status changes, response listing
and review, booking creation and status changes, and donation status changes.
Coordinator and Medical Staff permissions are checked for each operation.

## Role-specific workspaces

Sign in on the home page. The server opens the workspace for the account’s role.

The Blood Donation Coordinator reviews requests, creates and confirms bookings for accepted donor responses, and verifies fulfillment before completing a request. Coordinators cannot access medical answers.

Medical Staff review pending forms and explicitly approve or reject them. At a confirmed appointment they assess eligibility for that donation, confirm the assessment before starting, and record the actual outcome. Nothing is approved automatically.

For a legacy database, the guarded command `flask --app backend/app.py migrate-staff-roles` extends the two-role enum. It refuses unexpected definitions. Back up before running it against production because MySQL DDL commits independently.

To provision both roles, set the private environment variables `LIFELINE_COORDINATOR_EMAIL`, `LIFELINE_COORDINATOR_PASSWORD`, `LIFELINE_MEDICAL_EMAIL` and `LIFELINE_MEDICAL_PASSWORD`, then run `flask --app backend/app.py provision-staff`. Optional names use corresponding `_FIRST_NAME` and `_LAST_NAME` suffixes. Existing accounts are never reassigned or reset. Rotate demo passwords before public deployment.

The schema does not record collected units per booking. The coordinator must verify fulfillment separately before completing a request.
