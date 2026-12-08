import base64
import hashlib
import json

import httpx
import pytest

from datavault.github_datasets import GitHubDatasetClient


def test_private_github_dataset_download_verifies_hash_and_loads_csv(tmp_path):
    csv_bytes = b"date,value\n2026-01-01,12\n2026-01-02,15\n"
    digest = hashlib.sha256(csv_bytes).hexdigest()
    catalog = {
        "catalog_version": 1,
        "repository": "Mark-Louie27/datavault-datasets",
        "datasets": [{
            "dataset_id": "sample-series",
            "name": "Sample series",
            "description": "Synthetic test fixture",
            "latest_version": "1.0.0",
            "versions": [{
                "version": "1.0.0",
                "manifest_path": "manifests/sample-series/1.0.0.json",
            }],
        }],
    }
    manifest = {
        "manifest_version": 1,
        "dataset_id": "sample-series",
        "dataset_version": "1.0.0",
        "files": {
            "cleaned": {
                "path": "datasets/cleaned/sample-series/1.0.0/data.csv",
                "sha256": digest,
                "size_bytes": len(csv_bytes),
                "format": "csv",
            }
        },
    }
    contents = {
        "catalog/datasets.json": json.dumps(catalog).encode(),
        "manifests/sample-series/1.0.0.json": json.dumps(manifest).encode(),
        "datasets/cleaned/sample-series/1.0.0/data.csv": csv_bytes,
    }

    def handler(request):
        assert request.headers["Authorization"] == "Bearer test-token"
        path = request.url.path.split("/contents/", 1)[-1]
        body = contents[path]
        return httpx.Response(200, json={
            "encoding": "base64",
            "content": base64.b64encode(body).decode(),
            "download_url": None,
        })

    transport = httpx.MockTransport(handler)
    with GitHubDatasetClient(token="test-token", transport=transport) as client:
        assert client.list_versions("sample-series")[0]["version"] == "1.0.0"
        downloaded = client.download_dataset(
            "sample-series", "1.0.0", "cleaned", tmp_path
        )
        assert downloaded.read_bytes() == csv_bytes
        frame = client.load_dataframe("sample-series", "1.0.0", destination=tmp_path)
        assert frame["value"].tolist() == [12, 15]


def test_client_requires_token(monkeypatch):
    monkeypatch.delenv("DATAVAULT_DATASET_GITHUB_TOKEN", raising=False)
    with pytest.raises(ValueError, match="read-only GitHub token"):
        GitHubDatasetClient()


def test_download_rejects_checksum_mismatch(tmp_path):
    catalog = {
        "catalog_version": 1,
        "datasets": [{
            "dataset_id": "demo",
            "latest_version": "1.0.0",
            "versions": [{"version": "1.0.0", "manifest_path": "manifests/demo/1.0.0.json"}],
        }],
    }
    manifest = {
        "dataset_id": "demo",
        "dataset_version": "1.0.0",
        "files": {"cleaned": {
            "path": "datasets/cleaned/demo/1.0.0/data.csv",
            "sha256": "0" * 64,
            "size_bytes": 3,
            "format": "csv",
        }},
    }
    contents = {
        "catalog/datasets.json": json.dumps(catalog).encode(),
        "manifests/demo/1.0.0.json": json.dumps(manifest).encode(),
        "datasets/cleaned/demo/1.0.0/data.csv": b"a,b\n",
    }

    def handler(request):
        path = request.url.path.split("/contents/", 1)[-1]
        return httpx.Response(200, json={
            "encoding": "base64",
            "content": base64.b64encode(contents[path]).decode(),
        })

    with GitHubDatasetClient(
        token="test-token", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(ValueError, match="SHA-256 verification failed"):
            client.download_dataset("demo", destination=tmp_path)


def test_rejects_untrusted_download_url_without_forwarding_token():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={
            "encoding": "none",
            "content": "",
            "download_url": "https://attacker.example/steal",
        })

    with GitHubDatasetClient(
        token="test-token", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(ValueError, match="unexpected download URL"):
            client._read_repository_file("datasets/cleaned/demo/1.0.0/data.csv")

    # Only the GitHub API request is made; the token is never sent to the URL
    # returned in the untrusted API payload.
    assert len(requests) == 1
    assert requests[0].url.host == "api.github.com"
