# DATAVAULT free-tier provider connections

DATAVAULT separates its metadata database from its dataset object storage. This avoids tying the whole project to one vendor.

## Compatibility matrix

| Provider | Service | DATAVAULT compatibility | Notes |
|---|---|---|---|
| Supabase | PostgreSQL | Ready through `DATAVAULT_DATABASE_URL` | PostgreSQL-compatible connection string |
| Neon | PostgreSQL | Ready through `DATAVAULT_DATABASE_URL` | PostgreSQL-compatible connection string; scale-to-zero can add cold-start latency |
| Supabase | Storage | Ready through generic S3 adapter | S3 endpoint, generated S3 access key/secret, bucket, and region |
| Cloudflare | R2 | Ready through generic S3 adapter | Use account-specific R2 endpoint and R2 API token credentials |
| Backblaze | B2 | Ready through generic S3 adapter | Use the S3-compatible endpoint for the bucket's region and application key credentials |
| Tigris | Object Storage | S3-compatible; configure and validate before production | Use the endpoint and region shown in Tigris documentation/dashboard |
| Filebase | Object Storage | S3-compatible; configure and validate before production | Use the endpoint and S3 credentials supplied by Filebase |
| Local machine | SQLite + filesystem | Ready for development | Not durable hosted storage; Render's local filesystem is ephemeral |

“Ready” means DATAVAULT already has the relevant protocol adapter. It does not mean your provider account is connected, credentials have been supplied, or a live cloud integration test has passed. Tigris and Filebase should be tested with a real bucket before being relied on.

## Database connection

The registry currently supports:
- PostgreSQL through `DATAVAULT_DATABASE_URL` (Supabase or Neon).
- SQLite through `DATAVAULT_DATABASE_PATH` when no hosted database URL is set.

Do not paste a MongoDB, Turso/libSQL, Cloudflare D1, Firebase, or Redis URL into `DATAVAULT_DATABASE_URL`. Those are different database protocols and are not supported by the current registry. They require dedicated adapters and migrations.

For PostgreSQL, use the provider's connection URI and ensure SSL is enabled where required. Use a pooled connection string if your hosting platform cannot reach the provider's direct endpoint.

## Object-storage connection

The existing `boto3` adapter uses S3 API credentials. For any supported S3-compatible provider, configure:

```dotenv
DATAVAULT_STORAGE_ENDPOINT_URL=
DATAVAULT_STORAGE_ACCESS_KEY_ID=
DATAVAULT_STORAGE_SECRET_ACCESS_KEY=
DATAVAULT_STORAGE_BUCKET=
DATAVAULT_STORAGE_REGION=
```

Copy the exact endpoint and region from the provider. Do not guess or construct credentials. Use a private bucket and server-side credentials. Keep them in Render environment variables and GitHub Actions secrets, never in source control or frontend code.

Legacy `DATAVAULT_R2_*` variables remain supported for existing R2 deployments.

## Provider selection recommendations

- Simplest all-in-one starter: Supabase PostgreSQL + Supabase Storage.
- Separate database and files: Neon PostgreSQL + Cloudflare R2 or Backblaze B2.
- Alternative S3-compatible bucket: Tigris or Filebase after a real upload/download/hash-verification test.
- Local development: SQLite + filesystem.

You can use one database provider and one object-storage provider. DATAVAULT does not currently perform multi-cloud dual writes or automatic replication. A second provider is not a backup until a scheduled export/copy job and a restore test exist.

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
- Backblaze B2: https://www.backblaze.com/cloud-storage
- Tigris: https://www.tigrisdata.com/
- Filebase: https://filebase.com/
