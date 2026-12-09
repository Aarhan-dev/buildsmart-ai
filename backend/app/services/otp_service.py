"""
Signup OTP primitives: secure generation, keyed hashing and a small per-IP limiter.
"""

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from backend.app.core.config import settings

OTP_LENGTH = 6


def utcnow() -> datetime:
    # Naive UTC, matching the existing DateTime columns.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def generate_otp() -> str:
    """Cryptographically secure, uniformly distributed 6-digit code (leading zeros allowed)."""
    return f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"


def hash_otp(email: str, code: str) -> str:
    """HMAC-SHA256 keyed with SECRET_KEY and bound to the email address."""
    msg = f"signup-otp:{email.lower()}:{code}".encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def otp_matches(email: str, code: str, stored_hash: str | None) -> bool:
    if not stored_hash:
        return False
    return hmac.compare_digest(hash_otp(email, code), stored_hash)


class SlidingWindowLimiter:
    """
    In-process limiter. It is a secondary guard only (per-email limits live in the
    database); with several workers each worker keeps its own counts.
    """

    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str) -> bool:
        """Record a hit. Returns False if the key is over its limit."""
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            if len(self._hits) > 10000:  # bound memory
                for k in [k for k, v in self._hits.items() if not v][:5000]:
                    self._hits.pop(k, None)
            return True


ip_send_limiter = SlidingWindowLimiter(settings.OTP_MAX_SENDS_PER_IP_PER_HOUR, 3600)
ip_verify_limiter = SlidingWindowLimiter(60, 3600)
