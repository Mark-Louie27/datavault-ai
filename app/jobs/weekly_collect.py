"""Weekly GitHub Actions collector. Sources are supplied as JSON in DATAVAULT_SOURCES_JSON."""
import asyncio
import json
import os
import sys
from app.core.config import settings
from app.connectors.http_json import fetch_json_endpoint
from app.services.ingestion import ingest_bytes


async def collect_all() -> int:
    if not settings.database_url:
        raise SystemExit("DATAVAULT_DATABASE_URL is required for scheduled durable collection.")
    if not settings.object_storage_configured:
        raise SystemExit("Configure DATAVAULT_STORAGE_* (or legacy DATAVAULT_R2_*) for durable file storage.")

    try:
        sources = json.loads(os.environ.get("DATAVAULT_SOURCES_JSON", "[]"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"DATAVAULT_SOURCES_JSON is invalid JSON: {exc}") from exc
    if not isinstance(sources, list):
        raise SystemExit("DATAVAULT_SOURCES_JSON must be a JSON array.")
    if not sources:
        raise SystemExit("No sources configured. Refusing a green run that collected no data.")

    failures = 0
    for source in sources:
        if not isinstance(source, dict):
            failures += 1
            print("FAILED invalid source entry: expected an object")
            continue
        name = str(source.get("name", "unnamed-source"))
        url = source.get("url")
        if not isinstance(url, str) or not url:
            failures += 1
            print(f"FAILED {name}: missing URL")
            continue
        try:
            payload = await fetch_json_endpoint(url)
            result = await ingest_bytes(payload, f"{name}.json", url)
            dataset = result["dataset"]
            print(
                f"OK {name}: dataset_id={dataset['dataset_id']} "
                f"sha256={dataset['content_sha256']} raw={dataset['raw_path']}"
            )
        except Exception as exc:
            failures += 1
            print(f"FAILED {name}: {type(exc).__name__}: {exc}")
    print(f"COLLECTION SUMMARY: total={len(sources)} failed={failures} succeeded={len(sources)-failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(collect_all()))
