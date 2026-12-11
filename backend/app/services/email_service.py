"""
Transactional email delivery for SafeSite 360.

Providers (EMAIL_PROVIDER):
  brevo   - HTTPS API (https://api.brevo.com). Works on hosts that block SMTP ports
            (Render free tier blocks outbound 25/465/587). Free tier: 300 emails/day,
            sender can be a single verified address such as a Gmail account, and anyone can
            be reached without a domain. Brevo then replaces the visible sender address.
  resend  - HTTPS API (https://api.resend.com). With Resend's testing sender
            (onboarding@resend.dev) it only delivers to the address of the Resend account.
            Anyone else needs a domain verified at Resend and EMAIL_FROM_ADDRESS on that domain.
  smtp    - Any SMTP server, e.g. Gmail with an App Password (smtp.gmail.com:587).
  console - Development only. Writes the message to the server log. Refused when
            APP_ENV=production.

No credentials are hardcoded; everything comes from environment variables.
"""

import json
import logging
import re
import smtplib
import ssl
import urllib.error
import urllib.request
from email.message import EmailMessage
from html import escape

import certifi

from backend.app.core.config import settings

logger = logging.getLogger("buildsmart.email")

HTTP_TIMEOUT_SECONDS = 15


USER_AGENT = "SafeSite360/1.0"  # Resend refuses requests without one, and blocks Python's default
TLS = ssl.create_default_context(cafile=certifi.where())  # some Python installs come without root certificates

TESTING_NOTICE = ("This site is still testing its email. For now, codes and invitations only reach the site owner's own test address, "
                  "so other people can't sign up yet.")
# What people are told. Provider messages stay in the server log: they can name the account owner's address.
PUBLIC = {
    "testing": "No email was sent. This site is still testing its email and can only write to the site owner's own test address for now.",
    "recipient": "No email was sent, because this address was refused. Please check it for typing mistakes.",
    "setup": "No email was sent, because this site's email isn't set up correctly. Please contact the site's administrator.",
    "limit": "No email was sent, because this site has reached its email limit. Please try again later.",
    "busy": "No email was sent, because the email service is busy. Please try again in a minute.",
    "unavailable": "We couldn't send the email right now. Please try again in a few minutes.",
}
# The last failure that affects every recipient. Cleared by the next message that goes out.
_fault: str | None = None


class EmailDeliveryError(Exception):
    """The provider did not accept a message. `reason` is a key of PUBLIC, str() is for the server log only."""

    def __init__(self, detail: str, reason: str = "unavailable"):
        detail = re.sub(r"[^\s@<>`'\"(]+@[^\s@<>`'\")]+", "[address]", detail)
        super().__init__(re.sub(r"\b(re_|xkeysib-)[\w-]+", "[key]", detail))
        self.reason = reason

    @property
    def public(self) -> str:
        return PUBLIC[self.reason]


KEY_FOR = {"brevo": "BREVO_API_KEY", "resend": "RESEND_API_KEY", "smtp": "SMTP_HOST"}


def missing_settings() -> list[str]:
    """Names (never values) of the environment variables email still needs."""
    provider = settings.EMAIL_PROVIDER
    if provider == "console" and not settings.is_production:
        return []
    if provider not in KEY_FOR:
        return ["EMAIL_PROVIDER (brevo, resend or smtp)"]
    return [name for name in (KEY_FOR[provider], "EMAIL_FROM_ADDRESS") if not getattr(settings, name)]


def email_is_configured() -> bool:
    return not missing_settings()


def using_testing_sender() -> bool:
    return settings.EMAIL_PROVIDER == "resend" and settings.EMAIL_FROM_ADDRESS.lower().endswith("@resend.dev")


def current_fault() -> str | None:
    """Why no email can go out at the moment, in words for the public. Says nothing about any address."""
    if not email_is_configured():
        return PUBLIC["setup"]
    return PUBLIC[_fault] if _fault else None


def _call(url: str, headers: dict, payload: dict | None, reason_for=lambda status, body: {401: "setup", 403: "setup", 429: "busy"}.get(status, "unavailable")) -> dict:
    if any(not v.isascii() or not v.isprintable() for v in headers.values()):
        # Python's own error would quote the whole header, key included.
        raise EmailDeliveryError("the API key contains a line break or another character that does not belong in a key", "setup")
    req = urllib.request.Request(
        url,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": USER_AGENT, **headers},
        method="GET" if payload is None else "POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS, context=TLS) as resp:
            if resp.status >= 300:
                raise EmailDeliveryError(f"provider returned HTTP {resp.status}")
            try:
                answer = json.loads(resp.read() or b"{}")
            except ValueError:
                answer = {}
            return answer if isinstance(answer, dict) else {}
    except urllib.error.HTTPError as e:
        # Body may describe the problem (e.g. unverified sender); it never contains the OTP.
        body = e.read()[:600].decode("utf-8", "replace")
        raise EmailDeliveryError(f"provider returned HTTP {e.code}: {body}", reason_for(e.code, body)) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise EmailDeliveryError(f"could not reach provider: {e}") from e


def _brevo_reason(status: int, body: str) -> str:
    """https://developers.brevo.com/docs/how-it-works: an error has a code and a message."""
    try:
        answer = json.loads(body)
        code, message = str(answer.get("code", "")).lower(), str(answer.get("message", "")).lower()
    except (ValueError, AttributeError):
        code, message = "", body.lower()
    if status == 402 or code in ("not_enough_credits", "insufficient credits"):
        return "limit"
    if status == 429:
        return "busy"
    if status in (401, 403) or "sender" in message:  # wrong key, blocked server address, account not approved, unverified sender
        return "setup"
    if status in (400, 422):
        return "recipient" if " to" in message else "setup"
    return "unavailable"


_brevo_sender_ok: str | None = None  # the address last found to be verified


def _check_brevo_sender() -> None:
    """Brevo can accept a message from an unverified sender and drop it later, which would look like a sent code."""
    global _brevo_sender_ok
    sender = settings.EMAIL_FROM_ADDRESS.lower()
    if _brevo_sender_ok == sender:
        return
    headers = {"api-key": settings.BREVO_API_KEY}
    senders = _call(f"{settings.BREVO_API_URL}/senders", headers, None, _brevo_reason).get("senders") or []
    if not any(str(s.get("email", "")).lower() == sender and s.get("active") for s in senders):
        domains = _call(f"{settings.BREVO_API_URL}/senders/domains", headers, None, _brevo_reason).get("domains") or []
        if not any(str(d.get("domain_name", "")).lower() == sender.rsplit("@", 1)[-1] and d.get("authenticated") for d in domains):
            raise EmailDeliveryError("EMAIL_FROM_ADDRESS is not a verified sender at Brevo (Settings, Senders)", "setup")
    _brevo_sender_ok = sender


def _send_brevo(to: str, subject: str, text: str, html: str) -> None:
    _check_brevo_sender()
    answer = _call(
        f"{settings.BREVO_API_URL}/smtp/email",
        {"api-key": settings.BREVO_API_KEY},
        {
            "sender": {"name": settings.EMAIL_FROM_NAME, "email": settings.EMAIL_FROM_ADDRESS},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": text,
            "htmlContent": html,
        },
        _brevo_reason,
    )
    if not answer.get("messageId"):
        raise EmailDeliveryError("Brevo answered without a message id")
    logger.info("Brevo accepted message %s", str(answer["messageId"]).split("@")[0].strip("<"))


def _resend_reason(status: int, body: str) -> str:
    """https://resend.com/docs/api-reference/errors. Several errors share one name, so the message decides."""
    try:
        answer = json.loads(body)
        name, message = str(answer.get("name", "")), str(answer.get("message", "")).lower()
    except (ValueError, AttributeError):
        name, message = "", body.lower()
    if "testing emails" in message:
        return "testing"
    if name in ("daily_quota_exceeded", "monthly_quota_exceeded"):
        return "limit"
    if status == 429:
        return "busy"
    if status in (401, 403):  # key missing, wrong, revoked or suspended; sender domain not verified
        return "setup"
    if status in (400, 422):
        return "recipient" if "`to`" in message else "setup"
    return "unavailable"


def _send_resend(to: str, subject: str, text: str, html: str) -> None:
    answer = _call(
        f"{settings.RESEND_API_URL}/emails",
        {"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
        {
            "from": f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>",
            "to": [to],
            "subject": subject,
            "text": text,
            "html": html,
        },
        _resend_reason,
    )
    if not answer.get("id"):
        raise EmailDeliveryError("Resend answered without a message id")
    logger.info("Resend accepted message %s", answer["id"])  # look it up at resend.com/emails


def _send_smtp(to: str, subject: str, text: str, html: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>"
    msg["To"] = to
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")

    try:
        if settings.SMTP_SECURITY == "ssl":
            server = smtplib.SMTP_SSL(
                settings.SMTP_HOST, settings.SMTP_PORT,
                context=ssl.create_default_context(), timeout=HTTP_TIMEOUT_SECONDS,
            )
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=HTTP_TIMEOUT_SECONDS)
        with server:
            if settings.SMTP_SECURITY == "starttls":
                server.starttls(context=ssl.create_default_context())
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        raise EmailDeliveryError(f"SMTP delivery failed: {e.__class__.__name__}: {e}") from e


def send_email(to: str, subject: str, text: str, html: str) -> None:
    """Returns once the provider has accepted the message, and raises EmailDeliveryError otherwise."""
    global _fault
    try:
        _send(to, subject, text, html)
        _fault = None
    except EmailDeliveryError as e:
        if e.reason in ("setup", "limit"):
            _fault = e.reason
        raise


def _send(to: str, subject: str, text: str, html: str) -> None:
    provider = settings.EMAIL_PROVIDER
    if not email_is_configured():
        raise EmailDeliveryError(f"email is not set up, missing: {', '.join(missing_settings())}", "setup")

    if provider == "console":
        # Development only (refused in production by email_is_configured).
        logger.warning("[DEV EMAIL] to=%s subject=%s\n%s", to, subject, text)
        return
    if provider == "brevo":
        _send_brevo(to, subject, text, html)
    elif provider == "resend":
        _send_resend(to, subject, text, html)
    elif provider == "smtp":
        _send_smtp(to, subject, text, html)


def send_signup_otp_email(to: str, code: str, full_name: str | None, expires_minutes: int) -> None:
    name = (full_name or "").strip() or "there"
    subject = f"{code} is your SafeSite 360 verification code"
    text = (
        f"Hi {name},\n\n"
        f"Your SafeSite 360 verification code is: {code}\n\n"
        f"It expires in {expires_minutes} minutes. If you did not try to create an account, "
        f"you can ignore this email.\n\n— SafeSite 360"
    )
    html = f"""\
<div style="font-family:Arial,Helvetica,sans-serif;max-width:480px;margin:0 auto;padding:24px;color:#0f172a">
  <h2 style="margin:0 0 12px;font-size:20px">Verify your email</h2>
  <p style="margin:0 0 16px;font-size:14px">Hi {escape(name)}, use this code to finish creating your SafeSite 360 account:</p>
  <div style="font-size:32px;font-weight:700;letter-spacing:8px;background:#f1f5f9;border-radius:8px;padding:16px;text-align:center;font-family:monospace">{escape(code)}</div>
  <p style="margin:16px 0 0;font-size:13px;color:#475569">This code expires in {expires_minutes} minutes. If you did not request it, you can ignore this email.</p>
</div>"""
    send_email(to, subject, text, html)


def send_code_email(to: str, code: str, full_name: str | None, expires_minutes: int) -> None:
    """Password reset code."""
    name = (full_name or "").strip() or "there"
    text = (f"Hi {name},\n\nYour SafeSite 360 password reset code is: {code}\n\nIt expires in {expires_minutes} minutes. "
            "If you did not ask to reset your password, ignore this email: nothing has changed.")
    html = f"""\
<div style="font-family:Arial,Helvetica,sans-serif;max-width:480px;margin:0 auto;padding:24px;color:#1c2733">
  <h2 style="margin:0 0 12px;font-size:20px">Reset your password</h2>
  <p style="margin:0 0 16px;font-size:14px">Hi {escape(name)}, enter this code to choose a new password:</p>
  <div style="font-size:32px;font-weight:700;letter-spacing:8px;background:#eef1f4;border-radius:4px;padding:16px;text-align:center;font-family:monospace">{escape(code)}</div>
  <p style="margin:16px 0 0;font-size:13px;color:#51606f">It expires in {expires_minutes} minutes. If you did not request it, ignore this email: nothing has changed.</p>
</div>"""
    send_email(to, "Your SafeSite 360 password reset code", text, html)


def send_notice_email(to: str, subject: str, text: str) -> None:
    paragraphs = "".join(f'<p style="margin:0 0 14px;font-size:14px;line-height:1.5">{escape(p)}</p>' for p in text.split("\n\n"))
    subject = " ".join(subject.split())[:180]  # header injection guard: names come from users
    send_email(to, subject, text, f'<div style="font-family:Arial,Helvetica,sans-serif;max-width:520px;margin:0 auto;padding:24px;color:#1c2733">{paragraphs}</div>')
