"""Creating organisations, joining them, and giving projects from earlier versions an organisation."""
import hashlib
import json
import logging
import secrets
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.permissions import role_label
from backend.app.models.models import Project, User
from backend.app.models.org import Organisation, OrgInvite, OrgMember
from backend.app.models.safety import ProjectMember, ProjectProfile
from backend.app.models.workspace import UserWorkspace
from backend.app.services.audit import audit
from backend.app.services.email_service import EmailDeliveryError, send_notice_email
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import notify

logger = logging.getLogger("safesite.organisations")
INVITE_DAYS = 7
# Role a person gets in the organisation when they join through a project role.
DEFAULT_PREFERENCES = {"currency": "INR", "time_zone": "", "date_format": "DD MMM YYYY", "units": "metric", "modules": [], "focus": ""}


def create_organisation(db: Session, user: User, *, name: str, title: str = "", focus: str = "", **fields) -> Organisation:
    """The person who creates an organisation is its owner."""
    org = Organisation(name=name.strip()[:200] or f"{user.full_name}'s organisation", created_by=user.id,
                       preferences={**DEFAULT_PREFERENCES, **(fields.pop("preferences", None) or {})}, **fields)
    db.add(org)
    db.flush()
    db.add(OrgMember(org_id=org.id, user_id=user.id, role="owner", title=title[:120], focus=focus))
    db.flush()  # sessions do not flush by themselves, and join() must see this row
    audit(db, user, "Organisation created", "Organisation", None, org.name, org_id=org.id)
    return org


def join(db: Session, org_id: int, user_id: int, role: str, **fields) -> OrgMember:
    """Adds the person if they are not in yet. An existing member keeps their organisation role."""
    m = db.query(OrgMember).filter(OrgMember.org_id == org_id, OrgMember.user_id == user_id).first()
    if not m:
        m = OrgMember(org_id=org_id, user_id=user_id, role=role, **fields)
        db.add(m)
        db.flush()
    return m


def own_organisation(db: Session, user: User) -> Organisation:
    """The organisation a person's new projects go into when they did not say. Made on first need."""
    org = (db.query(Organisation).join(OrgMember, OrgMember.org_id == Organisation.id)
           .filter(OrgMember.user_id == user.id, OrgMember.role == "owner", OrgMember.status == "active").order_by(Organisation.id).first())
    if org:
        return org
    company = {}
    ws = db.query(UserWorkspace).filter(UserWorkspace.user_id == user.id).first()
    if ws:
        try:
            company = (json.loads(ws.data or "{}") or {}).get("company") or {}
        except ValueError:
            pass
    text = lambda k, n: str(company.get(k) or "")[:n]  # noqa: E731
    return create_organisation(db, user, name=text("name", 200), kind=text("company_type", 60), location=", ".join(p for p in (text("city", 80), text("state", 80)) if p),
                               website=text("website", 300), contact_email=text("email", 255), contact_phone=text("phone", 40), tax_id=text("gstin", 60))


def adopt_projects(db: Session) -> int:
    """Runs at start. Projects without an organisation join their owner's, and their team becomes its members."""
    profiles = db.query(ProjectProfile).filter(ProjectProfile.org_id.is_(None)).all()
    for p in profiles:
        owner = db.get(User, p.owner_id)
        p.org_id = own_organisation(db, owner).id
        for m in db.query(ProjectMember).filter(ProjectMember.project_id == p.project_id).all():
            join(db, p.org_id, m.user_id, m.role)
    db.commit()
    if profiles:
        logger.warning("%d projects were given an organisation", len(profiles))
    return len(profiles)


# ------------------------------------------------------------------ invitations
def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(invite: OrgInvite) -> str:
    """Replaces the link, so an older email stops working."""
    token = secrets.token_urlsafe(32)
    invite.token_hash, invite.expires_at, invite.status = token_hash(token), utcnow() + timedelta(days=INVITE_DAYS), "pending"
    return token


def invite_link(token: str) -> str:
    return f"{settings.APP_URL or 'http://localhost:3000'}/#/invite/{token}"


def email_invite(invite: OrgInvite, token: str, org: Organisation, inviter: User, label: str) -> bool:
    try:
        send_notice_email(invite.email, f"{inviter.full_name} invited you to {org.name}",
                          f"{inviter.full_name} invited you to join {org.name} on SafeSite 360 as {label.lower()}.\n\n"
                          f"Open this link to accept: {invite_link(token)}\n\nIt works once, only for this email address, and expires in {INVITE_DAYS} days. "
                          "If you were not expecting it, ignore this email.")
        invite.email_sent = True
    except EmailDeliveryError as e:
        invite.email_sent, invite.email_problem = False, e.public
        logger.error("Invitation email not sent: %s", e)
    return invite.email_sent


def find_invite(db: Session, token: str) -> OrgInvite:
    i = db.query(OrgInvite).filter(OrgInvite.token_hash == token_hash(token)).first()
    if not i or i.status != "pending" or i.expires_at < utcnow():
        raise HTTPException(404, "This invitation has expired, was already used or was withdrawn. Ask for a new one.")
    return i


def accept(db: Session, invite: OrgInvite, user: User) -> OrgMember:
    """The caller has checked the token or that the invitation is the user's own."""
    if invite.email != user.email:
        raise HTTPException(403, f"This invitation was sent to another address. Sign in with the address it was sent to.")
    # Compare-and-set, so two clicks cannot use one invitation twice.
    used = db.query(OrgInvite).filter(OrgInvite.id == invite.id, OrgInvite.status == "pending").update(
        {"status": "accepted", "accepted_by": user.id, "accepted_at": utcnow()}, synchronize_session=False)
    if not used:
        raise HTTPException(409, "This invitation was already used.")
    existing = db.query(OrgMember).filter(OrgMember.org_id == invite.org_id, OrgMember.user_id == user.id).first()
    if existing and existing.status == "suspended":
        raise HTTPException(403, "Your access to this organisation is suspended. Contact its administrator.")
    member = join(db, invite.org_id, user.id, invite.role, title=invite.title, department=invite.department, grants=invite.grants or [])
    for entry in invite.projects or []:
        project = db.get(ProjectProfile, entry.get("project_id"))
        if project and project.org_id == invite.org_id and not db.query(ProjectMember.id).filter(
                ProjectMember.project_id == project.project_id, ProjectMember.user_id == user.id).first():
            db.add(ProjectMember(project_id=project.project_id, user_id=user.id, role=entry.get("role") or invite.role))
    link_person(db, invite.org_id, user, invite.link or {})
    managers = [m.user_id for m in db.query(OrgMember).filter(OrgMember.org_id == invite.org_id, OrgMember.role.in_(["owner", "admin"]), OrgMember.status == "active")]
    notify(db, {*managers, invite.invited_by}, kind="team", title=f"{user.full_name} joined", body=role_label(member.role), org_id=invite.org_id, link="people", exclude=user.id)
    audit(db, user, "Invitation accepted", "People", None, f"{user.full_name} joined as {role_label(member.role)}", org_id=invite.org_id)
    return member


def link_person(db: Session, org_id: int, user: User, link: dict) -> None:
    """Connects the sign-in to the contractor, employee or customer record, which decides what counts as 'own'."""
    from backend.app.models.business import Contractor, Customer, Employee
    for key, model in (("contractor_id", Contractor), ("employee_id", Employee), ("customer_id", Customer)):
        if link.get(key):
            record = db.query(model).filter(model.id == link[key], model.org_id == org_id).first()
            if record and not record.user_id:
                record.user_id = user.id
