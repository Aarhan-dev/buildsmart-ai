from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime

from backend.app.core.database import Base


class EmailVerification(Base):
    """
    One pending signup verification per email address.

    The OTP itself is never stored: only an HMAC-SHA256 of (email, code) keyed
    with SECRET_KEY, so a database leak does not reveal usable codes.
    Persisting this in the database (instead of process memory) means codes
    survive Render restarts / cold starts and work across multiple workers.
    """

    __tablename__ = "email_verifications"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    otp_hash = Column(String(128), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    attempts_left = Column(Integer, nullable=False, default=0)
    last_sent_at = Column(DateTime, nullable=True)
    # Rolling one-hour send window per email
    send_window_start = Column(DateTime, nullable=True)
    send_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
