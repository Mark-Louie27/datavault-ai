"""Atomic publisher for immutable dataset versions in the private GitHub dataset repo."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping
from urllib.parse import quote

import httpx


_DATASET_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_ARTIFACTS = {"raw", "cleaned", "processed"}
_MAX_FILE_BYTES = 90 * 1024 * 1024


class GitHubDatasetPublisher:
    """Publish a new immutable version with one Git commit.

    Use a dedicated fine-grained token restricted to datavault-datasets with
    Contents: Read and write. It is deliberately separate from the read-only
    training token. Never use this publisher in an untrusted web request.
    """

    def __init__(
        self,
        repository: str = "Mark-Louie27/datavault-datasets",
        token: str | None = None,
        branch: str = "main",
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.repository = repository.strip("/")
        if self.repository.count("/") != 1:
            raise ValueError("repository must use owner/name format")
        self.token = token or os.getenv("DATAVAULT_DATASET_GITHUB_WRITE_TOKEN")
        if not self.token:
            raise ValueError(
                "A write-scoped GitHub token is required. Set "
                "DATAVAULT_DATASET_GITHUB_WRITE_TOKEN."
            )
        self.branch = branch
        self.client = httpx.Client(
            base_url="https://api.github.com",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=timeout,
            transport=transport,
        )

    def _request(self, method: str, path: str, **kwargs):
        response = self.client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()

    def _get_file(self, path: str) -> dict:
        encoded_path = quote(path, safe="/")
        payload = self._request(
            "GET", f"/repos/{self.repository}/contents/{encoded_path}",
            params={"ref": self.branch},
        )
        if payload.get("encoding") != "base64" or not payload.get("content"):
            raise ValueError(f"Cannot read repository file: {path}")
        return json.loads(base64.b64decode(payload["content"]))

    def publish(
        self,
        *,
        dataset_id: str,
        version: str,
        name: str,
        description: str,
        source_description: str,
        artifacts: Mapping[str, str | Path],
        source_uri: str | None = None,
        license_name: str | None = None,
        collected_at: str | None = None,
        schema_path: str | None = None,
        cleaning_notes: list[str] | None = None,
        intended_use: list[str] | None = None,
        privacy_classification: str = "internal",
        tags: list[str] | None = None,
    ) -> dict:
        """Publish raw/cleaned/processed local files as one atomic Git commit."""
        if not _DATASET_ID.fullmatch(dataset_id):
            raise ValueError("dataset_id must be lowercase kebab-case")
        if not _VERSION.fullmatch(version):
            raise ValueError("version must use MAJOR.MINOR.PATCH")
        if not name.strip() or not description.strip() or not source_description.strip():
            raise ValueError("name, description, and source_description are required")
        if not artifacts or set(artifacts) - _ARTIFACTS:
            raise ValueError("artifacts must include raw, cleaned, or processed files only")
        if privacy_classification not in {"public", "internal", "confidential", "restricted"}:
            raise ValueError("invalid privacy_classification")

        prepared: dict[str, tuple[str, bytes, str]] = {}
        for artifact, input_path in artifacts.items():
            path = Path(input_path)
            if not path.is_file():
                raise FileNotFoundError(path)
            content = path.read_bytes()
            if not content:
                raise ValueError(f"Artifact is empty: {artifact}")
            if len(content) > _MAX_FILE_BYTES:
                raise ValueError(f"Artifact exceeds 90 MB GitHub safety limit: {artifact}")
            if path.name in {".", ".."} or "/" in path.name or "\\" in path.name:
                raise ValueError(f"Unsafe artifact filename: {path.name}")
            relative = f"datasets/{artifact}/{dataset_id}/{version}/{path.name}"
            prepared[artifact] = (relative, content, hashlib.sha256(content).hexdigest())

        catalog = self._get_file("catalog/datasets.json")
        if catalog.get("catalog_version") != 1 or not isinstance(catalog.get("datasets"), list):
            raise ValueError("Unsupported or invalid dataset catalog")
        entries = catalog["datasets"]
        dataset = next((item for item in entries if item.get("dataset_id") == dataset_id), None)
        if dataset is None:
            dataset = {
                "dataset_id": dataset_id,
                "name": name.strip(),
                "description": description.strip(),
                "latest_version": version,
                "versions": [],
            }
            if tags:
                dataset["tags"] = tags
            entries.append(dataset)
        elif any(item.get("version") == version for item in dataset.get("versions", [])):
            raise ValueError(f"Dataset version already exists and is immutable: {dataset_id}@{version}")
        else:
            latest = dataset.get("latest_version")
            if latest and tuple(map(int, version.split("."))) <= tuple(map(int, latest.split("."))):
                raise ValueError("New dataset versions must be greater than the current latest_version")
            dataset["name"] = name.strip()
            dataset["description"] = description.strip()
            if tags is not None:
                dataset["tags"] = tags

        manifest_path = f"manifests/{dataset_id}/{version}.json"
        if any(item.get("manifest_path") == manifest_path for item in dataset.get("versions", [])):
            raise ValueError(f"Manifest already exists: {manifest_path}")
        manifest_files = {}
        for artifact, (relative, content, digest) in prepared.items():
            record = {
                "path": relative,
                "sha256": digest,
                "size_bytes": len(content),
                "format": Path(relative).suffix.lstrip(".").lower() or "binary",
            }
            if record["format"] == "csv":
                try:
                    import csv
                    rows = list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))
                    record["row_count"] = max(len(rows) - 1, 0)
                    record["column_count"] = len(rows[0]) if rows else 0
                except (UnicodeDecodeError, csv.Error):
                    pass
            manifest_files[artifact] = record

        created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        source = {"description": source_description.strip(), "uri": source_uri, "license": license_name}
        if collected_at:
            source["collected_at"] = collected_at
        manifest = {
            "manifest_version": 1,
            "dataset_id": dataset_id,
            "dataset_version": version,
            "created_at": created_at,
            "source": source,
            "files": manifest_files,
            "schema": schema_path,
            "cleaning_notes": cleaning_notes or [],
            "privacy_classification": privacy_classification,
            "intended_use": intended_use or [],
        }
        dataset["versions"].append({"version": version, "manifest_path": manifest_path})
        dataset["latest_version"] = version

        # Build all blobs and the catalog/manifest updates, then publish one commit.
        ref = self._request("GET", f"/repos/{self.repository}/git/ref/heads/{self.branch}")
        parent_sha = ref["object"]["sha"]
        parent = self._request("GET", f"/repos/{self.repository}/git/commits/{parent_sha}")
        tree_entries = []
        for relative, content, _digest in prepared.values():
            blob = self._request(
                "POST", f"/repos/{self.repository}/git/blobs",
                json={"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"},
            )
            tree_entries.append({"path": relative, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        for relative, value in (
            (manifest_path, manifest),
            ("catalog/datasets.json", catalog),
        ):
            blob = self._request(
                "POST", f"/repos/{self.repository}/git/blobs",
                json={"content": json.dumps(value, indent=2, ensure_ascii=False) + "\n", "encoding": "utf-8"},
            )
            tree_entries.append({"path": relative, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        tree = self._request(
            "POST", f"/repos/{self.repository}/git/trees",
            json={"base_tree": parent["tree"]["sha"], "tree": tree_entries},
        )
        commit = self._request(
            "POST", f"/repos/{self.repository}/git/commits",
            json={
                "message": f"data({dataset_id}): publish v{version}",
                "tree": tree["sha"],
                "parents": [parent_sha],
            },
        )
        # Non-forced update: concurrent changes cause a safe rejection, not history rewrite.
        self._request(
            "PATCH", f"/repos/{self.repository}/git/refs/heads/{self.branch}",
            json={"sha": commit["sha"], "force": False},
        )
        return {
            "dataset_id": dataset_id,
            "version": version,
            "manifest_path": manifest_path,
            "commit_sha": commit["sha"],
            "files": manifest_files,
        }

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> "GitHubDatasetPublisher":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
