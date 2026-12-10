# Private GitHub dataset access

DATAVAULT can use the private `Mark-Louie27/datavault-datasets` repository as a version-controlled source for small and medium datasets. This is separate from the hosted DATAVAULT API and its PostgreSQL/S3-compatible object storage.

## Configure read access

Create a fine-grained GitHub personal access token restricted to the `datavault-datasets` repository with **Contents: Read-only** permission. Add it to the training machine's environment or secret manager as:

```text
DATAVAULT_DATASET_GITHUB_TOKEN=YOUR_READ_ONLY_TOKEN
```

Do not commit the token or paste it into notebooks. Private repository access requires a token; unauthenticated access will not work.

## Quick start

```python
from datavault import GitHubDatasetClient

with GitHubDatasetClient() as datasets:
    catalog = datasets.list_datasets()
    versions = datasets.list_versions("sales-forecast")
    csv_path = datasets.download_dataset(
        "sales-forecast", version="1.0.0", artifact="cleaned",
        destination="training-data",
    )
    frame = datasets.load_dataframe(
        "sales-forecast", version="1.0.0", artifact="cleaned"
    )
```

The repository's `catalog/datasets.json` lists dataset IDs and available versions. Each version points to an immutable JSON manifest under `manifests/`. The manifest maps artifact names such as `raw`, `cleaned`, and `processed` to file paths, SHA-256 checksums, sizes, and formats.

## Versioning and integrity

- Pin `version` in experiments; do not rely on `latest` for reproducible training.
- The client checks manifest identity and verifies SHA-256 and byte size by default.
- Dataset artifacts use immutable versioned paths. Publish a new semantic version rather than replacing an existing file.
- The client downloads an artifact locally. `load_dataframe` currently supports CSV and loads the full file into memory.

## GitHub size constraints

GitHub is not an unlimited data lake. Keep individual committed files well below the 100 MB hard limit. For larger files, use DATAVAULT's S3-compatible object-storage layer and keep metadata/manifests in the dataset repository. The client reads ordinary GitHub files; it does not fetch Git LFS objects.

## Separation from API-backed datasets

- `DataVaultClient` reads datasets registered in the DATAVAULT API.
- `GitHubDatasetClient` reads versioned artifacts from the private GitHub dataset repository.
- Neither training client requires direct database or object-storage credentials.

For publishing, use the separate write-scoped credential and atomic publisher documented in [GITHUB_DATASET_PUBLISHING.md](GITHUB_DATASET_PUBLISHING.md). Never reuse the read-only training token for publishing.
