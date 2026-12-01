# Team branch integration record

The working version is on `integration/phase-one`. The raw team contributions listed below are retained under `team-contributions/` so their original code remains available for review. Only code compatible with the agreed Phase 1 database and authenticated web flow is activated.

| Source branch | Contribution | Integration treatment |
|---|---|---|
| `feature/integration` | Existing single-page Basmala frontend, Flask starter, MySQL connector, Nour console files | Preserved as the project base; frontend is now served by Flask and uses API sessions. |
| `basmala-frontend` | Current `index.html`, `script.js`, `style.css` donor experience | Kept as the primary frontend and extended with the requester workspace and schema-backed medical questions. |
| `Judy-Frontend` | Blood request page and form styles/script | Original files retained in `team-contributions/Judy-Frontend/`; request page/styles are active at the project root. The localStorage script was replaced with authenticated API submission. Judy's query-string shortcut to a donor dashboard was not used because it bypasses authentication. |
| `nour-backend` | Console registration and salted PBKDF2 demos | Original scripts remain in `nour backend/`. Their in-memory account storage was not activated; Flask uses `Password_Hash` and Werkzeug password hashes with database-backed sessions. |
| `khalil-backend` | In-memory request, donor response, medical form, inventory simulations | Original files retained in `team-contributions/khalil-backend/`. Request, response, and medical screening concepts are implemented through Flask and the existing SQL tables. Inventory and booking simulation remain out of Phase 1. |
| `feature/database-setup` | MySQL table definitions and relationships | Original schema retained under `team-contributions/feature-database-setup/schema.sql`; corrected DDL is active at `database/schema.sql`. Read-only inspection found the installed database already calls the field `Age_Eligibility`, while the branch DDL misspells it `ge_Eligibility`. The active schema/API follow the installed name; a conditional data-preserving rename is provided in `database/migrations/001_rename_ge_eligibility.sql`. |

## Retrieved branch heads

These are the remote branch commits inspected for this integration:

- `feature/integration`: `a1adaa8c860dd4775c705e580e7aabac576730fd`
- `basmala-frontend`: `1687f822764d9db86f27006cdfeb570088eff5d8`
- `Judy-Frontend`: `70d8cdc7dad31ae5ed9254d8ee51f87c13c38e48`
- `nour-backend`: `919941df78aeb150769c7ed6ac83804adf1731ee`
- `khalil-backend`: `b5d45196e50cba272b04b9cd3634dad91f0e13bc`
- `feature/database-setup`: `d5d834e1e7af35c83cdacf5a2c2c55471bcaf698`

## Database correction

The database branch's schema had a duplicated `City ENUM(` line and invalid `medical_form` separators. The active copy fixes those syntax errors and uses the installed database's `Age_Eligibility` column name. The migration conditionally renames the branch typo without dropping the column or its values. The configured database already has `Age_Eligibility`; no migration was applied to it. Existing databases should be backed up and checked before running the migration.
