from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import boto3
from botocore.config import Config
from app.core.config import settings
from app.storage.registry import export_registry

def _client(config: dict):
    return boto3.client("s3", endpoint_url=config["endpoint_url"],
        aws_access_key_id=config["access_key_id"], aws_secret_access_key=config["secret_access_key"],
        region_name=config["region"],
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                      retries={"max_attempts": 4, "mode": "standard"}))

def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def _put_verified(client, bucket: str, key: str, path: Path, digest: str) -> dict:
    size = path.stat().st_size
    client.upload_file(str(path), bucket, key, ExtraArgs={"Metadata": {"sha256": digest}})
    head = client.head_object(Bucket=bucket, Key=key)
    if head.get("ContentLength") != size or head.get("Metadata", {}).get("sha256") != digest:
        raise RuntimeError(f"Backup verification failed for {key}")
    return {"key": key, "size": size, "sha256": digest}

def create_backup(db_path: Path) -> dict:
    if not settings.object_storage_configured:
        raise RuntimeError("Primary object storage must be configured before backup.")
    if not settings.backup_storage_configured:
        raise RuntimeError("Configure DATAVAULT_BACKUP_STORAGE_* values for an independent backup target.")
    source_cfg, target_cfg = settings.object_storage, settings.backup_storage
    if source_cfg["endpoint_url"] == target_cfg["endpoint_url"] and source_cfg["bucket"] == target_cfg["bucket"]:
        raise RuntimeError("Backup destination must be a different bucket or provider from primary storage.")
    source, target = _client(source_cfg), _client(target_cfg)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = f"datavault-backups/{run_id}"
    objects = []
    with TemporaryDirectory(prefix="datavault-backup-") as temp:
        root = Path(temp)
        registry_file = root / "registry.json"
        registry_file.write_text(json.dumps(export_registry(db_path), indent=2, default=str), encoding="utf-8")
        registry_digest = _sha256(registry_file)
        registry_entry = _put_verified(target, target_cfg["bucket"], f"{prefix}/metadata/registry.json", registry_file, registry_digest)

        paginator = source.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=source_cfg["bucket"]):
            for item in page.get("Contents", []):
                key = item["Key"]
                if key.startswith("datavault-backups/"):
                    continue
                local = root / "objects" / hashlib.sha256(key.encode("utf-8")).hexdigest()
                local.parent.mkdir(parents=True, exist_ok=True)
                source.download_file(source_cfg["bucket"], key, str(local))
                digest = _sha256(local)
                target_key = f"{prefix}/objects/{key}"
                verified = _put_verified(target, target_cfg["bucket"], target_key, local, digest)
                objects.append({**verified, "source_key": key})

        manifest = {
            "schema_version": 1, "backup_id": run_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source_bucket": source_cfg["bucket"], "backup_bucket": target_cfg["bucket"],
            "registry": registry_entry, "object_count": len(objects), "objects": objects,
        }
        manifest_file = root / "backup-manifest.json"
        manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        manifest_key = f"{prefix}/backup-manifest.json"
        _put_verified(target, target_cfg["bucket"], manifest_key, manifest_file, _sha256(manifest_file))
    return {"backup_id": run_id, "manifest_key": manifest_key, "object_count": len(objects),
            "verified_files": len(objects) + 2}
