"""Weekly GitHub Actions collector. Sources are supplied as JSON in DATAVAULT_SOURCES_JSON."""
import asyncio
import json
import os
import sys
from app.connectors.http_json import fetch_json_endpoint
from app.services.ingestion import ingest_bytes

async def collect_all() -> int:
    try:
        sources = json.loads(os.environ.get("DATAVAULT_SOURCES_JSON", "[]"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"DATAVAULT_SOURCES_JSON is invalid JSON: {exc}") from exc
    if not isinstance(sources, list):
        raise SystemExit("DATAVAULT_SOURCES_JSON must be a JSON array.")
    if not sources:
        print("No sources configured; nothing to collect.")
        return 0
    failures = 0
    for source in sources:
        name = str(source.get("name", "unnamed-source"))
        url = source.get("url")
        if not isinstance(url, str) or not url:
            print(f"SKIP {name}: missing URL")
            failures += 1
            continue
        try:
            payload = await fetch_json_endpoint(url)
            result = await ingest_bytes(payload, f"{name}.json", url)
            print(f"OK {name}: dataset_id={result['dataset']['dataset_id']}")
        except Exception as exc:
            failures += 1
            print(f"FAILED {name}: {type(exc).__name__}: {exc}")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(asyncio.run(collect_all()))
