"""
Private object storage for evidence, uploads and documents.

Nothing here is ever served from a public path. The API hands out signed links that expire
(`signed_url`), which also lets <img> and <video> load media without an auth header.
"""
import logging
import mimetypes
import time
import uuid
from pathlib import Path

import jwt
from fastapi import HTTPException

from backend.app.core.config import settings

logger = logging.getLogger("safesite.storage")

LOCAL_ROOT = Path(settings.UPLOAD_PATH) / "private"
_supabase = None


def _bucket():
    global _supabase
    if _supabase is None:
        from supabase import create_client
        client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        try:
            client.storage.get_bucket(settings.SUPABASE_PRIVATE_BUCKET)
        except Exception:  # noqa: BLE001
            client.storage.create_bucket(settings.SUPABASE_PRIVATE_BUCKET, options={"public": False})
        _supabase = client
    return _supabase.storage.from_(settings.SUPABASE_PRIVATE_BUCKET)


def new_key(project_id: int, folder: str, extension: str) -> str:
    return f"projects/{project_id}/{folder}/{uuid.uuid4().hex}.{extension.lstrip('.').lower()}"


def local_path(key: str) -> Path:
    root = LOCAL_ROOT
    if key.startswith("legacy/"):  # documents uploaded before private storage existed
        root, key = Path(settings.UPLOAD_PATH) / "documents", key[len("legacy/"):]
    path = (root / key).resolve()
    if not path.is_relative_to(root.resolve()):
        raise HTTPException(404, "File not found.")
    return path


def save(key: str, data: bytes) -> str:
    if settings.STORAGE_PROVIDER == "supabase":
        content_type = mimetypes.guess_type(key)[0] or "application/octet-stream"
        _bucket().upload(path=key, file=data, file_options={"content-type": content_type, "upsert": "true"})
    else:
        path = local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return key


def save_file(key: str, source: Path) -> str:
    if settings.STORAGE_PROVIDER == "supabase":
        content_type = mimetypes.guess_type(key)[0] or "application/octet-stream"
        with source.open("rb") as stream:  # a long video must not be read into memory
            _bucket().upload(path=key, file=stream, file_options={"content-type": content_type, "upsert": "true"})
        return key
    path = local_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    source.replace(path)
    return key


def read(key: str) -> bytes:
    if settings.STORAGE_PROVIDER == "supabase":
        return _bucket().download(key)
    path = local_path(key)
    if not path.is_file():
        raise FileNotFoundError(key)
    return path.read_bytes()


def download(key: str, target: Path) -> Path:
    """Streams a stored file to disk and returns where it is. Local files are used in place."""
    if settings.STORAGE_PROVIDER != "supabase":
        return local_path(key)
    import httpx
    with httpx.stream("GET", remote_url(key), timeout=60, follow_redirects=True) as r:
        r.raise_for_status()
        with target.open("wb") as out:
            for chunk in r.iter_bytes(1024 * 1024):
                out.write(chunk)
    return target


def remote_url(key: str, options: dict | None = None) -> str:
    signed = _bucket().create_signed_url(key, 900, options or {})
    return signed.get("signedURL") or signed["signedUrl"]


def delete(key: str | None) -> None:
    if not key:
        return
    try:
        if settings.STORAGE_PROVIDER == "supabase":
            _bucket().remove([key])
        else:
            local_path(key).unlink(missing_ok=True)
    except Exception as e:  # noqa: BLE001
        logger.error("Could not delete stored file: %s", e.__class__.__name__)


def signed_url(key: str | None, ttl: int = 3600, filename: str | None = None) -> str | None:
    """Relative API path valid for `ttl` to 2*`ttl` seconds (rounded so browsers can cache it)."""
    if not key:
        return None
    expires = (int(time.time()) // ttl + 2) * ttl
    claims = {"k": key, "exp": expires, "aud": "media"}
    if filename:
        claims["fn"] = filename
    return f"/api/media/{jwt.encode(claims, settings.SECRET_KEY, algorithm='HS256')}"


def verify_token(token: str) -> tuple[str, str | None]:
    try:
        claims = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"], audience="media")
    except jwt.PyJWTError:
        raise HTTPException(403, "This link has expired. Reload the page to get a new one.")
    return claims["k"], claims.get("fn")
