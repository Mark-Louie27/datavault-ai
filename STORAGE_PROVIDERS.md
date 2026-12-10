# DATAVAULT free-tier provider connections

DATAVAULT separates its metadata database from dataset object storage so the project is not tied to one vendor.

## Selected first-deployment topology

| Role | Selected provider | Service | Status |
|---|---|---|---|
| Primary database | Neon | PostgreSQL | Account confirmed; project, database, and credentials still need setup |
| Primary object storage | Supabase | Private Storage bucket via S3 API | Account confirmed; bucket and S3 credentials still need setup |
| Independent backup | Pending confirmation; Backblaze B2 recommended | Separate private S3-compatible bucket | B2 advertises no card required for signup and first 10 GB free |

Do not configure two primary registry databases. Use Neon for `DATAVAULT_DATABASE_URL` and Supabase Storage for the primary `DATAVAULT_STORAGE_*` variables.

## Compatibility matrix

| Provider | Service | DATAVAULT compatibility | Notes |
|---|---|---|---|
| Neon | PostgreSQL | Ready through `DATAVAULT_DATABASE_URL` | Selected primary database; SSL connection string; pooled endpoint where appropriate |
| Supabase | Storage | Ready through generic S3 adapter | Selected primary object storage; private bucket, S3 endpoint, generated S3 access key/secret, bucket, and region |
| Supabase | PostgreSQL | Ready through `DATAVAULT_DATABASE_URL` | Supported alternative, but not selected as the active registry |
| Backblaze | B2 | Ready through generic S3 adapter | Recommended independent backup candidate; first 10 GB free; official signup says no credit card required |
| Cloudflare | R2 | Ready through generic S3 adapter | Alternative backup candidate; 10 GB-month Standard free tier and free egress, but R2 activation requires checkout/payment method |
| Tigris | Object Storage | S3-compatible; configure and validate before production | Use the endpoint and region shown in Tigris dashboard/docs |
| Filebase | Object Storage | S3-compatible; configure and validate before production | Use the endpoint and S3 credentials supplied by Filebase |
| Local machine | SQLite + filesystem | Ready for development | Not durable hosted storage; Render's local filesystem is ephemeral |

“Ready” means DATAVAULT has the relevant protocol adapter. It does not mean an account is connected, credentials have been supplied, or a live cloud integration test has passed. Tigris and Filebase should be tested with a real bucket before being relied on.

## Database connection

The registry currently supports:
- PostgreSQL through `DATAVAULT_DATABASE_URL` (Neon or Supabase).
- SQLite through `DATAVAULT_DATABASE_PATH` when no hosted database URL is set.

Do not paste a MongoDB, Turso/libSQL, Cloudflare D1, Firebase, or Redis URL into `DATAVAULT_DATABASE_URL`. Those are different database protocols and are not supported by the current registry. They require dedicated adapters and migrations.

For Neon, use the connection URI from the Neon dashboard and retain its SSL parameters. Use a pooled connection string if your hosting platform or workload needs it.

## Object-storage connection

The existing `boto3` adapter uses S3 API credentials. For any supported S3-compatible provider, configure:

```dotenv
DATAVAULT_STORAGE_ENDPOINT_URL=
DATAVAULT_STORAGE_ACCESS_KEY_ID=
DATAVAULT_STORAGE_SECRET_ACCESS_KEY=
DATAVAULT_STORAGE_BUCKET=
DATAVAULT_STORAGE_REGION=
```

For the independent backup bucket, use the corresponding `DATAVAULT_BACKUP_STORAGE_*` variables. Copy exact endpoints and regions from the provider. Do not guess or construct credentials. Use private buckets and server-side credentials. Keep secrets in Render environment variables and GitHub Actions secrets, never in source control or frontend code.

Legacy `DATAVAULT_R2_*` variables remain supported for existing R2 deployments.

## Backup provider selection

Backblaze B2 is the recommended starting point for this project if avoiding a payment card at signup is important: its official signup page says no credit card is required, and the current pricing page lists the first 10 GB as free. Usage beyond allowances may be billed; review current pricing and account verification before creating the bucket.

Cloudflare R2 is a viable alternative with a 10 GB-month Standard free tier, one million Class A requests and ten million Class B requests included monthly, and no internet egress fees. However, Cloudflare's setup and billing documentation says enabling R2 requires checkout and a primary payment method.

The user has not yet confirmed the backup provider. Do not create or configure one until they choose. A backup is useful only if it is independent, regularly updated, integrity-checked, and restorable. Do not point primary and backup settings at the same bucket.

## Quota and durability safeguards

- Free-tier limits, eligibility, payment requirements, and inactivity rules can change. Confirm current terms before entering credentials.
- Set an alert at 80% of the smallest relevant quota and stop ingestion before reaching the hard limit.
- Preserve raw inputs, cleaned outputs, reports, manifests, and metadata exports.
- Use unique object keys; do not overwrite previous dataset versions.
- Keep an independent copy outside the primary provider and test restoration.
- Never assume “free” means unlimited, permanent, or backed up.

## Official provider pages

- Supabase: https://supabase.com/pricing and https://supabase.com/docs/guides/storage/s3/compatibility
- Neon: https://neon.com/pricing and https://neon.com/docs/connect/connect-from-any-app
- Cloudflare R2: https://developers.cloudflare.com/r2/
- Backblaze B2: https://www.backblaze.com/cloud-storage/pricing and https://www.backblaze.com/sign-up/s3
- Tigris: https://www.tigrisdata.com/
- Filebase: https://filebase.com/
