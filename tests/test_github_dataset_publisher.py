import base64
import json
from pathlib import Path

import httpx
import pytest

from datavault.github_dataset_publisher import GitHubDatasetPublisher


def test_publisher_requires_separate_write_token(monkeypatch):
    monkeypatch.delenv("DATAVAULT_DATASET_GITHUB_WRITE_TOKEN", raising=False)
    with pytest.raises(ValueError, match="write-scoped"):
        GitHubDatasetPublisher()


def test_publisher_rejects_invalid_or_immutable_version(tmp_path):
    source = tmp_path / "clean.csv"
    source.write_text("x\n1\n", encoding="utf-8")
    publisher = GitHubDatasetPublisher(token="write-token", transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    try:
        with pytest.raises(ValueError, match="kebab-case"):
            publisher.publish(
                dataset_id="../bad", version="1.0.0", name="Bad", description="Bad",
                source_description="fixture", artifacts={"cleaned": source},
            )
    finally:
        publisher.close()


def test_publisher_builds_manifest_catalog_and_single_commit(tmp_path):
    source = tmp_path / "clean.csv"
    source.write_text("value\n7\n9\n", encoding="utf-8")
    calls = []
    catalog = {"catalog_version": 1, "repository": "Mark-Louie27/datavault-datasets", "datasets": []}

    def handler(request):
        calls.append((request.method, request.url.path))
        if request.method == "GET" and "/contents/catalog/datasets.json" in request.url.path:
            return httpx.Response(200, json={
                "encoding": "base64",
                "content": base64.b64encode(json.dumps(catalog).encode()).decode(),
            })
        if request.method == "GET" and request.url.path.endswith("/git/ref/heads/main"):
            return httpx.Response(200, json={"object": {"sha": "parent"}})
        if request.method == "GET" and request.url.path.endswith("/git/commits/parent"):
            return httpx.Response(200, json={"tree": {"sha": "base-tree"}})
        if request.method == "POST" and request.url.path.endswith("/git/blobs"):
            return httpx.Response(201, json={"sha": f"blob-{len(calls)}"})
        if request.method == "POST" and request.url.path.endswith("/git/trees"):
            payload = json.loads(request.content)
            assert any(item["path"].startswith("datasets/cleaned/demo/1.0.0/") for item in payload["tree"])
            return httpx.Response(201, json={"sha": "tree"})
        if request.method == "POST" and request.url.path.endswith("/git/commits"):
            payload = json.loads(request.content)
            assert payload["parents"] == ["parent"]
            return httpx.Response(201, json={"sha": "new-commit"})
        if request.method == "PATCH" and request.url.path.endswith("/git/refs/heads/main"):
            assert json.loads(request.content) == {"sha": "new-commit", "force": False}
            return httpx.Response(200, json={"ref": "refs/heads/main"})
        return httpx.Response(404)

    with GitHubDatasetPublisher(token="write-token", transport=httpx.MockTransport(handler)) as publisher:
        result = publisher.publish(
            dataset_id="demo", version="1.0.0", name="Demo", description="Demo dataset",
            source_description="Synthetic fixture", artifacts={"cleaned": source},
        )
    assert result["commit_sha"] == "new-commit"
    assert result["files"]["cleaned"]["row_count"] == 2
    assert result["files"]["cleaned"]["sha256"]
    assert sum(1 for method, path in calls if method == "POST" and path.endswith("/git/commits")) == 1
