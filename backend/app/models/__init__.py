from backend.app.models.workspace import UserWorkspace
from backend.app.models.email_verification import EmailVerification
from backend.app.models.identity import EndedSession, MailLink, UserIdentity
from backend.app.models import safety  # noqa: F401  registers the safety tables
from backend.app.models import org, business  # noqa: F401  registers organisations and construction management
