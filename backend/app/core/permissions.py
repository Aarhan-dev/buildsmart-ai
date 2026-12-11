"""
Who may do what, worked out on the server for every request.

  organisation  `org_access(db, user, org_id)`   membership, role and permissions in an organisation
  project       `project_access(db, user, id)`   the same for one project

People outside an organisation or project get 404, so ids cannot be probed. A role that acts in every
project comes from the organisation; otherwise the role held in that project counts, and someone can be
project manager on one and read-only on another.
"""
from contextvars import ContextVar
from dataclasses import dataclass, field

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.database import REQUEST_CACHE
from backend.app.core.roles import SYSTEM_ROLES, expand
from backend.app.models.models import Project, User
from backend.app.models.org import Organisation, OrgMember, OrgRole
from backend.app.models.safety import ProjectMember, ProjectProfile, Violation

NO_PERMISSION = "Your role does not allow this."
_chosen: ContextVar = ContextVar("organisation", default=None)


def use_org(value: str | None) -> None:
    """The organisation open in the browser, from the X-Org header. It only narrows what the person can already see."""
    _chosen.set(int(value) if value and value.isdigit() and len(value) < 10 else None)


# ------------------------------------------------------------------ roles
def custom_roles(db: Session, org_ids) -> dict[str, OrgRole]:
    ids = {i for i in org_ids if i}
    return {f"custom:{r.id}": r for r in db.query(OrgRole).filter(OrgRole.org_id.in_(ids))} if ids else {}


def role_label(role: str, custom: dict | None = None) -> str:
    if role in SYSTEM_ROLES:
        return SYSTEM_ROLES[role][0]
    found = (custom or {}).get(role)
    return found.name if found else "Removed role"


def role_permissions(role: str, custom: dict | None = None) -> tuple[set[str], bool]:
    """(permissions, acts in every project). A role that no longer exists gives nothing."""
    if role in SYSTEM_ROLES:
        return set(SYSTEM_ROLES[role][2]), SYSTEM_ROLES[role][1]
    found = (custom or {}).get(role)
    return (expand(found.permissions), bool(found.all_projects)) if found else (set(), False)


# ------------------------------------------------------------------ what a user belongs to
@dataclass
class Membership:
    """A person's standing in one project."""
    project: Project
    profile: ProjectProfile
    role: str
    label: str
    work_zones: list[str]
    perms: set[str]

    @property
    def project_id(self) -> int:
        return self.project.id


@dataclass
class OrgAccess:
    user: User
    org: Organisation
    member: OrgMember
    role: str
    label: str
    everywhere: bool                     # the role acts in every project
    perms: set[str]                      # organisation-wide permissions (empty unless `everywhere`)
    role_perms: set[str]                 # what the role holds, wherever it applies
    projects: dict[int, Membership] = field(default_factory=dict)  # not archived

    def can(self, perm: str, project_id: int | None = None) -> bool:
        """Without a project: organisation records, which only organisation-wide roles may touch."""
        if project_id is None:
            return perm in self.perms
        p = self.projects.get(project_id)
        return bool(p and perm in p.perms)

    def can_somewhere(self, perm: str) -> bool:
        """For shared lists such as vendors: holding the permission in any project is enough."""
        return perm in self.perms or any(perm in p.perms for p in self.projects.values())

    def require(self, perm: str, project_id: int | None = None) -> None:
        if project_id is not None and project_id not in self.projects:
            raise HTTPException(404, "Project not found.")
        if not self.can(perm, project_id):
            raise HTTPException(403, NO_PERMISSION)

    def require_somewhere(self, perm: str) -> None:
        if not self.can_somewhere(perm):
            raise HTTPException(403, NO_PERMISSION)

    def project_ids(self, *perms: str) -> list[int]:
        """Projects where the person holds any of these permissions."""
        return [i for i, p in self.projects.items() if not perms or p.perms & set(perms)]

    def everything(self) -> set[str]:
        return self.perms.union(*(p.perms for p in self.projects.values()))


def _load(db: Session, user: User) -> dict[int, OrgAccess]:
    rows = (db.query(OrgMember, Organisation).join(Organisation, Organisation.id == OrgMember.org_id)
            .filter(OrgMember.user_id == user.id, OrgMember.status == "active").all())
    if not rows:
        return {}
    ids = [m.org_id for m, _ in rows]
    projects = (db.query(Project, ProjectProfile, ProjectMember).join(ProjectProfile, ProjectProfile.project_id == Project.id)
                .outerjoin(ProjectMember, (ProjectMember.project_id == Project.id) & (ProjectMember.user_id == user.id))
                .filter(ProjectProfile.org_id.in_(ids), ProjectProfile.archived_at.is_(None)).order_by(Project.created_at.desc(), Project.id.desc()).all())
    roles = {m.role for m, _ in rows} | {pm.role for _, _, pm in projects if pm}
    custom = custom_roles(db, ids) if any(r.startswith("custom:") for r in roles) else {}
    out = {}
    for member, organisation in rows:
        perms, everywhere = role_permissions(member.role, custom)
        perms = (perms | expand(member.grants)) - set(member.revokes or ())
        a = OrgAccess(user, organisation, member, member.role, role_label(member.role, custom), everywhere, perms if everywhere else set(), perms)
        for project, profile, pm in projects:
            if profile.org_id != organisation.id or not (pm or everywhere):
                continue
            role = pm.role if pm and not (everywhere and member.role in ("owner", "admin")) else member.role
            held = role_permissions(role, custom)[0] if role != member.role else set(perms)
            if pm and role != member.role:  # personal additions and limits follow the person into projects
                held = (held | expand(member.grants)) - set(member.revokes or ())
            if everywhere:
                held |= perms
            a.projects[project.id] = Membership(project, profile, role, role_label(role, custom), (pm.work_zones or []) if pm else [], held)
        out[organisation.id] = a
    return out


def my_orgs(db: Session, user: User) -> dict[int, OrgAccess]:
    """Asked for once per request; any change to the data drops the remembered answer."""
    remembered = db.info.get(REQUEST_CACHE)  # only set for request sessions, see database.get_db
    if remembered is None:
        return _load(db, user)
    if user.id not in remembered:
        remembered[user.id] = _load(db, user)
    return remembered[user.id]


def org_access(db: Session, user: User, org_id: int) -> OrgAccess:
    a = my_orgs(db, user).get(org_id)
    if not a:
        raise HTTPException(404, "Organisation not found.")
    return a


# ------------------------------------------------------------------ one project
@dataclass
class Access:
    project: Project
    profile: ProjectProfile
    role: str
    work_zones: list[str]
    user: User
    label: str = ""
    perms: set[str] = field(default_factory=set)

    def can(self, capability: str) -> bool:
        return capability in self.perms

    def require(self, capability: str) -> "Access":
        if not self.can(capability):
            raise HTTPException(403, f"Your role on this project ({self.label.lower()}) does not allow this action.")
        return self


def _membership(db: Session, user: User, project_id: int) -> Membership | None:
    return next((a.projects[project_id] for a in my_orgs(db, user).values() if project_id in a.projects), None)


def project_access(db: Session, user: User, project_id: int, capability: str | None = None) -> Access:
    m = _membership(db, user, project_id)
    if not m:
        raise HTTPException(404, "Project not found.")
    access = Access(m.project, m.profile, m.role, m.work_zones, user, m.label, m.perms)
    return access.require(capability) if capability else access


def memberships(db: Session, user: User, org_id: int | None = None) -> list[Membership]:
    org_id = org_id or _chosen.get()
    return [m for a in my_orgs(db, user).values() if org_id is None or a.org.id == org_id
            for m in a.projects.values()]


def accessible_project_ids(db: Session, user: User, capability: str | None = None) -> list[int]:
    return [m.project_id for m in memberships(db, user) if capability is None or capability in m.perms]


def visible_violations(db: Session, user: User, project_id: int | None = None):
    """Violations this user may see. Contractors: only their own assignments and work zones."""
    members = memberships(db, user)
    if project_id is not None:
        project_access(db, user, project_id)
        members = [m for m in members if m.project_id == project_id]
    # Someone who may only report still sees what they reported.
    own = [m.project_id for m in members if "violations.view" not in m.perms and "violations.report" in m.perms]
    members = [m for m in members if "violations.view" in m.perms]
    clauses = [Violation.project_id.in_([m.project_id for m in members if m.role != "contractor"])]
    if own:
        clauses.append(Violation.project_id.in_(own) & (Violation.reported_by == user.id))
    for m in members:
        if m.role == "contractor":
            mine = or_(Violation.assigned_to == user.id, Violation.reported_by == user.id)
            if m.work_zones:
                mine = or_(mine, Violation.work_zone.in_(m.work_zones))
            clauses.append((Violation.project_id == m.project_id) & mine)
    return db.query(Violation).filter(or_(*clauses))


# ------------------------------------------------------------------ the other direction: who can act in a project
def project_people(db: Session, project_id: int) -> dict[int, tuple[str, set[str]]]:
    """user id -> (role, permissions) of everyone with access to a project."""
    org_id = db.query(ProjectProfile.org_id).filter(ProjectProfile.project_id == project_id).scalar()
    rows = (db.query(OrgMember, ProjectMember.role)
            .outerjoin(ProjectMember, (ProjectMember.user_id == OrgMember.user_id) & (ProjectMember.project_id == project_id))
            .filter(OrgMember.org_id == org_id, OrgMember.status == "active").all())
    custom = custom_roles(db, [org_id]) if any((m.role + (r or "")).find("custom:") >= 0 for m, r in rows) else {}
    out = {}
    for m, project_role in rows:
        perms, everywhere = role_permissions(m.role, custom)
        if project_role:
            perms = role_permissions(project_role, custom)[0] | (perms if everywhere else set())
        elif not everywhere:
            continue
        out[m.user_id] = (project_role or m.role, (perms | expand(m.grants)) - set(m.revokes or ()))
    return out


def member_permissions(m: OrgMember, custom: dict) -> set[str]:
    """What someone's role in the organisation allows, with their personal additions and removals."""
    return (role_permissions(m.role, custom)[0] | expand(m.grants)) - set(m.revokes or ())


def project_user_ids(db: Session, project_id: int, capability: str | None = None) -> list[int]:
    return [u for u, (_, perms) in project_people(db, project_id).items() if capability is None or capability in perms]


def place(location: str | None) -> str:
    """Earlier versions stored these words when no address was given."""
    return "" if location == "Not specified" else location or ""


def names_of(db: Session, key, label, ids) -> dict:
    """id -> name. Asks the database only when there is something to look up."""
    ids = {i for i in ids if i}
    return dict(db.query(key, label).filter(key.in_(ids)).all()) if ids else {}
