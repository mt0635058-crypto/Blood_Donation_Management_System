# Continuous integration

GitHub Actions runs the Lifeline CI workflow on pushes, pull requests and manual
dispatch. It installs the backend dependencies, initializes the existing schema
in a disposable MySQL service, checks frontend JavaScript syntax and runs the
Python unittest suite.

The workflow uses a fictional test database and test-only credentials. It does
not use repository secrets or connect to the local project database. The optional deployment job is described in [deployment](deployment.md).

Run the fast, database-independent tests from the repository root after
installing `backend/requirements.txt`.

```powershell
python -m unittest discover -s tests -v
```

MySQL workflow tests are skipped unless `CI_TEST_DATABASE=1`. To run them
locally, first provision a disposable MySQL instance with a database named
`lifeline_ci_test`, then explicitly set `DB_HOST` to `127.0.0.1`,
`DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=lifeline_ci_test`, and
`CI_TEST_DATABASE=1` in your shell. Run `python scripts/init_test_db.py`
followed by the unittest command. These tests create fictional records.
Never point them at a database containing real data.
