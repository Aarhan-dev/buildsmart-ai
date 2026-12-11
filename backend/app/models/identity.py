"""How an account signs in when that is not handled here, and which sessions were ended."""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, Integer, String

from backend.app.core.database import Base


class UserIdentity(Base):
    """One SafeSite 360 account is one Firebase account. Roles and projects stay tied to users.id."""
    __tablename__ = "user_identities"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    provider = Column(String(20), nullable=False, default="firebase")
    uid = Column(String(128), nullable=False, unique=True, index=True)
    password_stale = Column(Boolean, nullable=False, default=False)  # the newest password is the one here; Firebase gets it at the next sign-in
    linked_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class MailLink(Base):
    """
    The way back from Firebase's own page. Its "Continue" button opens our site with a secret that only the email
    contained, which shows that the person in front of us could read it. Kept as a fingerprint.
    """
    __tablename__ = "mail_links"
    fingerprint = Column(String(64), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(10), nullable=False)  # confirm or reset
    password_mark = Column(BigInteger, nullable=False, default=0)  # Firebase moves this mark when the password changes
    checked_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False, index=True)


class EndedSession(Base):
    """Signed-out tokens, as a fingerprint, until they would have expired anyway."""
    __tablename__ = "ended_sessions"
    fingerprint = Column(String(64), primary_key=True)
    expires_at = Column(DateTime, nullable=False, index=True)
