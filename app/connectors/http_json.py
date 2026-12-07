from urllib.parse import urlparse
import httpx
from fastapi import HTTPException
from app.core.config import settings


async def fetch_json_endpoint(url: str) -> bytes:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Only HTTPS source URLs are accepted.")
    if parsed.hostname.lower() not in settings.allowed_hosts:
        raise HTTPException(status_code=403, detail="Source hostname is not allowlisted. Configure DATAVAULT_ALLOWED_SOURCE_HOSTS.")
    if parsed.username or parsed.password:
        raise HTTPException(status_code=400, detail="Credentials in source URLs are not allowed.")
    try:
        async with httpx.AsyncClient(timeout=settings.http_timeout_seconds, follow_redirects=False, headers={"Accept":"application/json", "User-Agent":"DATAVAULT/0.2"}) as client:
            response = await client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Source request failed: {exc}") from exc
    if len(response.content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Remote response exceeds configured size limit.")
    if "json" not in response.headers.get("content-type", "").lower():
        raise HTTPException(status_code=415, detail="Remote source did not return a JSON content type.")
    return response.content
