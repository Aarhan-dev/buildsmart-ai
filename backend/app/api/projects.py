"""Project registration, configuration, team and invitations. Everything is scoped by membership."""
import logging
import secrets
from datetime import date, timedelta
from typing import Any, Literal

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.permissions import (
    ASSIGNABLE_ROLES, ROLES, Access, capabilities_for, memberships, project_access, project_user_ids, visible_violations,
)
from backend.app.core.security import get_current_user
from backend.app.models.models import Project, User
from backend.app.models.safety import (
    ProjectDraft, ProjectInvite, ProjectMember, ProjectProfile, SiteCamera, Violation,
)
from backend.app.services.audit import audit
from backend.app.services.email_service import EmailDeliveryError, send_notice_email
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import CATALOG, SEVERITIES, UNRESOLVED, notify
from backend.app.services.vision.ppe import ITEMS
from backend.app.services.vision.recorder import DEFAULTS, required_ppe

logger = logging.getLogger("safesite.projects")
router = APIRouter(tags=["Projects"])
INVITE_DAYS = 14


class Organisation(BaseModel):
    client_name: str = Field("", max_length=200)
    contractor: str = Field("", max_length=200)
    project_manager: str = Field("", max_length=200)
    site_engineer: str = Field("", max_length=200)
    contact_name: str = Field("", max_length=200)
    contact_phone: str = Field("", max_length=40)
    contact_email: str = Field("", max_length=255)


class Address(BaseModel):
    line: str = Field("", max_length=300)
    city: str = Field("", max_length=120)
    state: str = Field("", max_length=120)
    postal_code: str = Field("", max_length=20)
    country: str = Field("", max_length=80)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)
    landmark: str = Field("", max_length=200)


class Construction(BaseModel):
    phase: str = Field("", max_length=80)
    site_area: float | None = Field(None, ge=0)
    area_unit: Literal["sqm", "sqft", "acre", "hectare"] = "sqm"
    buildings: int | None = Field(None, ge=0, le=1000)
    floors: int | None = Field(None, ge=0, le=300)
    expected_workforce: int | None = Field(None, ge=0, le=100000)
    working_hours: str = Field("", max_length=80)
    description: str = Field("", max_length=4000)


class Contact(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=3, max_length=40)
    role: str = Field("", max_length=80)


class Safety(BaseModel):
    required_ppe: list[str] = ["helmet", "vest"]
    hazards: list[str] = []
    restricted_zones: list[str] = Field([], max_length=50)
    emergency_contacts: list[Contact] = Field([], max_length=20)
    first_aid_location: str = Field("", max_length=200)
    assembly_point: str = Field("", max_length=200)
    inspection_frequency_days: int | None = Field(7, ge=1, le=365)
    severity_overrides: dict[str, str] = {}

    @model_validator(mode="after")
    def known_values(self):
        if set(self.required_ppe) - set(ITEMS):
            raise ValueError("Unknown protective equipment.")
        if set(self.severity_overrides) - set(CATALOG) or set(self.severity_overrides.values()) - set(SEVERITIES):
            raise ValueError("Unknown severity setting.")
        return self


class Monitoring(BaseModel):
    confirm_frames: int = Field(DEFAULTS["confirm_frames"], ge=2, le=10)
    cooldown_minutes: int = Field(DEFAULTS["cooldown_minutes"], ge=1, le=240)
    sample_seconds: float = Field(DEFAULTS["sample_seconds"], ge=0.5, le=30)
    retention_days: int = Field(DEFAULTS["retention_days"], ge=7, le=3650)


class ProjectFields(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field("", max_length=50)
    project_type: str = Field("Residential", max_length=100)
    status: Literal["planning", "active", "on_hold", "completed"] = "active"
    start_date: date
    expected_end_date: date
    budget: float = Field(0, ge=0)
    organisation: Organisation = Organisation()
    address: Address = Address()
    work_zones: list[str] = Field([], max_length=100)
    construction: Construction = Construction()
    safety: Safety = Safety()
    monitoring: Monitoring = Monitoring()

    @field_validator("name", "code")
    @classmethod
    def strip(cls, v):
        return v.strip()

    @field_validator("work_zones")
    @classmethod
    def clean_zones(cls, v):
        return list(dict.fromkeys(z.strip()[:120] for z in v if z.strip()))

    @model_validator(mode="after")
    def dates(self):
        if self.expected_end_date < self.start_date:
            raise ValueError("The expected completion date must be after the start date.")
        return self


class InviteIn(BaseModel):
    email: str
    role: str
    work_zones: list[str] = []

    @field_validator("email")
    @classmethod
    def valid_email(cls, v):
        try:
            return validate_email(v.strip(), check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            raise ValueError("Enter a valid email address.")

    @field_validator("role")
    @classmethod
    def valid_role(cls, v):
        if v not in ASSIGNABLE_ROLES:
            raise ValueError("Unknown role.")
        return v


class ProjectIn(ProjectFields):
    cameras: list[dict[str, Any]] = Field([], max_length=50)
    invites: list[InviteIn] = Field([], max_length=50)
    allow_duplicate: bool = False


class ProjectPatch(BaseModel):
    """Sections are replaced as a whole; omitted sections stay as they are."""
    name: str | None = Field(None, min_length=2, max_length=200)
    project_type: str | None = None
    status: Literal["planning", "active", "on_hold", "completed"] | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    budget: float | None = Field(None, ge=0)
    organisation: Organisation | None = None
    address: Address | None = None
    work_zones: list[str] | None = None
    construction: Construction | None = None
    safety: Safety | None = None
    monitoring: Monitoring | None = None


class MemberPatch(BaseModel):
    role: str | None = None
    work_zones: list[str] | None = None


class WorkspaceProject(BaseModel):
    client_ref: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    code: str = Field("", max_length=50)
    client: str = ""
    location: str = ""
    project_type: str = "Residential"
    start_date: str = ""
    expected_end_date: str = ""
    budget: float = 0
    description: str = ""


def location_text(a: Address) -> str:
    return ", ".join(p for p in (a.line, a.city, a.state) if p) or "Not specified"


def serialize(project: Project, profile: ProjectProfile, role: str, full: bool = False) -> dict:
    out = {
        "id": project.id, "client_ref": profile.client_ref, "code": project.project_code, "name": project.name,
        "client": project.client, "location": project.location, "project_type": project.project_type,
        "status": project.status, "start_date": project.start_date, "expected_end_date": project.expected_end_date,
        "role": role, "role_label": ROLES[role], "capabilities": capabilities_for(role),
        "work_zones": profile.work_zones or [], "created_at": project.created_at,
    }
    if full:
        out |= {"organisation": Organisation(**(profile.organisation or {})).model_dump(),
                "address": Address(**(profile.address or {})).model_dump(),
                "construction": Construction(**(profile.construction or {})).model_dump(),
                "safety": Safety(**{**(profile.safety or {}), "required_ppe": required_ppe(profile)}).model_dump(),
                "monitoring": Monitoring(**(profile.monitoring or {})).model_dump()}
        if role in ("owner", "admin", "project_manager", "builder"):
            out["budget"] = project.budget
    return out


def unique_code(db: Session, wanted: str, name: str) -> str:
    """Codes are unique across the platform; say so without revealing whose project uses one."""
    if wanted:
        if db.query(Project.id).filter(func.lower(Project.project_code) == wanted.lower()).first():
            raise HTTPException(409, "This project code is already in use. Choose a different one.")
        return wanted
    stem = "".join(w[0] for w in name.split() if w[0].isalnum()).upper()[:4] or "PRJ"
    while True:
        code = f"{stem}-{secrets.token_hex(3).upper()}"
        if not db.query(Project.id).filter(Project.project_code == code).first():
            return code


def create_invite(db: Session, access_project: Project, inviter: User, inv: InviteIn) -> ProjectInvite:
    member = (db.query(ProjectMember).join(User, User.id == ProjectMember.user_id)
              .filter(ProjectMember.project_id == access_project.id, User.email == inv.email).first())
    if member:
        raise HTTPException(409, f"{inv.email} is already a member of this project.")
    db.query(ProjectInvite).filter(ProjectInvite.project_id == access_project.id, ProjectInvite.email == inv.email,
                                   ProjectInvite.status == "pending").update({"status": "revoked"})
    invite = ProjectInvite(project_id=access_project.id, email=inv.email, role=inv.role, work_zones=inv.work_zones,
                           invited_by=inviter.id, expires_at=utcnow() + timedelta(days=INVITE_DAYS))
    db.add(invite)
    existing = db.query(User).filter(User.email == inv.email).first()
    if existing:
        notify(db, [existing.id], kind="invite", title=f"You are invited to {access_project.name}",
               body=f"{inviter.full_name} invited you as {ROLES[inv.role].lower()}. Open Projects to accept.")
    return invite


def email_invite(invite: ProjectInvite, project: Project, inviter: User) -> None:
    link = f"\n\nSign in or create your account with this email address: {settings.APP_URL}" if settings.APP_URL else \
        "\n\nSign in to SafeSite 360 with this email address to accept."
    try:
        send_notice_email(invite.email, f"{inviter.full_name} invited you to {project.name}",
                          f"{inviter.full_name} invited you to join the project \"{project.name}\" on SafeSite 360 as "
                          f"{ROLES[invite.role].lower()}.{link}\n\nThe invitation is valid for {INVITE_DAYS} days.")
        invite.email_sent = True
    except EmailDeliveryError as e:
        invite.email_problem = e.public
        logger.error("Invitation email not sent: %s", e)


def invite_out(i: ProjectInvite) -> dict:
    status = "expired" if i.status == "pending" and i.expires_at < utcnow() else i.status
    return {"id": i.id, "email": i.email, "role": i.role, "role_label": ROLES[i.role], "work_zones": i.work_zones,
            "status": status, "email_sent": i.email_sent, "email_problem": i.email_problem, "expires_at": i.expires_at, "created_at": i.created_at}


# --------------------------------------------------------------------------- reference data
@router.get("/meta")
def meta(user: User = Depends(get_current_user)):
    from backend.app.services.vision.detector import model_card
    card = model_card()
    alerting = {f"missing_{i}" for i, m in card["ppe"].items() if m.get("alert")} | {"restricted_zone"}
    return {
        "roles": [{"id": r, "label": ROLES[r], "capabilities": capabilities_for(r)} for r in ROLES],
        "severities": SEVERITIES,
        "categories": [{"id": k, "label": v["label"], "severity": v["severity"],
                        "detection": "ai" if k in alerting else "manual"} for k, v in CATALOG.items()],
        "ppe_items": [{"id": i, "ai": f"missing_{i}" in alerting} for i in ITEMS],
        "model": {"version": card["version"], "created": card["created"]},
        "limits": {"image_mb": settings.MAX_IMAGE_MB, "video_mb": settings.MAX_VIDEO_MB,
                   "video_minutes": settings.MAX_VIDEO_MINUTES, "document_mb": settings.MAX_DOCUMENT_MB, "private_cameras": settings.ALLOW_PRIVATE_CAMERA_HOSTS},
    }


# --------------------------------------------------------------------------- projects
@router.get("/projects")
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    members = {m.project_id: m for m in memberships(db, user)}
    rows = (db.query(Project, ProjectProfile).join(ProjectProfile, ProjectProfile.project_id == Project.id)
            .filter(Project.id.in_(members)).order_by(Project.created_at.desc()).all())
    open_rows = (visible_violations(db, user).filter(Violation.status.in_(UNRESOLVED))
                 .with_entities(Violation.project_id, Violation.severity, func.count()).group_by(Violation.project_id, Violation.severity).all())
    cams = dict(db.query(SiteCamera.project_id, func.count()).filter(SiteCamera.project_id.in_(members), SiteCamera.removed_at.is_(None))
                .group_by(SiteCamera.project_id).all())
    team = dict(db.query(ProjectMember.project_id, func.count()).filter(ProjectMember.project_id.in_(members))
                .group_by(ProjectMember.project_id).all())
    out = []
    for project, profile in rows:
        mine = {s: n for pid, s, n in open_rows if pid == project.id}
        out.append(serialize(project, profile, members[project.id].role) | {
            "open_violations": sum(mine.values()), "open_by_severity": mine,
            "cameras": cams.get(project.id, 0), "members": team.get(project.id, 0)})
    return out


@router.get("/projects/draft")
def get_draft(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = db.get(ProjectDraft, user.id)
    return {"data": d.data if d else None, "updated_at": d.updated_at if d else None}


@router.put("/projects/draft")
def save_draft(payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    data = payload.get("data") or {}
    # Passwords typed for cameras are never kept in a draft.
    for cam in data.get("cameras") or []:
        if isinstance(cam, dict):
            cam.pop("password", None)
            cam.pop("stream_url", None)
    if len(str(data)) > 100_000:
        raise HTTPException(413, "This draft is too large to save.")
    d = db.get(ProjectDraft, user.id)
    if d:
        d.data, d.updated_at = data, utcnow()
    else:
        db.add(ProjectDraft(user_id=user.id, data=data))
    db.commit()
    return {"saved": True}


@router.delete("/projects/draft")
def delete_draft(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(ProjectDraft).filter(ProjectDraft.user_id == user.id).delete()
    db.commit()
    return {"deleted": True}


@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from backend.app.api.cameras import CameraIn, new_camera
    if not body.allow_duplicate:
        same = (db.query(Project.id).join(ProjectProfile, ProjectProfile.project_id == Project.id)
                .filter(ProjectProfile.owner_id == user.id, ProjectProfile.archived_at.is_(None),
                        func.lower(Project.name) == body.name.lower()).first())
        if same:
            raise HTTPException(409, {"code": "duplicate_name", "message": "You already have a project with this name."})
    project = Project(
        project_code=unique_code(db, body.code, body.name), name=body.name,
        client=body.organisation.client_name or user.full_name, location=location_text(body.address),
        project_type=body.project_type, status=body.status, start_date=body.start_date.isoformat(),
        expected_end_date=body.expected_end_date.isoformat(), budget=body.budget, manager_id=user.id,
        description=body.construction.description)
    db.add(project)
    try:
        db.flush()
        db.add(ProjectProfile(
            project_id=project.id, owner_id=user.id, client_ref=f"proj_{project.id}",
            organisation=body.organisation.model_dump(), address=body.address.model_dump(), work_zones=body.work_zones,
            construction=body.construction.model_dump(), safety=body.safety.model_dump(), monitoring=body.monitoring.model_dump()))
        db.add(ProjectMember(project_id=project.id, user_id=user.id, role="owner"))
        for cam in body.cameras:
            db.add(new_camera(CameraIn(**cam), project.id, user.id))
        invites = [create_invite(db, project, user, i) for i in body.invites if i.email != user.email]
        db.query(ProjectDraft).filter(ProjectDraft.user_id == user.id).delete()
        audit(db, user, "Project created", "Projects", project.id, f"Registered project {project.name}")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This project code is already in use. Choose a different one.")
    for invite in invites:
        email_invite(invite, project, user)
    db.commit()
    return get_project(project.id, db, user) | {"invites_not_emailed": [i.email for i in invites if not i.email_sent]}


@router.post("/projects/import")
def import_workspace_projects(items: list[WorkspaceProject], db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Links projects made in earlier versions (stored only in the user's workspace). Safe to repeat."""
    linked = {p.client_ref for p in db.query(ProjectProfile).filter(ProjectProfile.owner_id == user.id).all()}
    created = 0
    for item in items[:200]:
        if item.client_ref in linked:
            continue
        project = (db.query(Project).outerjoin(ProjectProfile, ProjectProfile.project_id == Project.id)
                   .filter(Project.project_code == item.code, Project.manager_id == user.id, ProjectProfile.project_id.is_(None)).first()
                   if item.code else None)
        if not project:
            taken = item.code and db.query(Project.id).filter(func.lower(Project.project_code) == item.code.lower()).first()
            project = Project(project_code=unique_code(db, "" if taken else item.code, item.name), name=item.name,
                              client=item.client or user.full_name, location=item.location or "Not specified",
                              project_type=item.project_type, status="active", start_date=item.start_date,
                              expected_end_date=item.expected_end_date, budget=item.budget, manager_id=user.id,
                              description=item.description)
            db.add(project)
            db.flush()
        db.add(ProjectProfile(project_id=project.id, owner_id=user.id, client_ref=item.client_ref,
                              organisation={"client_name": item.client}, address={"line": item.location[:300]},
                              construction={"description": item.description[:4000]}, safety=Safety().model_dump(), monitoring={}))
        db.add(ProjectMember(project_id=project.id, user_id=user.id, role="owner"))
        linked.add(item.client_ref)
        created += 1
    db.commit()
    return {"linked": created}


@router.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id)
    return serialize(a.project, a.profile, a.role, full=True)


@router.patch("/projects/{project_id}")
def update_project(project_id: int, body: ProjectPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id, "project.edit")
    data = body.model_dump(exclude_unset=True, mode="json")
    start, end = data.get("start_date", a.project.start_date), data.get("expected_end_date", a.project.expected_end_date)
    if start and end and end < start:
        raise HTTPException(422, "The expected completion date must be after the start date.")
    for key in ("name", "project_type", "status", "start_date", "expected_end_date", "budget"):
        if data.get(key) is not None:
            setattr(a.project, key, data[key])
    for key in ("organisation", "address", "work_zones", "construction", "safety", "monitoring"):
        if data.get(key) is not None:
            setattr(a.profile, key, data[key])
    if body.address:
        a.project.location = location_text(body.address)
    if body.organisation and body.organisation.client_name:
        a.project.client = body.organisation.client_name
    audit(db, user, "Project updated", "Projects", project_id, f"Changed: {', '.join(sorted(data))}")
    db.commit()
    return get_project(project_id, db, user)


@router.delete("/projects/{project_id}")
def archive_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Archives: the project disappears for everyone, its safety records are kept."""
    a = project_access(db, user, project_id, "project.delete")
    a.profile.archived_at = utcnow()
    from backend.app.services import cctv
    for cam in db.query(SiteCamera).filter(SiteCamera.project_id == project_id).all():
        cam.monitoring = False
        cctv.stop(cam.id)
    audit(db, user, "Project archived", "Projects", project_id, f"Archived project {a.project.name}")
    db.commit()
    return {"archived": True}


# --------------------------------------------------------------------------- team
@router.get("/projects/{project_id}/members")
def list_members(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id)
    rows = (db.query(ProjectMember, User).join(User, User.id == ProjectMember.user_id)
            .filter(ProjectMember.project_id == project_id).order_by(ProjectMember.id).all())
    manages = a.can("members.manage")
    out = {"members": [{"user_id": u.id, "name": u.full_name, "email": u.email if manages or u.id == user.id else None,
                        "role": m.role, "role_label": ROLES[m.role], "work_zones": m.work_zones, "since": m.created_at}
                       for m, u in rows], "invites": []}
    if manages:
        out["invites"] = [invite_out(i) for i in db.query(ProjectInvite).filter(
            ProjectInvite.project_id == project_id, ProjectInvite.status.in_(["pending", "declined"])).order_by(ProjectInvite.id.desc())]
    return out


def _guard_admin_change(a: Access, role: str | None, current: str | None = None) -> None:
    if current == "owner" or role == "owner":
        raise HTTPException(409, "The project owner's access cannot be changed.")
    if "admin" in (role, current) and a.role != "owner":
        raise HTTPException(403, "Only the project owner can add, change or remove administrators.")


@router.post("/projects/{project_id}/invites", status_code=201)
def invite_member(project_id: int, body: InviteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id, "members.manage")
    _guard_admin_change(a, body.role)
    recent = db.query(ProjectInvite).filter(ProjectInvite.invited_by == user.id,
                                            ProjectInvite.created_at > utcnow() - timedelta(hours=1)).count()
    if recent >= 50:
        raise HTTPException(429, "Too many invitations in the last hour. Please try again later.")
    invite = create_invite(db, a.project, user, body)
    audit(db, user, "Member invited", "Team", project_id, f"Invited {body.email} as {ROLES[body.role]}")
    db.commit()
    email_invite(invite, a.project, user)
    db.commit()
    return invite_out(invite)


@router.delete("/projects/{project_id}/invites/{invite_id}")
def revoke_invite(project_id: int, invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project_access(db, user, project_id, "members.manage")
    invite = db.query(ProjectInvite).filter(ProjectInvite.id == invite_id, ProjectInvite.project_id == project_id).first()
    if not invite:
        raise HTTPException(404, "Invitation not found.")
    invite.status = "revoked"
    db.commit()
    return {"revoked": True}


@router.patch("/projects/{project_id}/members/{user_id}")
def change_member(project_id: int, user_id: int, body: MemberPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id, "members.manage")
    m = db.query(ProjectMember).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id).first()
    if not m:
        raise HTTPException(404, "Member not found.")
    _guard_admin_change(a, body.role, m.role)
    if body.role:
        if body.role not in ASSIGNABLE_ROLES:
            raise HTTPException(422, "Unknown role.")
        m.role = body.role
    if body.work_zones is not None:
        m.work_zones = body.work_zones
    audit(db, user, "Member access changed", "Team", project_id, f"User {user_id} is now {ROLES[m.role]}")
    db.commit()
    return {"updated": True}


@router.delete("/projects/{project_id}/members/{user_id}")
def remove_member(project_id: int, user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = project_access(db, user, project_id, None if user_id == user.id else "members.manage")  # anyone may leave
    m = db.query(ProjectMember).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id).first()
    if not m:
        raise HTTPException(404, "Member not found.")
    if user_id == user.id and m.role == "owner":
        raise HTTPException(409, "The project owner cannot leave the project.")
    if user_id != user.id:
        _guard_admin_change(a, None, m.role)
    db.delete(m)
    audit(db, user, "Member removed", "Team", project_id, f"Removed user {user_id}")
    db.commit()
    return {"removed": True}


# --------------------------------------------------------------------------- my invitations
def _my_invite(db: Session, user: User, invite_id: int) -> ProjectInvite:
    i = db.query(ProjectInvite).filter(ProjectInvite.id == invite_id, ProjectInvite.email == user.email,
                                       ProjectInvite.status == "pending").first()
    if not i or i.expires_at < utcnow():
        raise HTTPException(404, "This invitation is no longer valid. Ask for a new one.")
    return i


@router.get("/invites")
def my_invites(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (db.query(ProjectInvite, Project, User).join(Project, Project.id == ProjectInvite.project_id)
            .join(ProjectProfile, ProjectProfile.project_id == Project.id).join(User, User.id == ProjectInvite.invited_by)
            .filter(ProjectInvite.email == user.email, ProjectInvite.status == "pending", ProjectProfile.archived_at.is_(None),
                    ProjectInvite.expires_at > utcnow()).all())
    return [{"id": i.id, "project_name": p.name, "location": p.location, "invited_by": u.full_name, "role": i.role,
             "role_label": ROLES[i.role], "expires_at": i.expires_at} for i, p, u in rows]


@router.post("/invites/{invite_id}/accept")
def accept_invite(invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = _my_invite(db, user, invite_id)
    i.status = "accepted"
    if not db.query(ProjectMember).filter(ProjectMember.project_id == i.project_id, ProjectMember.user_id == user.id).first():
        db.add(ProjectMember(project_id=i.project_id, user_id=user.id, role=i.role, work_zones=i.work_zones))
    notify(db, project_user_ids(db, i.project_id, "members.manage"), kind="team", project_id=i.project_id,
           title=f"{user.full_name} joined the project", body=ROLES[i.role], exclude=user.id)
    audit(db, user, "Invitation accepted", "Team", i.project_id, f"{user.full_name} joined as {ROLES[i.role]}")
    db.commit()
    return {"project_id": i.project_id}


@router.post("/invites/{invite_id}/decline")
def decline_invite(invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _my_invite(db, user, invite_id).status = "declined"
    db.commit()
    return {"declined": True}
