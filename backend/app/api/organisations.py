"""The organisation: settings, people, roles, invitations, onboarding and its activity."""
from datetime import datetime, timedelta
from typing import Literal

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.permissions import OrgAccess, custom_roles, member_permissions, my_orgs, org_access, role_label, role_permissions
from backend.app.core.roles import ADMIN_ROLES, ALL, PERMISSIONS, SENSITIVE, SYSTEM_ROLES, expand
from backend.app.core.security import get_current_user
from backend.app.models import business as biz
from backend.app.models.models import AuditLog, Project, User
from backend.app.models.org import Organisation, OrgInvite, OrgMember, OrgRole
from backend.app.models.safety import ProjectMember, ProjectProfile, SiteCamera
from backend.app.services import earlier, organisations as svc
from backend.app.services.audit import audit
from backend.app.services.otp_service import SlidingWindowLimiter, utcnow
from backend.app.services.safety import notify

router = APIRouter(tags=["Organisations"])
lookup_limiter = SlidingWindowLimiter(60, 900)

MODULES = ["projects", "tasks", "finance", "sales", "contractors", "workforce", "procurement", "audits", "safety", "documents"]


class Preferences(BaseModel):
    currency: str = Field("INR", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    time_zone: str = Field("", max_length=64)
    date_format: Literal["DD MMM YYYY", "DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"] = "DD MMM YYYY"
    units: Literal["metric", "imperial"] = "metric"
    modules: list[str] = []
    focus: str = Field("", max_length=40)
    notify_email: bool = False

    @field_validator("modules")
    @classmethod
    def known(cls, v):
        return [m for m in MODULES if m in v]


class OrgFields(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    kind: str = Field("", max_length=60)
    specialisation: str = Field("", max_length=120)
    size: str = Field("", max_length=30)
    country: str = Field("", max_length=80)
    location: str = Field("", max_length=200)
    website: str = Field("", max_length=300)
    contact_email: str = Field("", max_length=255)
    contact_phone: str = Field("", max_length=40)
    tax_id: str = Field("", max_length=60)
    preferences: Preferences = Preferences()
    needs: dict = {}

    @field_validator("name", "website")
    @classmethod
    def strip(cls, v):
        v = v.strip()
        return v

    @field_validator("website")
    @classmethod
    def web_only(cls, v):
        if v and not v.lower().startswith(("http://", "https://")):
            v = "https://" + v
        return v

    @field_validator("needs")
    @classmethod
    def small(cls, v):
        if len(str(v)) > 6000:
            raise ValueError("Too much information.")
        return v


class OrgPatch(OrgFields):
    name: str | None = Field(None, min_length=2, max_length=200)
    preferences: Preferences | None = None
    needs: dict | None = None


class OnboardingIn(BaseModel):
    dismissed: bool | None = None
    skip: str | None = Field(None, max_length=40)


class ProjectRole(BaseModel):
    project_id: int
    role: str | None = None


class InviteIn(BaseModel):
    email: str
    role: str
    title: str = Field("", max_length=120)
    department: str = Field("", max_length=120)
    projects: list[ProjectRole] = Field([], max_length=100)
    grants: list[str] = []
    contractor_id: int | None = None
    employee_id: int | None = None
    customer_id: int | None = None

    @field_validator("email")
    @classmethod
    def valid(cls, v):
        try:
            return validate_email(v.strip(), check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            raise ValueError("Enter a valid email address.")


class MemberPatch(BaseModel):
    role: str | None = None
    title: str | None = Field(None, max_length=120)
    department: str | None = Field(None, max_length=120)
    grants: list[str] | None = None
    revokes: list[str] | None = None
    status: Literal["active", "suspended"] | None = None
    projects: list[ProjectRole] | None = None


class RoleIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field("", max_length=400)
    all_projects: bool = False
    permissions: list[str]


class MeIn(BaseModel):
    focus: str = Field("", max_length=40)


# ------------------------------------------------------------------ shapes
def org_out(a: OrgAccess) -> dict:
    o = a.org
    return {"id": o.id, "name": o.name, "role": a.role, "role_label": a.label, "everywhere": a.everywhere, "title": a.member.title, "focus": a.member.focus,
            "permissions": sorted(a.perms), "any_permissions": sorted(a.everything() | (a.role_perms if not a.projects else set())),
            "preferences": {**svc.DEFAULT_PREFERENCES, **(o.preferences or {})}, "onboarding": o.onboarding or {}, "kind": o.kind, "specialisation": o.specialisation,
            "size": o.size, "country": o.country, "location": o.location, "website": o.website, "contact_email": o.contact_email,
            "contact_phone": o.contact_phone, "tax_id": o.tax_id, "needs": o.needs or {} if a.can("settings.manage") else {}, "created_at": o.created_at}


def invite_out(i: OrgInvite, custom: dict) -> dict:
    status = "expired" if i.status == "pending" and i.expires_at < utcnow() else i.status
    return {"id": i.id, "email": i.email, "role": i.role, "role_label": role_label(i.role, custom), "title": i.title, "department": i.department, "projects": i.projects,
            "status": status, "email_sent": i.email_sent, "email_problem": i.email_problem, "expires_at": i.expires_at, "created_at": i.created_at, "accepted_at": i.accepted_at}


# ------------------------------------------------------------------ guards
def check_role(db: Session, a: OrgAccess, role: str, grants=()) -> str:
    """Nobody hands out access they do not have. Only owners make owners and administrators."""
    custom = custom_roles(db, [a.org.id])
    if role not in SYSTEM_ROLES and role not in custom:
        raise HTTPException(422, "Unknown role.")
    if role in ADMIN_ROLES and a.role != "owner":
        raise HTTPException(403, "Only an owner can appoint owners and administrators.")
    if set(grants) - ALL:
        raise HTTPException(422, "Unknown permission.")
    wanted = role_permissions(role, custom)[0] | set(grants)
    if (wanted & SENSITIVE) - a.perms:
        raise HTTPException(403, "You cannot give someone access that you do not have yourself.")
    return role_label(role, custom)


def check_projects(db: Session, a: OrgAccess, entries: list[ProjectRole], fallback: str) -> list[dict]:
    out = []
    for e in {e.project_id: e for e in entries}.values():
        if e.project_id not in a.projects:
            raise HTTPException(422, "Choose projects of this organisation.")
        role = e.role or fallback
        if role == "owner":
            role = "admin"
        if e.role and e.role != fallback:
            check_role(db, a, role)
        out.append({"project_id": e.project_id, "role": role})
    return out


def owners(db: Session, org_id: int) -> list[OrgMember]:
    return db.query(OrgMember).filter(OrgMember.org_id == org_id, OrgMember.role == "owner", OrgMember.status == "active").with_for_update().all()


def get_member(db: Session, org_id: int, user_id: int) -> OrgMember:
    m = db.query(OrgMember).filter(OrgMember.org_id == org_id, OrgMember.user_id == user_id).first()
    if not m:
        raise HTTPException(404, "This person is not in the organisation.")
    return m


def keep_an_owner(db: Session, org_id: int, leaving: OrgMember) -> None:
    if leaving.role == "owner" and all(o.user_id == leaving.user_id for o in owners(db, org_id)):
        raise HTTPException(409, "An organisation needs at least one active owner. Make someone else an owner first.")


def outranks(a: OrgAccess, m: OrgMember) -> None:
    if m.role in ADMIN_ROLES and a.role != "owner":
        raise HTTPException(403, "Only an owner can change owners and administrators.")


# ------------------------------------------------------------------ organisations
@router.get("/orgs")
def list_orgs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    out = [org_out(a) for a in my_orgs(db, user).values()]
    # Read when the app opens, which makes it the moment to note that someone is active.
    if out:
        db.query(OrgMember).filter(OrgMember.user_id == user.id, or_(OrgMember.last_active_at.is_(None), OrgMember.last_active_at < utcnow() - timedelta(minutes=15))).update(
            {"last_active_at": utcnow()}, synchronize_session=False)
        db.commit()
    return out


@router.post("/orgs", status_code=201)
def create_org(body: OrgFields, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(OrgMember.id).filter(OrgMember.user_id == user.id, OrgMember.role == "owner").count() >= 10:
        raise HTTPException(409, "You already own ten organisations.")
    data = body.model_dump()
    org = svc.create_organisation(db, user, name=data.pop("name"), **data)
    db.commit()
    return org_out(org_access(db, user, org.id))


@router.get("/orgs/permissions")
def permission_catalogue(user: User = Depends(get_current_user)):
    return {"modules": [{"id": k, "label": label, "permissions": [{"id": p, "label": text, "sensitive": p in SENSITIVE} for p, text in actions.items()]}
                        for k, (label, actions) in PERMISSIONS.items()],
            "roles": [{"id": r, "label": label, "everywhere": everywhere, "permissions": sorted(perms), "about": about}
                      for r, (label, everywhere, perms, about) in SYSTEM_ROLES.items()]}


@router.patch("/orgs/{org_id}")
def update_org(org_id: int, body: OrgPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("settings.manage")
    data = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    for k, v in data.items():
        setattr(a.org, k, v)
    audit(db, user, "Organisation updated", "Organisation", None, "Changed: " + ", ".join(sorted(data)).replace("_", " "), org_id=org_id)
    db.commit()
    return org_out(org_access(db, user, org_id))


@router.patch("/orgs/{org_id}/me")
def my_preferences(org_id: int, body: MeIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org_access(db, user, org_id).member.focus = body.focus
    db.commit()
    return {"saved": True}


@router.get("/orgs/{org_id}/onboarding")
def onboarding(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Steps are ticked by what exists, not by what was clicked."""
    a = org_access(db, user, org_id)
    if not a.can("settings.manage"):
        return {"dismissed": True, "steps": []}
    count = lambda model: db.query(func.count()).select_from(model).filter(model.org_id == org_id).scalar_subquery()  # noqa: E731
    projects = db.query(ProjectProfile.project_id).filter(ProjectProfile.org_id == org_id, ProjectProfile.archived_at.is_(None))
    n = db.query(count(biz.Customer), count(biz.Contractor), count(biz.Employee), count(biz.Budget), count(OrgInvite), count(OrgMember),
                 db.query(func.count()).select_from(projects.subquery()).scalar_subquery(),
                 db.query(func.count(SiteCamera.id)).filter(SiteCamera.project_id.in_(projects), SiteCamera.removed_at.is_(None)).scalar_subquery()).one()
    customers, contractors, employees, budgets, invites, members, n_projects, cameras = n
    state = a.org.onboarding or {}
    skipped = set(state.get("skipped") or [])
    modules = set((a.org.preferences or {}).get("modules") or MODULES)
    steps = [("profile", "Complete your organisation profile", "settings", bool(a.org.country and a.org.location and a.org.contact_email), None),
             ("project", "Create your first project", "projects/new", n_projects > 0, None), ("team", "Invite your team", "people", invites > 0 or members > 1, None),
             ("customer", "Add a customer", "customers", customers > 0, "sales"), ("contractor", "Add a contractor", "contractors", contractors > 0, "contractors"),
             ("workforce", "Add your workforce", "workforce", employees > 0, "workforce"), ("budget", "Set a project budget", "finance?tab=budgets", budgets > 0, "finance"),
             ("camera", "Set up a camera", "cameras", cameras > 0, "safety")]
    return {"dismissed": bool(state.get("dismissed")), "earlier_records": earlier.waiting(db, user, a.org), "steps": [
        {"id": i, "label": label, "to": to, "done": done, "skipped": i in skipped} for i, label, to, done, module in steps if module is None or module in modules]}


@router.put("/orgs/{org_id}/onboarding")
def save_onboarding(org_id: int, body: OnboardingIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("settings.manage")
    state = dict(a.org.onboarding or {})
    if body.dismissed is not None:
        state["dismissed"] = body.dismissed
    if body.skip:
        state["skipped"] = sorted({*(state.get("skipped") or []), body.skip})
    a.org.onboarding = state
    db.commit()
    return onboarding(org_id, db, user)


@router.post("/orgs/{org_id}/import-earlier")
def import_earlier(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Brings the creator's records from the earlier version into the organisation, once."""
    a = org_access(db, user, org_id)
    if a.role != "owner" or a.org.created_by != user.id:
        raise HTTPException(403, "Only the person who created this organisation can do this.")
    org = db.query(Organisation).filter(Organisation.id == org_id).with_for_update().populate_existing().one()
    if not earlier.waiting(db, user, org):
        raise HTTPException(409, "There is nothing left to bring in.")
    made = earlier.bring_in(db, user, org)
    audit(db, user, "Earlier records brought in", "Organisation", None, ", ".join(f"{n} {k}" for k, n in made.items()), org_id=org_id)
    db.commit()
    return {"created": made}


# ------------------------------------------------------------------ people
@router.get("/orgs/{org_id}/people")
def people(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    if not a.can_somewhere("users.view") and not a.can_somewhere("members.manage"):
        raise HTTPException(403, "Your role does not allow this.")
    manages = a.can("users.manage")
    custom = custom_roles(db, [org_id])
    rows = db.query(OrgMember, User).join(User, User.id == OrgMember.user_id).filter(OrgMember.org_id == org_id).order_by(User.full_name).all()
    assigned: dict[int, list] = {}
    for pm, name in (db.query(ProjectMember, Project.name).join(Project, Project.id == ProjectMember.project_id).join(ProjectProfile, ProjectProfile.project_id == Project.id)
                     .filter(ProjectProfile.org_id == org_id, ProjectProfile.archived_at.is_(None))):
        if pm.project_id in a.projects:
            assigned.setdefault(pm.user_id, []).append({"project_id": pm.project_id, "name": name, "role": pm.role, "role_label": role_label(pm.role, custom)})
    out = {"people": [{"user_id": u.id, "name": u.full_name, "email": u.email if manages or u.id == user.id else None, "phone": u.phone if manages else None, "role": m.role,
                       "role_label": role_label(m.role, custom), "title": m.title, "department": m.department, "status": m.status, "projects": assigned.get(u.id, []),
                       "grants": m.grants if manages else [], "revokes": m.revokes if manages else [], "last_active_at": m.last_active_at if manages else None,
                       "joined_at": m.created_at, "me": u.id == user.id, "everywhere": role_permissions(m.role, custom)[1], "capabilities": sorted(member_permissions(m, custom))} for m, u in rows], "invites": [], "can_manage": manages}
    if manages:
        out["invites"] = [invite_out(i, custom) for i in db.query(OrgInvite).filter(OrgInvite.org_id == org_id, OrgInvite.status != "accepted").order_by(OrgInvite.id.desc()).limit(200)]
    return out


@router.patch("/orgs/{org_id}/people/{user_id}")
def change_person(org_id: int, user_id: int, body: MemberPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("users.manage")
    m = get_member(db, org_id, user_id)
    name = db.get(User, user_id).full_name
    custom = custom_roles(db, [org_id])
    access = {"role", "grants", "revokes", "status"} & body.model_fields_set
    if access:
        outranks(a, m)
        if user_id == user.id:
            raise HTTPException(409, "You cannot change your own access. Ask another owner or administrator.")
    if body.role and body.role != m.role:
        label = check_role(db, a, body.role, body.grants if body.grants is not None else m.grants or ())
        keep_an_owner(db, org_id, m)
        audit(db, user, "Role changed", "People", None, name, "Member", user_id, org_id=org_id, old=role_label(m.role, custom), new=label)
        notify(db, [user_id], kind="team", title=f"Your role in {a.org.name} changed", body=label, org_id=org_id)
        m.role = body.role
    if body.grants is not None or body.revokes is not None:
        before = f"added: {', '.join(m.grants or []) or 'none'}; removed: {', '.join(m.revokes or []) or 'none'}"
        if body.grants is not None:
            check_role(db, a, m.role if m.role not in ADMIN_ROLES else "viewer", body.grants)
            m.grants = sorted(expand(body.grants))
        if body.revokes is not None:
            if m.role == "owner" and body.revokes:
                raise HTTPException(409, "An owner's access cannot be limited.")
            m.revokes = sorted(expand(body.revokes))
        after = f"added: {', '.join(m.grants or []) or 'none'}; removed: {', '.join(m.revokes or []) or 'none'}"
        if after != before:
            audit(db, user, "Permissions changed", "People", None, name, "Member", user_id, org_id=org_id, old=before, new=after)
            notify(db, [user_id], kind="team", title=f"Your permissions in {a.org.name} changed", org_id=org_id)
    if body.status and body.status != m.status:
        if body.status == "suspended":
            keep_an_owner(db, org_id, m)
        m.status = body.status
        audit(db, user, "Access suspended" if body.status == "suspended" else "Access restored", "People", None, name, "Member", user_id, org_id=org_id)
    for k in ("title", "department"):
        if getattr(body, k) is not None:
            setattr(m, k, getattr(body, k).strip())
    if body.projects is not None:
        wanted = {e["project_id"]: e["role"] for e in check_projects(db, a, body.projects, m.role)}
        for pm in db.query(ProjectMember).filter(ProjectMember.user_id == user_id, ProjectMember.project_id.in_(list(a.projects))).all():
            if pm.role == "owner":
                wanted.pop(pm.project_id, None)
            elif pm.project_id not in wanted:
                db.delete(pm)
            else:
                pm.role = wanted.pop(pm.project_id)
        for pid, role in wanted.items():
            db.add(ProjectMember(project_id=pid, user_id=user_id, role=role))
            notify(db, [user_id], kind="team", project_id=pid, org_id=org_id, title=f"You were added to {a.projects[pid].project.name}", body=role_label(role, custom), exclude=user.id)
        audit(db, user, "Project assignments changed", "People", None, name, "Member", user_id, org_id=org_id)
    db.commit()
    return people(org_id, db, user)


@router.delete("/orgs/{org_id}/people/{user_id}")
def remove_person(org_id: int, user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Removes access. Records the person made stay, with their name."""
    a = org_access(db, user, org_id)
    m = get_member(db, org_id, user_id)
    if user_id != user.id:
        a.require("users.manage")
        outranks(a, m)
    keep_an_owner(db, org_id, m)
    ids = [i for i, in db.query(ProjectProfile.project_id).filter(ProjectProfile.org_id == org_id)]
    db.query(ProjectMember).filter(ProjectMember.user_id == user_id, ProjectMember.project_id.in_(ids)).delete()
    db.delete(m)
    audit(db, user, "Left the organisation" if user_id == user.id else "Person removed", "People", None, db.get(User, user_id).full_name, "Member", user_id, org_id=org_id)
    db.commit()
    return {"removed": True}


# ------------------------------------------------------------------ roles
@router.get("/orgs/{org_id}/roles")
def list_roles(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org_access(db, user, org_id)
    used = dict(db.query(OrgMember.role, func.count()).filter(OrgMember.org_id == org_id).group_by(OrgMember.role).all())
    return ([{"id": r, "label": label, "everywhere": everywhere, "about": about, "permissions": sorted(perms), "custom": False, "people": used.get(r, 0)}
             for r, (label, everywhere, perms, about) in SYSTEM_ROLES.items()]
            + [{"id": k, "label": r.name, "everywhere": r.all_projects, "about": r.description, "permissions": sorted(expand(r.permissions)), "custom": True,
                "people": used.get(k, 0)} for k, r in custom_roles(db, [org_id]).items()])


def _check_custom(a: OrgAccess, body: RoleIn) -> None:
    a.require("settings.manage")
    a.require("users.manage")
    if set(body.permissions) - ALL:
        raise HTTPException(422, "Unknown permission.")
    if (set(body.permissions) & SENSITIVE) - a.perms:
        raise HTTPException(403, "You cannot put permissions in a role that you do not have yourself.")


@router.post("/orgs/{org_id}/roles", status_code=201)
def create_role(org_id: int, body: RoleIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    _check_custom(a, body)
    if body.name.lower() in {r["label"].lower() for r in list_roles(org_id, db, user)}:
        raise HTTPException(409, "There is already a role with this name.")
    r = OrgRole(org_id=org_id, name=body.name.strip(), description=body.description.strip(), all_projects=body.all_projects, permissions=sorted(body.permissions))
    db.add(r)
    audit(db, user, "Role created", "People", None, body.name, "Role", org_id=org_id, new=", ".join(sorted(body.permissions)))
    db.commit()
    return {"id": f"custom:{r.id}"}


def _custom(db: Session, org_id: int, role_id: int) -> OrgRole:
    r = db.query(OrgRole).filter(OrgRole.id == role_id, OrgRole.org_id == org_id).first()
    if not r:
        raise HTTPException(404, "Role not found.")
    return r


@router.put("/orgs/{org_id}/roles/{role_id}")
def update_role(org_id: int, role_id: int, body: RoleIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    _check_custom(a, body)
    r = _custom(db, org_id, role_id)
    if a.role == f"custom:{role_id}":
        raise HTTPException(409, "You cannot change the role you hold yourself.")
    audit(db, user, "Role changed", "People", None, body.name, "Role", role_id, org_id=org_id, old=", ".join(r.permissions or []), new=", ".join(sorted(body.permissions)))
    r.name, r.description, r.all_projects, r.permissions = body.name.strip(), body.description.strip(), body.all_projects, sorted(body.permissions)
    db.commit()
    return {"id": f"custom:{r.id}"}


@router.delete("/orgs/{org_id}/roles/{role_id}")
def delete_role(org_id: int, role_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("settings.manage")
    r, key = _custom(db, org_id, role_id), f"custom:{role_id}"
    ids = db.query(ProjectProfile.project_id).filter(ProjectProfile.org_id == org_id)
    if (db.query(OrgMember.id).filter(OrgMember.org_id == org_id, OrgMember.role == key).first()
            or db.query(ProjectMember.id).filter(ProjectMember.project_id.in_(ids), ProjectMember.role == key).first()
            or db.query(OrgInvite.id).filter(OrgInvite.org_id == org_id, OrgInvite.role == key, OrgInvite.status == "pending").first()):
        raise HTTPException(409, "People still hold this role. Give them another one first.")
    audit(db, user, "Role deleted", "People", None, r.name, "Role", role_id, org_id=org_id)
    db.delete(r)
    db.commit()
    return {"deleted": True}


# ------------------------------------------------------------------ invitations
@router.post("/orgs/{org_id}/invites", status_code=201)
def invite(org_id: int, body: InviteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("users.manage")
    label = check_role(db, a, body.role, body.grants)
    if db.query(OrgMember.id).join(User, User.id == OrgMember.user_id).filter(OrgMember.org_id == org_id, User.email == body.email).first():
        raise HTTPException(409, f"{body.email} is already in this organisation.")
    if db.query(OrgInvite.id).filter(OrgInvite.org_id == org_id, OrgInvite.created_at > utcnow() - timedelta(hours=1)).count() >= 50:
        raise HTTPException(429, "Too many invitations in the last hour. Please try again later.")
    everywhere = role_permissions(body.role, custom_roles(db, [org_id]))[1]
    if not everywhere and not body.projects and body.role != "customer" and a.projects:
        raise HTTPException(422, "Choose at least one project. This role only works on assigned projects.")
    link = {k: getattr(body, k) for k in ("contractor_id", "employee_id", "customer_id") if getattr(body, k)}
    for key, model in (("contractor_id", biz.Contractor), ("employee_id", biz.Employee), ("customer_id", biz.Customer)):
        if key in link and not db.query(model.id).filter(model.id == link[key], model.org_id == org_id, model.user_id.is_(None)).first():
            raise HTTPException(422, "That record is not available to link.")
    db.query(OrgInvite).filter(OrgInvite.org_id == org_id, OrgInvite.email == body.email, OrgInvite.status == "pending").update({"status": "revoked"})
    i = OrgInvite(org_id=org_id, email=body.email, role=body.role, title=body.title.strip(), department=body.department.strip(),
                  projects=check_projects(db, a, body.projects, body.role), grants=sorted(body.grants), link=link, invited_by=user.id)
    token = svc.new_token(i)
    db.add(i)
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        notify(db, [existing.id], kind="invite", title=f"You are invited to {a.org.name}", body=f"{user.full_name} invited you as {label.lower()}.", link="notifications")
    audit(db, user, "Person invited", "People", None, f"{body.email} as {label}", "Invitation", org_id=org_id)
    db.commit()
    svc.email_invite(i, token, a.org, user, label)
    db.commit()
    return invite_out(i, custom_roles(db, [org_id]))


def _invite(db: Session, org_id: int, invite_id: int) -> OrgInvite:
    i = db.query(OrgInvite).filter(OrgInvite.id == invite_id, OrgInvite.org_id == org_id).first()
    if not i:
        raise HTTPException(404, "Invitation not found.")
    return i


@router.post("/orgs/{org_id}/invites/{invite_id}/resend")
def resend_invite(org_id: int, invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("users.manage")
    i = _invite(db, org_id, invite_id)
    if i.status == "accepted":
        raise HTTPException(409, "This invitation was already accepted.")
    label = check_role(db, a, i.role, i.grants or ())
    token = svc.new_token(i)
    audit(db, user, "Invitation sent again", "People", None, i.email, "Invitation", i.id, org_id=org_id)
    db.commit()
    svc.email_invite(i, token, a.org, user, label)
    db.commit()
    return invite_out(i, custom_roles(db, [org_id]))


@router.delete("/orgs/{org_id}/invites/{invite_id}")
def revoke_invite(org_id: int, invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org_access(db, user, org_id).require("users.manage")
    i = _invite(db, org_id, invite_id)
    if i.status == "pending":
        i.status = "revoked"
        audit(db, user, "Invitation withdrawn", "People", None, i.email, "Invitation", i.id, org_id=org_id)
        db.commit()
    return {"revoked": True}


@router.get("/org-invites/{token}")
def open_invite(token: str, db: Session = Depends(get_db)):
    """What the person sees before signing in. Only someone holding the link gets here."""
    if not lookup_limiter.hit(token[:12]):
        raise HTTPException(429, "Too many attempts. Please try again later.")
    i = svc.find_invite(db, token)
    org, inviter = db.get(Organisation, i.org_id), db.get(User, i.invited_by)
    names = [n for n, in db.query(Project.name).filter(Project.id.in_([p["project_id"] for p in i.projects or []]))]
    return {"email": i.email, "organisation": org.name, "invited_by": inviter.full_name, "role_label": role_label(i.role, custom_roles(db, [i.org_id])), "title": i.title,
            "projects": names, "expires_at": i.expires_at, "has_account": bool(db.query(User.id).filter(User.email == i.email, User.is_verified.is_(True)).first())}


@router.post("/org-invites/{token}/accept")
def accept_invite(token: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = svc.accept(db, svc.find_invite(db, token), user)
    db.commit()
    return {"org_id": m.org_id}


@router.get("/my-invites")
def my_invites(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Invitations to the signed-in, verified address. They can be accepted here without the email."""
    rows = (db.query(OrgInvite, Organisation, User).join(Organisation, Organisation.id == OrgInvite.org_id).join(User, User.id == OrgInvite.invited_by)
            .filter(OrgInvite.email == user.email, OrgInvite.status == "pending", OrgInvite.expires_at > utcnow()).all())
    custom = custom_roles(db, [o.id for _, o, _ in rows])
    return [{"id": i.id, "organisation": o.name, "invited_by": u.full_name, "role_label": role_label(i.role, custom), "expires_at": i.expires_at} for i, o, u in rows]


@router.post("/my-invites/{invite_id}/{answer}")
def answer_invite(invite_id: int, answer: Literal["accept", "decline"], db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = db.query(OrgInvite).filter(OrgInvite.id == invite_id, OrgInvite.email == user.email, OrgInvite.status == "pending", OrgInvite.expires_at > utcnow()).first()
    if not i:
        raise HTTPException(404, "This invitation is no longer valid. Ask for a new one.")
    org_id = i.org_id
    if answer == "accept":
        svc.accept(db, i, user)
    else:
        i.status = "declined"
    db.commit()
    return {"org_id": org_id}


# ------------------------------------------------------------------ activity
@router.get("/orgs/{org_id}/activity")
def activity(org_id: int, project_id: int | None = None, module: str | None = None, q: str | None = Query(None, max_length=100), before: datetime | None = None,
             limit: int = Query(40, ge=1, le=200), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Organisation-wide for those who may see it, otherwise the projects where the person may, and always one's own actions."""
    a = org_access(db, user, org_id)
    if project_id is not None:
        a.require("audit.view", project_id)
        rows = db.query(AuditLog).filter(AuditLog.project_id == project_id)
    else:
        allowed = [AuditLog.project_id.in_(a.project_ids("audit.view")), (AuditLog.user_id == user.id) & (AuditLog.org_id == org_id)]
        if a.can("audit.view"):
            allowed.append(AuditLog.org_id == org_id)
        rows = db.query(AuditLog).filter(or_(*allowed))
    if module:
        rows = rows.filter(AuditLog.module == module)
    if q:
        rows = rows.filter(or_(AuditLog.action.ilike(f"%{q}%"), AuditLog.description.ilike(f"%{q}%"), AuditLog.user_name.ilike(f"%{q}%")))
    if before:
        rows = rows.filter(AuditLog.created_at < before.replace(tzinfo=None))
    names = {i: m.project.name for i, m in a.projects.items()}
    return [{"id": r.id, "user": r.user_name, "action": r.action, "module": r.module, "project_id": r.project_id, "project_name": names.get(r.project_id), "entity": r.entity_type,
             "entity_id": r.entity_id, "description": r.description, "old": r.old_value, "new": r.new_value, "at": r.created_at}
            for r in rows.order_by(AuditLog.id.desc()).limit(limit)]
