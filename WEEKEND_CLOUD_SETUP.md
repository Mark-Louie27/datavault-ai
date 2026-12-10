# DATAVAULT weekend cloud connection runbook

This runbook is for connecting real provider accounts. The code is provider-ready, but no live credentials, bucket, database, or cloud integration test is assumed to exist until each step below passes.

## Recommended initial topology

- **Database:** choose one PostgreSQL provider, Supabase *or* Neon. Do not connect both as primary databases at the same time.
- **Primary object storage:** choose one S3-compatible provider. Supabase Storage S3 or Cloudflare R2 are the simplest existing paths.
- **Independent backup:** use a second private bucket, preferably in a different provider/account.
- **API:** Render deploys the stable `main` branch.
- **Collection and backup:** GitHub Actions runs scheduled jobs independently of Render's sleep behavior.
- **Curated datasets:** private `datavault-datasets` repo for smaller immutable CSVs, manifests, schemas, and samples. Large files remain in object storage.

## Step 1 — choose the database

Use exactly one value for `DATAVAULT_DATABASE_URL`.

**Supabase:** create a project, open Database connection strings, choose a connection method compatible with Render/GitHub Actions, and require SSL. Use the session pooler if direct connectivity is unsuitable.

**Neon:** create a project and database, copy the PostgreSQL connection string, keep the provider's SSL settings, and use the pooled endpoint for serverless/high-concurrency environments where appropriate.

Do not share the URI in chat or commit it. Set it as a protected Render environment variable and GitHub Actions secret named `DATAVAULT_DATABASE_URL`.

## Step 2 — choose the primary bucket

For Supabase Storage S3, create a **private** bucket and generate S3 access credentials in the dashboard. Copy the exact endpoint, access key, secret, and region displayed there.

For Cloudflare R2, create a private bucket and an R2 API token with only the required bucket read/write permissions. Copy the account-specific S3 endpoint and generated credentials.

Configure these names in both Render and GitHub Actions:
- `DATAVAULT_STORAGE_ENDPOINT_URL`
- `DATAVAULT_STORAGE_ACCESS_KEY_ID`
- `DATAVAULT_STORAGE_SECRET_ACCESS_KEY`
- `DATAVAULT_STORAGE_BUCKET`
- `DATAVAULT_STORAGE_REGION`

Never put service-role keys, database passwords, or S3 secrets in frontend code or a `.env` file committed to Git.

## Step 3 — configure the independent backup destination

Create a second private bucket, preferably under a different provider/account. Configure:
- `DATAVAULT_BACKUP_STORAGE_ENDPOINT_URL`
- `DATAVAULT_BACKUP_STORAGE_ACCESS_KEY_ID`
- `DATAVAULT_BACKUP_STORAGE_SECRET_ACCESS_KEY`
- `DATAVAULT_BACKUP_STORAGE_BUCKET`
- `DATAVAULT_BACKUP_STORAGE_REGION`

Use separate credentials scoped to the backup bucket. Do not point primary and backup settings to the same bucket.

## Step 4 — configure deployment and collection

Render environment:
- `DATAVAULT_DATABASE_URL`
- all five `DATAVAULT_STORAGE_*` values
- `DATAVAULT_API_KEY` (strong random value)
- `DATAVAULT_ALLOWED_SOURCE_HOSTS`

GitHub Actions repository secrets:
- the database and primary storage values above
- `DATAVAULT_API_KEY`
- `DATAVAULT_ALLOWED_SOURCE_HOSTS`
- `DATAVAULT_SOURCES_JSON`
- all five `DATAVAULT_BACKUP_STORAGE_*` values

Only add source URLs you are authorized to collect from. The hostname must match the allowlist. Keep personal, confidential, or restricted source data out of GitHub dataset snapshots unless explicitly approved.

## Step 5 — verify before enabling recurring collection

1. Confirm Render health endpoint responds.
2. Run the collector workflow manually with a known, approved test source.
3. Confirm a raw object, cleaned object, report/manifest, and PostgreSQL records exist.
4. Download one artifact through the authenticated API and verify its checksum.
5. Run the backup workflow manually.
6. Confirm the backup manifest is written last and object hashes/sizes match.
7. Perform a restore drill into a separate empty test database and bucket.
8. Only then rely on scheduled collection and backup.

Do not treat a green workflow as proof of restore capability until the restore drill passes. Monitor quotas and keep at least 20% storage headroom.

## Provider boundaries

- Supabase and Neon are PostgreSQL options; choose one active registry.
- Supabase Storage, R2, Backblaze B2, Tigris, and Filebase are possible S3-compatible storage options; validate actual endpoint/region/credentials before relying on a provider.
- MongoDB, Turso, Cloudflare D1, Firebase, and Redis are not PostgreSQL-compatible replacements for the current registry.
- A second database or bucket does not automatically replicate data.
