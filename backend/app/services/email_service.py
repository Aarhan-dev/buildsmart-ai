"""
Transactional email delivery for SafeSite 360.

Providers (EMAIL_PROVIDER):
  brevo   - HTTPS API (https://api.brevo.com). Works on hosts that block SMTP ports
            (Render free tier blocks outbound 25/465/587). Free tier: 300 emails/day,
            sender can be a single verified address such as a Gmail account.
  resend  - HTTPS API (https://api.resend.com). Needs a verified domain to send to
            arbitrary recipients.
  smtp    - Any SMTP server, e.g. Gmail with an App Password (smtp.gmail.com:587).
  console - Development only. Writes the message to the server log. Refused when
            APP_ENV=production.

No credentials are hardcoded; everything comes from environment variables.
"""

import json
import logging
import smtplib
import ssl
import urllib.error
import urllib.request
from email.message import EmailMessage
from html import escape

from backend.app.core.config import settings

logger = logging.getLogger("buildsmart.email")

HTTP_TIMEOUT_SECONDS = 15


class EmailDeliveryError(Exception):
    """Raised when an email could not be handed to the provider."""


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


def _post_json(url: str, headers: dict, payload: dict) -> None:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as resp:
            if resp.status >= 300:
                raise EmailDeliveryError(f"provider returned HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        # Body may describe the problem (e.g. unverified sender); it never contains the OTP.
        body = e.read()[:300].decode("utf-8", "replace")
        raise EmailDeliveryError(f"provider returned HTTP {e.code}: {body}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise EmailDeliveryError(f"could not reach provider: {e}") from e


def _send_brevo(to: str, subject: str, text: str, html: str) -> None:
    _post_json(
        "https://api.brevo.com/v3/smtp/email",
        {"api-key": settings.BREVO_API_KEY},
        {
            "sender": {"name": settings.EMAIL_FROM_NAME, "email": settings.EMAIL_FROM_ADDRESS},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": text,
            "htmlContent": html,
        },
    )


def _send_resend(to: str, subject: str, text: str, html: str) -> None:
    _post_json(
        "https://api.resend.com/emails",
        {"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
        {
            "from": f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>",
            "to": [to],
            "subject": subject,
            "text": text,
            "html": html,
        },
    )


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
    provider = settings.EMAIL_PROVIDER
    if not email_is_configured():
        raise EmailDeliveryError(f"email is not set up, missing: {', '.join(missing_settings())}")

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
