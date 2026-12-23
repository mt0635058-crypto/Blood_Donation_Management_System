# Lifeline demo deployment

The repository includes an opt-in Render configuration and a GitHub Actions
deployment job. Nothing is published by a push or pull request. The deployment
job runs only after a successful CI run when a maintainer manually dispatches
the workflow on `system-integration` with `deploy_demo` checked.

## Hosting and cost

Render offers a free web service with HTTPS, subject to idle spin-down and
usage limits. Render's persistent MySQL service is paid. Supply a separately
provisioned MySQL server if you choose another provider. Check its pricing,
availability and data retention before creating anything. Do not use the local
project database. No paid resources have been purchased or provisioned here.

## Prepare the separate database

1. Obtain approval for public hosting and select a MySQL service. Create an
   empty database named `lifeline_demo` and a dedicated least-privilege user.
   Remote connections require verified TLS. Configure `DB_SSL_CA` with the path
   to the provider's CA certificate on the server. Store the certificate as a
   Render secret file if needed. Configure the CA before initialization.
2. In a trusted shell with the demo environment variables set, run
   `python scripts/init_demo_db.py --confirm-empty-demo` once. The script
   refuses non-demo and nonempty databases. MySQL DDL is not transactional.
   If initialization fails, inspect the demo database before retrying.
3. Create fictional staff accounts using the existing `create-staff` CLI.
   Run it in a trusted environment connected only to the demo database.
   Use unique strong passwords. Do not reuse local staff credentials or real
   medical data. The existing staff provisioning command also supports private
   environment variables. See [staff setup](staff-workflows.md).

## Configure Render after approval

1. Connect the GitHub repository in Render and create a Blueprint from the
   `system-integration` branch using `render.yaml`, or configure a web service
   manually with the same build and start commands. Review the plan and costs
   before confirming. Creating the service can publish an initial deployment.
2. Set `PUBLIC_BASE_URL` to the service's HTTPS origin and supply the separate
   demo database settings in Render's environment settings. The generated
   Flask secret must remain stable. Add `DB_SSL_CA` when using a remote CA.
   Optional SMTP settings are documented in the README. Recovery and support
   remain unavailable without SMTP.
3. Confirm the service tracks `system-integration`, auto-deploy is off, and
   the health check is `/api/ready`. Never place secrets in Git.
4. In GitHub Actions create the environment `lifeline-demo`. Store the secret
   `RENDER_DEPLOY_HOOK_URL` there and the variable `LIFELINE_DEMO_URL` with the
   HTTPS origin. Configure required reviewers if your GitHub plan supports
   them. Protect access to the hook because it authorizes deployment.
5. Run **Lifeline Automated Testing** manually on `system-integration` with
   **Deploy the tested revision** checked only after approval. The job deploys
   the tested commit and waits for the same revision and database readiness.
   A successful hook alone means only that deployment was accepted. Check
   Render logs if verification times out.

Pushes and pull requests continue to run CI. No automatic public deployment
occurs on push. To enable continuous deployment on every successful push,
first obtain approval and then deliberately change the deployment condition
and protection settings. The app is an educational demo. Real clinical use
requires independent security, privacy and clinical review.
