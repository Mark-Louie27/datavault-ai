from pathlib import Path
from urllib.parse import urlparse
import hashlib
import boto3
from botocore.config import Config
from app.core.config import settings


def _client():
    storage = settings.object_storage
    if not settings.object_storage_configured:
        if settings.database_url:
            raise RuntimeError(
                "Hosted Postgres is configured but object storage is incomplete. "
                "Configure DATAVAULT_STORAGE_ENDPOINT_URL, ACCESS_KEY_ID, "
                "SECRET_ACCESS_KEY and BUCKET."
            )
        return None
    return boto3.client(
        "s3",
        endpoint_url=storage["endpoint_url"],
        aws_access_key_id=storage["access_key_id"],
        aws_secret_access_key=storage["secret_access_key"],
        region_name=storage["region"],
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}, retries={"max_attempts": 4, "mode": "standard"}),
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def store_file(path: Path, key: str) -> str:
    client = _client()
    if client is None:
        return str(path)

    storage = settings.object_storage
    digest = _sha256(path)
    size = path.stat().st_size
    client.upload_file(
        str(path), storage["bucket"], key,
        ExtraArgs={"Metadata": {"sha256": digest}},
    )

    # Do not report success until the remote object is visible and its metadata/size match.
    head = client.head_object(Bucket=storage["bucket"], Key=key)
    remote_hash = head.get("Metadata", {}).get("sha256")
    if head.get("ContentLength") != size or remote_hash != digest:
        raise RuntimeError(f"Object verification failed after upload: {key}")
    return f"s3://{storage['bucket']}/{key}"


def materialize_file(location: str, destination: Path) -> Path:
    if not location.startswith("s3://"):
        return Path(location)
    parsed = urlparse(location)
    client = _client()
    if client is None:
        raise RuntimeError("Object storage is not configured; cannot restore remote object.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    client.download_file(parsed.netloc, parsed.path.lstrip("/"), str(destination))
    return destination
