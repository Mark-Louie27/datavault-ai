# Training data access

DATAVAULT supports two training-data sources: the hosted DATAVAULT API (with artifacts in private object storage) and the private `datavault-datasets` GitHub repository for manageable, version-controlled files. Training code should use the appropriate client rather than needing database or bucket credentials. See [GITHUB_DATASET_ACCESS.md](GITHUB_DATASET_ACCESS.md) for private GitHub dataset setup.

## Recommended workflow

1. Upload/collect and clean a dataset in DATAVAULT.
2. List the dataset catalog and copy the returned `dataset_id`.
3. Pin that ID in your experiment configuration so a later ingestion does not silently change the training input.
4. Use the Python client to download the cleaned CSV or load it directly into pandas.
5. Record the dataset ID, version ID, split seed, and preprocessing choices with every model run.

## Python quick start

Install the client dependencies in your training environment:

```bash
pip install httpx pandas
```

From the repository root, import the included client:

```python
from datavault import DataVaultClient

API_URL = "https://YOUR-DATAVAULT-API.onrender.com"
API_KEY = "YOUR_DATAVAULT_API_KEY"

with DataVaultClient(API_URL, API_KEY) as vault:
    datasets = vault.list_datasets()
    for item in datasets:
        print(item["dataset_id"], item["original_filename"], item["row_count"])

    # Pin a dataset ID after selecting it from the catalog.
    DATASET_ID = "paste-a-dataset-id-here"
    df = vault.load_dataframe(DATASET_ID)

print(df.head())
```

To save a local copy instead, call the method while the client is open:

```python
with DataVaultClient(API_URL, API_KEY) as vault:
    local_csv = vault.download_dataset(DATASET_ID, destination="data/training")
print(local_csv)
```

Keep the API key in an environment variable or secret manager. Never commit it to Git. The client talks to the authenticated DATAVAULT API; training machines do not need direct database or object-storage credentials.

## API endpoints

- `GET /api/v1/datasets` — catalog
- `GET /api/v1/datasets/{dataset_id}/versions` — lineage/version IDs
- `GET /api/v1/datasets/{dataset_id}/download` — cleaned CSV download

All dataset endpoints require `Authorization: Bearer YOUR_API_KEY` in hosted mode.

## Reproducibility and scaling

Dataset IDs are immutable ingestion identifiers; pin one in each training run. Store the dataset ID and the selected version ID beside model metrics/checkpoints. The current API download route returns the cleaned CSV for that dataset ID. For large-scale training, the next step should be streaming/Parquet and chunked loading; avoid loading a dataset larger than available RAM with `load_dataframe`.

The API currently exposes the cleaned CSV, not raw files or quality reports through the training client. Those can be added as explicit opt-in artifact endpoints later.
