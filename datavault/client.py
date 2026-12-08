"""Small Python client for downloading and loading DATAVAULT datasets."""
from pathlib import Path
from typing import Any

import httpx


class DataVaultClient:
    """Access a DATAVAULT API without handling object-storage credentials.

    Example:
        client = DataVaultClient("https://your-api.onrender.com", api_key="...")
        datasets = client.list_datasets()
        frame = client.load_dataframe(datasets[0]["dataset_id"])
    """

    def __init__(self, base_url: str, api_key: str, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )

    def list_datasets(self) -> list[dict[str, Any]]:
        response = self._client.get("/api/v1/datasets")
        response.raise_for_status()
        return response.json()["items"]

    def list_versions(self, dataset_id: str) -> list[dict[str, Any]]:
        response = self._client.get(f"/api/v1/datasets/{dataset_id}/versions")
        response.raise_for_status()
        return response.json()["items"]

    def download_dataset(self, dataset_id: str, destination: str | Path = "datasets") -> Path:
        """Download the cleaned CSV and return its local path."""
        folder = Path(destination)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{dataset_id}.csv"
        with self._client.stream("GET", f"/api/v1/datasets/{dataset_id}/download") as response:
            response.raise_for_status()
            with path.open("wb") as output:
                for chunk in response.iter_bytes():
                    output.write(chunk)
        return path

    def load_dataframe(self, dataset_id: str):
        """Download a dataset and return it as a pandas DataFrame."""
        import pandas as pd

        return pd.read_csv(self.download_dataset(dataset_id))

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
