"""Read-only client for versioned datasets in the private DATAVAULT GitHub repository."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

import httpx


class GitHubDatasetClient:
    """Discover, verify, and download datasets from a private GitHub repository.

    The token should be a fine-grained GitHub token with read-only Contents access
    to the dataset repository. Set DATAVAULT_DATASET_GITHUB_TOKEN in the runtime
    environment; never hard-code or commit it.

    Example:
        with GitHubDatasetClient() as datasets:
            versions = datasets.list_versions("sales-forecast")
            csv_path = datasets.download_dataset(
                "sales-forecast", version="1.0.0", artifact="cleaned"
            )
    """

    def __init__(
        self,
        repository: str = "Mark-Louie27/datavault-datasets",
        token: str | None = None,
        ref: str = "main",
        timeout: float = 120.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.repository = repository.strip("/")
        self.ref = ref
        self.token = token or os.getenv("DATAVAULT_DATASET_GITHUB_TOKEN")
        if not self.token:
            raise ValueError(
                "A read-only GitHub token is required. Set "
                "DATAVAULT_DATASET_GITHUB_TOKEN."
            )
        if self.repository.count("/") != 1:
            raise ValueError("repository must use the owner/name format")
        self._client = httpx.Client(
            base_url="https://api.github.com",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=timeout,
            transport=transport,
        )

    def _api_path(self, path: str) -> str:
        safe_path = PurePosixPath(path)
        if safe_path.is_absolute() or ".." in safe_path.parts:
            raise ValueError("Unsafe repository path in dataset catalog")
        return f"/repos/{self.repository}/contents/{safe_path.as_posix()}"

    def _read_repository_file(self, path: str) -> bytes:
        response = self._client.get(self._api_path(path), params={"ref": self.ref})
        response.raise_for_status()
        payload = response.json()

        # GitHub returns base64 content for ordinary files up to its Contents API
        # response threshold. Larger files expose a download_url instead.
        encoded = payload.get("content")
        if payload.get("encoding") == "base64" and encoded:
            return base64.b64decode(encoded)

        download_url = payload.get("download_url")
        if download_url:
            parsed = urlsplit(download_url)
            expected_owner, expected_repo = self.repository.split("/", 1)
            path_parts = parsed.path.strip("/").split("/")
            if (
                parsed.scheme != "https"
                or parsed.hostname != "raw.githubusercontent.com"
                or len(path_parts) < 3
                or path_parts[0].casefold() != expected_owner.casefold()
                or path_parts[1].casefold() != expected_repo.casefold()
            ):
                raise ValueError("GitHub returned an unexpected download URL")
            download = self._client.get(download_url)
            download.raise_for_status()
            return download.content

        raise ValueError(f"GitHub did not return readable content for {path}")

    def _read_json(self, path: str) -> dict[str, Any]:
        try:
            value = json.loads(self._read_repository_file(path))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid JSON file in dataset repository: {path}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"Expected a JSON object in {path}")
        return value

    def list_datasets(self) -> list[dict[str, Any]]:
        """Return catalog entries from the selected repository ref."""
        catalog = self._read_json("catalog/datasets.json")
        if catalog.get("catalog_version") != 1:
            raise ValueError("Unsupported DATAVAULT dataset catalog version")
        datasets = catalog.get("datasets")
        if not isinstance(datasets, list):
            raise ValueError("Dataset catalog must contain a datasets array")
        return datasets

    def _find_dataset(self, dataset_id: str) -> dict[str, Any]:
        for dataset in self.list_datasets():
            if dataset.get("dataset_id") == dataset_id:
                return dataset
        raise KeyError(f"Dataset not found: {dataset_id}")

    def list_versions(self, dataset_id: str) -> list[dict[str, Any]]:
        """List published versions for a dataset, newest/latest per catalog metadata."""
        versions = self._find_dataset(dataset_id).get("versions", [])
        if not isinstance(versions, list):
            raise ValueError(f"Invalid versions list for dataset {dataset_id}")
        return versions

    def get_manifest(self, dataset_id: str, version: str | None = None) -> dict[str, Any]:
        dataset = self._find_dataset(dataset_id)
        versions = dataset.get("versions", [])
        selected = version or dataset.get("latest_version")
        entry = next(
            (item for item in versions if item.get("version") == selected), None
        )
        if entry is None:
            raise KeyError(f"Version {selected!r} not found for dataset {dataset_id}")
        manifest_path = entry.get("manifest_path")
        if not isinstance(manifest_path, str) or not manifest_path.startswith("manifests/"):
            raise ValueError("Invalid manifest_path in dataset catalog")
        manifest = self._read_json(manifest_path)
        if manifest.get("dataset_id") != dataset_id or manifest.get("dataset_version") != selected:
            raise ValueError("Dataset manifest identity does not match the catalog")
        return manifest

    def download_dataset(
        self,
        dataset_id: str,
        version: str | None = None,
        artifact: str = "cleaned",
        destination: str | Path = "datasets",
        verify: bool = True,
    ) -> Path:
        """Download one manifest artifact, verify SHA-256, and return its local path.

        Artifacts are named in the manifest's files mapping, commonly raw,
        cleaned, or processed. Downloads are written atomically.
        """
        manifest = self.get_manifest(dataset_id, version)
        file_record = manifest.get("files", {}).get(artifact)
        if not isinstance(file_record, dict):
            raise KeyError(f"Artifact {artifact!r} is not published for {dataset_id}")

        relative_path = file_record.get("path")
        if not isinstance(relative_path, str):
            raise ValueError("Manifest artifact is missing its path")
        safe_path = PurePosixPath(relative_path)
        if (
            safe_path.is_absolute()
            or ".." in safe_path.parts
            or not safe_path.parts
            or safe_path.parts[0] not in {"datasets", "samples"}
        ):
            raise ValueError("Unsafe artifact path in dataset manifest")

        content = self._read_repository_file(relative_path)
        if verify:
            expected_hash = file_record.get("sha256")
            actual_hash = hashlib.sha256(content).hexdigest()
            if not expected_hash or actual_hash != expected_hash:
                raise ValueError(
                    f"SHA-256 verification failed for {dataset_id} "
                    f"{manifest.get('dataset_version')} {artifact}"
                )
            expected_size = file_record.get("size_bytes")
            if expected_size is not None and len(content) != expected_size:
                raise ValueError(f"File size verification failed for {relative_path}")

        folder = Path(destination)
        folder.mkdir(parents=True, exist_ok=True)
        suffix = PurePosixPath(relative_path).suffix or ".bin"
        output = folder / f"{dataset_id}-{manifest['dataset_version']}-{artifact}{suffix}"
        temporary = output.with_name(output.name + ".part")
        try:
            temporary.write_bytes(content)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
        return output

    def load_dataframe(
        self,
        dataset_id: str,
        version: str | None = None,
        artifact: str = "cleaned",
        destination: str | Path = "datasets",
    ):
        """Download a CSV artifact and return it as a pandas DataFrame."""
        import pandas as pd

        path = self.download_dataset(dataset_id, version, artifact, destination)
        if path.suffix.lower() != ".csv":
            raise ValueError("load_dataframe currently supports CSV artifacts only")
        return pd.read_csv(path)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "GitHubDatasetClient":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
