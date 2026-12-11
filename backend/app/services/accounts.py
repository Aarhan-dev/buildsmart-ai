"""
Ties a SafeSite 360 account to its Firebase account.

Only this file makes that tie. A Firebase account the server did not create is never adopted, whatever
address it carries: anyone could have made one for someone else's address and be waiting for it.
The password hash here is kept up to date, so AUTH_PROVIDER can go back to local at any time.
"""
import hashlib
import logging
import secrets
from datetime import timedelta

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import get_password_hash, verify_password
from backend.app.models.identity import MailLink, UserIdentity
from backend.app.models.models import User
from backend.app.models.safety import UserSecurity
from backend.app.services import firebase_auth as firebase
from backend.app.services.audit import audit
from backend.app.services.otp_service import utcnow

logger = logging.getLogger("buildsmart.accounts")


def revoke_tokens(db: Session, user_id: int) -> None:
    row = db.get(UserSecurity, user_id)
    if row:
        row.tokens_valid_from = utcnow()
    else:
        db.add(UserSecurity(user_id=user_id, tokens_valid_from=utcnow()))
    db.flush()


def link(db: Session, user: User, password: str | None = None) -> UserIdentity:
    """The account's Firebase account, made now if there is none. Without a password it gets one nobody knows, until a reset."""
    identity = db.get(UserIdentity, user.id)
    if identity:
        return identity
    db.query(User.id).filter(User.id == user.id).with_for_update().first()  # two requests at once must not make two accounts
    if identity := db.query(UserIdentity).filter(UserIdentity.user_id == user.id).first():
        return identity
    stranger = firebase.find(user.email)
    if stranger:
        owner = db.query(UserIdentity).filter(UserIdentity.uid == stranger).first()
        if owner:
            raise firebase.FirebaseError("ADDRESS_LINKED_ELSEWHERE", "setup")
        firebase.delete(stranger)
        logger.warning("Removed a Firebase account that this server did not create and that carried the address of user %s", user.id)
    uid = firebase.create(user.email, password or secrets.token_urlsafe(32), user.full_name, bool(user.is_verified))
    identity = UserIdentity(user_id=user.id, provider="firebase", uid=uid, password_stale=not password)
    db.add(identity)
    audit(db, user, "Account linked", "Account", None, "Sign-in is now checked by Firebase")
    db.commit()  # at once: the account exists at Firebase now, whatever happens to the rest of the request
    return identity


def _made_again(db: Session, user: User, lost: str, password: str | None = None) -> UserIdentity:
    """
    Someone deleted the Firebase account, for example in Firebase's console. Our account is still here, so it gets a
    new one. Without a password nobody can use it before a reset: the hash here may be older than the password that was
    valid at Firebase. A person is kept out by suspending them here, or by disabling them at Firebase.
    """
    db.query(User.id).filter(User.id == user.id).with_for_update().first()
    identity = db.query(UserIdentity).filter(UserIdentity.user_id == user.id).populate_existing().first()
    if identity and identity.uid != lost:
        return identity  # another request was faster
    if identity:
        db.delete(identity)
        forget_links(db, user.id)  # they belong to the lost account
        db.flush()
    logger.warning("The Firebase account of user %s no longer exists. Making a new one.", user.id)
    identity = link(db, user, password)
    if not password and user.is_verified:
        identity.password_stale = False  # do not hand the old password over at the next sign-in
        db.commit()
    return identity


# ---------------------------------------------------------------- the way back from Firebase's page
LINK_LIFE = timedelta(days=3)
LOOK_EVERY = timedelta(minutes=1)


def _print(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def way_back(db: Session, user: User, kind: str) -> str:
    """The address for the "Continue" button of one email."""
    uid = link(db, user).uid
    try:
        mark = firebase.look(uid)[1]
    except firebase.FirebaseError as e:
        if e.code != "USER_NOT_FOUND":
            raise
        mark = firebase.look(_made_again(db, user, uid).uid)[1]
    secret = secrets.token_urlsafe(32)
    db.query(MailLink).filter(MailLink.expires_at < utcnow()).delete()
    db.add(MailLink(fingerprint=_print(secret), user_id=user.id, kind=kind, password_mark=mark, expires_at=utcnow() + LINK_LIFE))
    db.commit()
    return f"{settings.APP_URL.rstrip('/')}/?mail={secret}"


def came_back(db: Session, secret: str) -> tuple[MailLink, User] | tuple[None, None]:
    found = (db.query(MailLink, User).join(User, User.id == MailLink.user_id)
             .filter(MailLink.fingerprint == _print(secret), MailLink.expires_at > utcnow(), User.is_active.is_(True)).first())
    return tuple(found) if found else (None, None)


def forget_links(db: Session, user_id: int, kind: str | None = None) -> None:
    links = db.query(MailLink).filter(MailLink.user_id == user_id)
    (links.filter(MailLink.kind == kind) if kind else links).delete()


def _open_resets(db: Session, user_id: int):
    return db.query(MailLink).filter(MailLink.user_id == user_id, MailLink.kind == "reset", MailLink.expires_at > utcnow())


def _changed_by_link(db: Session, identity: UserIdentity) -> bool:
    """Whether the password was changed on Firebase's page since one of the open reset emails went out."""
    marks = [m.password_mark for m in _open_resets(db, identity.user_id)]
    return bool(marks) and any(m != firebase.look(identity.uid)[1] for m in set(marks))


def changed_here(db: Session, identity: UserIdentity) -> None:
    """We changed the password ourselves: move the mark along, so that it is not taken for a reset."""
    if _open_resets(db, identity.user_id).count():
        _open_resets(db, identity.user_id).update({"password_mark": firebase.look(identity.uid)[1]})


def ended_by_reset(db: Session, user_id: int) -> bool:
    """
    Firebase's page does not tell us that a password was changed. While a reset email is open, ask once a minute, so
    that other sessions end even if the person closes the page without pressing Continue.
    """
    now = utcnow()
    if not _open_resets(db, user_id).filter((MailLink.checked_at.is_(None)) | (MailLink.checked_at < now - LOOK_EVERY)).count():
        return False
    _open_resets(db, user_id).update({"checked_at": now})
    db.commit()
    identity = db.get(UserIdentity, user_id)
    try:
        if not identity or not _changed_by_link(db, identity):
            return False
    except firebase.FirebaseError as e:
        logger.error("Could not ask Firebase about a password reset: %s", e.code)
        return False
    revoke_tokens(db, user_id)
    db.commit()
    return True


def finish_reset(db: Session, user: User, password: str) -> str | None:
    """After a new password was chosen on Firebase's page. Returns what is wrong, if anything. The caller commits."""
    identity = db.get(UserIdentity, user.id)
    if not identity or not _changed_by_link(db, identity):
        return "The password has not been changed yet. Open the link in the email and choose a new one first."
    claims = firebase.check_password(user.email, password)
    if not claims or claims["uid"] != identity.uid:
        return "This is not the new password. Please try again."
    _adopt(db, user, identity, password)
    forget_links(db, user.id, "reset")
    return None


def _adopt(db: Session, user: User, identity: UserIdentity, password: str) -> None:
    identity.password_stale = False
    user.password_hash = get_password_hash(password)
    revoke_tokens(db, user.id)


def sign_in(db: Session, email: str, password: str) -> User | None:
    """The account if address and password are right. The caller checks whether it is active and confirmed."""
    user = db.query(User).filter(User.email == email).first()
    known_here = bool(user) and verify_password(password, user.password_hash)
    identity = db.get(UserIdentity, user.id) if user else None
    if known_here and not identity:
        identity = link(db, user, password)  # first sign-in since the change: the old hash has just proven the password
    elif known_here and identity.password_stale:
        try:
            firebase.change(identity.uid, password=password)
        except firebase.FirebaseError as e:
            if e.code != "USER_NOT_FOUND":
                raise
            identity = _made_again(db, user, identity.uid, password)  # the password here is the newest one
        identity.password_stale = False
        changed_here(db, identity)
        db.commit()
    claims = firebase.check_password(email, password)  # also asked for unknown addresses, so the time taken tells nothing
    if not claims or not identity or claims["uid"] != identity.uid:
        return None
    if identity.password_stale and not _changed_by_link(db, identity):
        return None  # Firebase accepted a password that was replaced here in the meantime
    if not known_here:
        # Changed on a page of Firebase's own: sessions from before that must end here too.
        _adopt(db, user, identity, password)
        if user.is_verified:
            forget_links(db, user.id, "reset")  # otherwise the Continue button of that email can still confirm the address
        db.commit()
    if user.is_verified and not claims.get("email_verified"):
        firebase.change(identity.uid, email_verified=True)  # confirmed here earlier; Firebase only mirrors it
    return user


def set_password(db: Session, user: User, password: str) -> None:
    """Ends every session. The caller commits."""
    identity = db.get(UserIdentity, user.id)
    if identity and firebase.enabled():
        firebase.change(identity.uid, password=password)
        identity.password_stale = False
        changed_here(db, identity)
    elif identity:
        identity.password_stale = True
        forget_links(db, user.id, "reset")
    user.password_hash = get_password_hash(password)
    revoke_tokens(db, user.id)
