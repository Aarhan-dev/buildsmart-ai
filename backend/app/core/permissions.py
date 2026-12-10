"""
Project-level access control.

Every project-scoped route must obtain its project through `project_access` (or filter a
list with `accessible_project_ids`). Non-members get 404 so ids cannot be probed.
"""
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.models.models import Project, User
from backend.app.models.safety import ProjectMember, ProjectProfile, Violation

ROLES = {
    "owner": "Project owner",
    "admin": "Administrator",
    "builder": "Builder / developer",
    "project_manager": "Project manager",
    "site_engineer": "Site engineer",
    "safety_officer": "Safety officer",
    "site_supervisor": "Site supervisor",
    "contractor": "Contractor",
    "inspector": "Inspection personnel",
    "viewer": "Viewer",
}
ASSIGNABLE_ROLES = [r for r in ROLES if r != "owner"]

_MANAGERS = {"owner", "admin", "project_manager"}
_SAFETY = _MANAGERS | {"safety_officer"}
_SITE = _SAFETY | {"site_engineer"}
_ALL = set(ROLES)

CAPABILITIES: dict[str, set[str]] = {
    "project.edit": _MANAGERS,
    "project.delete": {"owner"},
    "members.manage": {"owner", "admin"},
    # Contractors work from assigned violations; they do not get live footage of other crews.
    "cameras.view": _ALL - {"contractor"},
    "cameras.manage": _SITE,
    "monitoring.run": _SITE | {"site_supervisor", "inspector"},
    "violations.report": _ALL - {"viewer"},
    "violations.comment": _ALL - {"viewer"},
    "violations.review": _SITE,
    "violations.assign": _SITE,
    "violations.resolve": _SITE | {"site_supervisor", "contractor"},
    "violations.verify": {"owner", "admin", "safety_officer"},
    "inspections.manage": _SITE,
    "inspections.perform": _SITE | {"site_supervisor", "inspector"},
    "reports.view": _ALL - {"site_supervisor"},
    "audit.view": _MANAGERS,
}


def capabilities_for(role: str) -> list[str]:
    return sorted(c for c, roles in CAPABILITIES.items() if role in roles)


@dataclass
class Access:
    project: Project
    profile: ProjectProfile
    role: str
    work_zones: list[str]
    user: User

    def can(self, capability: str) -> bool:
        return self.role in CAPABILITIES[capability]

    def require(self, capability: str) -> "Access":
        if not self.can(capability):
            raise HTTPException(403, f"Your role on this project ({ROLES[self.role].lower()}) does not allow this action.")
        return self


def project_access(db: Session, user: User, project_id: int, capability: str | None = None) -> Access:
    row = (
        db.query(Project, ProjectProfile, ProjectMember)
        .join(ProjectProfile, ProjectProfile.project_id == Project.id)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(Project.id == project_id, ProjectMember.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(404, "Project not found.")
    access = Access(row[0], row[1], row[2].role, row[2].work_zones or [], user)
    return access.require(capability) if capability else access


def memberships(db: Session, user: User) -> list[ProjectMember]:
    return (
        db.query(ProjectMember)
        .join(ProjectProfile, ProjectProfile.project_id == ProjectMember.project_id)
        .filter(ProjectMember.user_id == user.id, ProjectProfile.archived_at.is_(None))
        .all()
    )


def accessible_project_ids(db: Session, user: User, capability: str | None = None) -> list[int]:
    return [m.project_id for m in memberships(db, user)
            if capability is None or m.role in CAPABILITIES[capability]]


def visible_violations(db: Session, user: User, project_id: int | None = None):
    """Violations this user may see. Contractors: only their own assignments and work zones."""
    members = memberships(db, user)
    if project_id is not None:
        project_access(db, user, project_id)
        members = [m for m in members if m.project_id == project_id]
    full = [m.project_id for m in members if m.role != "contractor"]
    clauses = [Violation.project_id.in_(full)]
    for m in members:
        if m.role == "contractor":
            mine = or_(Violation.assigned_to == user.id, Violation.reported_by == user.id)
            if m.work_zones:
                mine = or_(mine, Violation.work_zone.in_(m.work_zones))
            clauses.append((Violation.project_id == m.project_id) & mine)
    return db.query(Violation).filter(or_(*clauses))


def project_user_ids(db: Session, project_id: int, capability: str | None = None) -> list[int]:
    rows = db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()
    return [m.user_id for m in rows if capability is None or m.role in CAPABILITIES[capability]]
