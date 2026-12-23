# Vercel and TiDB deployment

This branch adds a Vercel adapter and deployment configuration. The existing Flask application and local database are unchanged.

## Before deployment

1. Use a Vercel Hobby account for a non-commercial student project. Check the plan limits and decline any paid upgrade.
2. Import this repository with the project root set to the repository root and the Flask framework preset. Select the deployment branch explicitly. A first Vercel deployment can be public production, so configure and verify the environment before authorizing deployment.
3. In Vercel's private environment settings, set LIFELINE_DEPLOYMENT=demo, DB_NAME=lifeline_demo, DB_HOST, DB_PORT (the TiDB connection port), DB_USER and DB_PASSWORD from the separate TiDB instance. Set a stable random FLASK_SECRET_KEY of at least 32 characters, FLASK_DEBUG=false, and PUBLIC_BASE_URL to the exact HTTPS origin. The adapter uses the certifi CA bundle for verified TLS unless DB_SSL_CA is explicitly supplied.
4. Keep TiDB's spending limit at zero. Never commit credentials or use the local project's database. The hosted schema must be initialized separately, with fictional accounts only. Create staff accounts using the project's existing secure provisioning process.
5. Test the deployed homepage, assets, health and readiness endpoints, registration, login and role workflows with fictional data. Verify TiDB compatibility and concurrency behavior on the actual host.

## Security and limitations

Vercel runs Flask as a serverless function. The application's in-memory login and recovery rate limits are per instance and cannot be relied on across instances. Before inviting public users, configure and verify a shared rate limit or equivalent protection. Do not accept real medical data for this student deployment. Password recovery and support need separate mail configuration. Existing GitHub CI tests use MySQL and do not prove Vercel or TiDB compatibility.

Do not enable paid services or publish without approval. Keep deployment credentials and database passwords out of Git and logs.
