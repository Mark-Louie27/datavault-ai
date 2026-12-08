# DATAVAULT deployment

## Architecture
- Render Web Service: FastAPI API, deployed from main after a reviewed merge.
- GitHub Actions: weekly collection every Sunday at 02:17 UTC (11:17 Japan / 10:17 Philippines), plus manual dispatch.
- Supabase Postgres: persistent dataset and version metadata.
- Cloudflare R2: persistent raw, processed, report, and manifest objects.

Render free services sleep after 15 minutes without inbound traffic and have ephemeral filesystems. Do not use local SQLite or Render local files as durable cloud storage. Configure Postgres and R2 before using hosted ingestion.

## 1. Supabase Postgres
1. Create a Supabase project.
2. Open Project Settings → Database → Connection string.
3. Copy the Postgres URI and add it as DATAVAULT_DATABASE_URL in Render and GitHub Actions secrets. For a Render environment that cannot reach the direct IPv6 endpoint, use Supabase’s Session Pooler connection string (port 5432). Ensure the URI uses sslmode=require.
4. Keep the database password private. DATAVAULT creates its metadata tables automatically.

## 2. Cloudflare R2
1. Create a bucket, for example datavault-datasets.
2. Create an R2 API token with Object Read & Write access limited to this bucket.
3. Configure these values in Render and GitHub Actions:
   - DATAVAULT_R2_ENDPOINT_URL = https://ACCOUNT_ID.r2.cloudflarestorage.com
   - DATAVAULT_R2_ACCESS_KEY_ID
   - DATAVAULT_R2_SECRET_ACCESS_KEY
   - DATAVAULT_R2_BUCKET

Never commit credentials. The local .env file is ignored by Git.

## 3. Render API
1. Merge the reviewed implementation into main.
2. In Render choose New → Blueprint and connect Mark-Louie27/datavault-ai.
3. Confirm the web service deploys from main, not develop.
4. Add the Supabase and R2 environment values above, plus DATAVAULT_ALLOWED_SOURCE_HOSTS (comma-separated exact hostnames).
5. Generate a long random API key locally and set it as DATAVAULT_API_KEY in Render. Keep it private.
5. Deploy and test /api/v1/health and /docs on your onrender.com URL.

The free service can take about a minute to wake after inactivity. Its local filesystem is ephemeral; use Postgres and R2 for durable data.

## 4. API authentication
All hosted dataset routes require an Authorization: Bearer YOUR_API_KEY header. The health endpoint remains public. Keep DATAVAULT_API_KEY in Render's environment settings; do not add it to source control or the weekly collector workflow.

## 5. GitHub Actions secrets
In GitHub Settings → Secrets and variables → Actions, create:
- DATAVAULT_DATABASE_URL
- DATAVAULT_R2_ENDPOINT_URL
- DATAVAULT_R2_ACCESS_KEY_ID
- DATAVAULT_R2_SECRET_ACCESS_KEY
- DATAVAULT_R2_BUCKET
- DATAVAULT_ALLOWED_SOURCE_HOSTS
- DATAVAULT_SOURCES_JSON

DATAVAULT_SOURCES_JSON must be a JSON array of approved source names and HTTPS JSON URLs, for example:
[{"name":"sample-public-api","url":"https://api.example.org/data.json"}]

The hostname must also be included in DATAVAULT_ALLOWED_SOURCE_HOSTS. Replace the example with an API you are authorized to collect from. Respect its license, terms, privacy obligations, and rate limits.

## 6. Test automation
1. Merge the workflow into the default branch (main); GitHub schedule events run only from the default branch.
2. Open Actions → DATAVAULT weekly collection → Run workflow for a manual test.
3. Review logs. The run fails if one or more configured sources fail.
4. The schedule is Sunday 02:17 UTC. GitHub can delay scheduled runs under load and may disable schedules in public repositories after 60 days without repository activity.

## 7. Local development
Omit database and R2 settings to use the local SQLite/filesystem fallback.
Windows PowerShell:
- py -m venv .venv
- .\\.venv\\Scripts\\Activate.ps1
- pip install -r requirements.txt
- Copy-Item .env.example .env
- uvicorn app.main:app --reload

Use only public/authorized APIs. Do not bypass authentication, paywalls, rate limits, or access controls.
