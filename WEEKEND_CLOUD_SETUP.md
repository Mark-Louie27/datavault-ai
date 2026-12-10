# DATAVAULT weekend cloud connection runbook

This runbook records the selected topology for the first hosted connection. The code is provider-ready, but no live credentials, database, bucket, or cloud integration test is assumed to exist until each verification step passes.

## Confirmed architecture

- **Primary database: Neon PostgreSQL.** Use this as the only active DATAVAULT registry database.
- **Primary object storage: Supabase Storage.** Use one private S3-compatible bucket for raw, cleaned, processed, and report artifacts.
- **Independent backup: pending user confirmation.** Backblaze B2 is the recommended first option because its official signup page advertises no credit card required and its pricing includes the first 10 GB free. Cloudflare R2 remains an alternative, but activation requires a subscription checkout and payment method.
- **API: Render.** Keep deployment on the stable branch configured for the service; implementation work stays on development branches until reviewed.
- **Collection and backup: GitHub Actions.** Scheduled jobs run independently of Render's sleep behavior.
- **Curated datasets: private `datavault-datasets` repository.** Use it for smaller immutable CSVs, manifests, schemas, samples, and documentation. Large artifacts remain in object storage.

## Step 1 — create the Neon database

1. Create or open your Neon project.
2. Create a dedicated database for DATAVAULT if one does not already exist.
3. Copy the PostgreSQL connection string from Neon. Use the pooled endpoint where appropriate for hosted/serverless workloads; retain the SSL parameters supplied by Neon.
4. Store it as `DATAVAULT_DATABASE_URL` in Render and as a GitHub Actions repository secret.

Do not share the URI in chat or commit it. Do not use a Neon admin credential in application code if a more limited database role can be used.

## Step 2 — create the Supabase primary bucket

1. Open your Supabase project and create a **private** Storage bucket dedicated to DATAVAULT.
2. Generate S3 access credentials from the Supabase dashboard's Storage S3 settings.
3. Copy the exact S3 endpoint, access key, secret, and region shown by Supabase. Do not guess the region or construct the endpoint.
4. Configure the following in Render and GitHub Actions:

- `DATAVAULT_STORAGE_ENDPOINT_URL`
- `DATAVAULT_STORAGE_ACCESS_KEY_ID`
- `DATAVAULT_STORAGE_SECRET_ACCESS_KEY`
- `DATAVAULT_STORAGE_BUCKET`
- `DATAVAULT_STORAGE_REGION`

Keep the bucket private. Never put service-role keys, database passwords, or S3 secrets in frontend code or a committed `.env` file.

## Step 3 — confirm and create independent backup storage

**Recommended: Backblaze B2**, subject to your confirmation.

1. Create/enable Backblaze B2 Cloud Storage and verify the account.
2. Create a private bucket in a suitable region.
3. Create an application key scoped only to that bucket with the minimum read/write permissions needed by the backup job.
4. Copy the S3-compatible endpoint, key ID, application key, bucket name, and region exactly as shown in the dashboard.
5. Configure:

- `DATAVAULT_BACKUP_STORAGE_ENDPOINT_URL`
- `DATAVAULT_BACKUP_STORAGE_ACCESS_KEY_ID`
- `DATAVAULT_BACKUP_STORAGE_SECRET_ACCESS_KEY`
- `DATAVAULT_BACKUP_STORAGE_BUCKET`
- `DATAVAULT_BACKUP_STORAGE_REGION`

Do not point backup variables at the Supabase primary bucket. A second bucket is not a backup until the scheduled export/copy completes and a restore drill succeeds.

Alternative: Cloudflare R2 offers a monthly Standard free tier, but enabling the R2 subscription requires checkout and a payment method. Check current pricing and account terms before choosing it.

## Step 4 — configure deployment and collection

Render environment:
- `DATAVAULT_DATABASE_URL`
- all five `DATAVAULT_STORAGE_*` values
- `DATAVAULT_API_KEY` (strong random value)
- `DATAVAULT_ALLOWED_SOURCE_HOSTS`

GitHub Actions repository secrets:
- `DATAVAULT_DATABASE_URL`
- all five primary `DATAVAULT_STORAGE_*` values
- `DATAVAULT_API_KEY`
- `DATAVAULT_ALLOWED_SOURCE_HOSTS`
- `DATAVAULT_SOURCES_JSON`
- all five `DATAVAULT_BACKUP_STORAGE_*` values after the backup provider is confirmed

Only add source URLs you are authorized to collect from. The hostname must match the allowlist. Keep personal, confidential, or restricted source data out of GitHub dataset snapshots unless explicitly approved.

Never paste credentials into chat, issues, pull requests, or repository files. Enter them directly in provider dashboards, Render environment settings, and GitHub Actions secrets.

## Step 5 — verify before enabling recurring collection

1. Confirm the Render health endpoint responds.
2. Run the collector workflow manually with a known, approved test source.
3. Confirm a raw object, cleaned object, report/manifest, and corresponding PostgreSQL records exist.
4. Download one artifact through the authenticated API and verify its checksum.
5. After backup credentials are configured, run the backup workflow manually.
6. Confirm the backup manifest is written last and object hashes/sizes match.
7. Perform a restore drill into a separate empty test database and bucket.
8. Only then rely on scheduled collection and backup.

Do not treat a green workflow as proof of restore capability until the restore drill passes. Monitor provider quotas and keep at least 20% storage headroom.

## Current readiness

- [x] Neon account exists.
- [x] Supabase account exists.
- [x] Primary provider topology selected: Neon PostgreSQL + Supabase Storage.
- [ ] Neon project/database and application connection role configured.
- [ ] Supabase private bucket and S3 credentials created.
- [ ] Backblaze B2 (recommended) confirmed by user or alternative chosen.
- [ ] Backup bucket and restricted credentials created.
- [ ] Render environment variables configured.
- [ ] GitHub Actions secrets configured.
- [ ] Manual collection, artifact verification, backup, and restore drill passed.

## Provider boundaries

- Neon is the selected PostgreSQL registry; Supabase is selected for primary object storage.
- Supabase Storage, R2, and Backblaze B2 are S3-compatible storage paths supported by the current adapter; validate actual endpoint, region, and credentials with a real upload/download/hash test.
- MongoDB, Turso/libSQL, Cloudflare D1, Firebase, and Redis are not PostgreSQL-compatible replacements for the current registry.
- A second database or bucket does not automatically replicate data.
