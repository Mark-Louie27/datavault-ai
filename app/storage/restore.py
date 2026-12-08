from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import boto3
from botocore.config import Config
from app.core.config import settings
from app.storage.registry import restore_registry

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

def _download_verified(client, bucket: str, entry: dict, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    client.download_file(bucket, entry["key"], str(destination))
    if destination.stat().st_size != entry["size"] or _sha256(destination) != entry["sha256"]:
        raise RuntimeError(f"Backup checksum verification failed: {entry['key']}")

def restore_backup(manifest_key: str, db_path: Path) -> dict:
    if not settings.backup_storage_configured or not settings.object_storage_configured:
        raise RuntimeError("Both backup and primary object storage must be configured before restore.")
    backup_cfg, primary_cfg = settings.backup_storage, settings.object_storage
    backup, primary = _client(backup_cfg), _client(primary_cfg)
    with TemporaryDirectory(prefix="datavault-restore-") as temp:
        root = Path(temp)
        manifest_file = root / "backup-manifest.json"
        backup.download_file(backup_cfg["bucket"], manifest_key, str(manifest_file))
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 1:
            raise ValueError("Unsupported backup manifest schema version.")
        registry_file = root / "registry.json"
        _download_verified(backup, backup_cfg["bucket"], manifest["registry"], registry_file)
        registry = json.loads(registry_file.read_text(encoding="utf-8"))
        restored_objects = 0
        for item in manifest.get("objects", []):
            source_key, original_key = item["key"], item["source_key"]
            local = root / "restore" / hashlib.sha256(original_key.encode("utf-8")).hexdigest()
            _download_verified(backup, backup_cfg["bucket"], item, local)
            primary.upload_file(str(local), primary_cfg["bucket"], original_key,
                                ExtraArgs={"Metadata": {"sha256": item["sha256"]}})
            head = primary.head_object(Bucket=primary_cfg["bucket"], Key=original_key)
            if head.get("ContentLength") != item["size"] or head.get("Metadata", {}).get("sha256") != item["sha256"]:
                raise RuntimeError(f"Restored object verification failed: {original_key}")
            restored_objects += 1
        registry_result = restore_registry(db_path, registry)
    return {"restored_objects": restored_objects, **registry_result, "backup_id": manifest["backup_id"]}
