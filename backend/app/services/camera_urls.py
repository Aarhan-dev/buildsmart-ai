"""Validation, encryption and redaction of CCTV stream addresses."""
import base64
import hashlib
import ipaddress
import socket
from urllib.parse import quote, urlsplit, urlunsplit

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from backend.app.core.config import settings

SCHEMES = {"rtsp": {"rtsp", "rtsps"}, "http": {"http", "https"}}


def _fernet() -> Fernet:
    secret = settings.CAMERA_CREDENTIALS_KEY or f"camera-credentials:{settings.SECRET_KEY}"
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest()))


def encrypt(url: str) -> str:
    return _fernet().encrypt(url.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise ValueError("Stored camera credentials cannot be decrypted. Enter the stream address again.")


def build(source_type: str, url: str, username: str | None, password: str | None) -> tuple[str, str]:
    """Returns (full url including credentials, displayable host)."""
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in SCHEMES[source_type] or not parts.hostname:
        expected = " or ".join(f"{s}://" for s in sorted(SCHEMES[source_type]))
        raise HTTPException(422, f"Enter a full stream address starting with {expected}")
    try:
        port = parts.port
    except ValueError:
        raise HTTPException(422, "The port in the stream address is not valid.")
    user = username or parts.username
    pwd = password or parts.password
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    netloc = host + (f":{port}" if port else "")
    if user:
        # Credentials typed into the URL may already be percent-encoded; form fields are raw.
        u = quote(username, safe="") if username else parts.username
        p = quote(password, safe="") if password else (pwd or "")
        netloc = f"{u}:{p}@{netloc}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, "")), host + (f":{port}" if port else "")


def check_host(url: str) -> None:
    """Refuse addresses that would let a user reach the server's own network (SSRF)."""
    parts = urlsplit(url)
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or 554, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError("The camera's host name could not be found.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise ValueError("This camera address is not allowed.")
        if (ip.is_private or ip.is_loopback) and not settings.ALLOW_PRIVATE_CAMERA_HOSTS:
            raise ValueError(
                "This is a private network address. The server can only reach it when SafeSite 360 "
                "runs on the site network (see CAMERA_INTEGRATION.md).")
