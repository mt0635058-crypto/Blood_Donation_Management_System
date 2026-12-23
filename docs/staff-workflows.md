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
