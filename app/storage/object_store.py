from pathlib import Path
from urllib.parse import urlparse
import boto3
from botocore.config import Config
from app.core.config import settings

def _client():
    configured = all([settings.r2_endpoint_url, settings.r2_access_key_id, settings.r2_secret_access_key, settings.r2_bucket])
    if not configured:
        if settings.database_url:
            raise RuntimeError("Hosted Postgres is configured but R2 is incomplete. Configure all DATAVAULT_R2_* settings.")
        return None
    return boto3.client("s3", endpoint_url=settings.r2_endpoint_url,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key, region_name="auto",
        config=Config(signature_version="s3v4", retries={"max_attempts": 3}))

def store_file(path: Path, key: str) -> str:
    client = _client()
    if client is None:
        return str(path)
    client.upload_file(str(path), settings.r2_bucket, key)
    return f"s3://{settings.r2_bucket}/{key}"

def materialize_file(location: str, destination: Path) -> Path:
    if not location.startswith("s3://"):
        return Path(location)
    parsed = urlparse(location)
    client = _client()
    destination.parent.mkdir(parents=True, exist_ok=True)
    client.download_file(parsed.netloc, parsed.path.lstrip("/"), str(destination))
    return destination
