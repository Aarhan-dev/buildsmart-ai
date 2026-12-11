"""Violation catalogue, creation, history and notifications."""
import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.app.core.permissions import project_user_ids
from backend.app.models.models import Project, User
from backend.app.models.safety import UserNotification, Violation, ViolationEvent
from backend.app.services import storage
from backend.app.services.otp_service import utcnow

logger = logging.getLogger("safesite.safety")

SEVERITIES = ["low", "medium", "high", "critical"]

# detection: "ai"     raised automatically, always as "needs review"
#            "manual" no validated model exists: people report it, nothing is detected
CATALOG: dict[str, dict] = {
    "missing_helmet":    {"label": "Missing helmet", "severity": "high", "detection": "ai", "ppe": "helmet"},
    "missing_vest":      {"label": "Missing high-visibility vest", "severity": "medium", "detection": "ai", "ppe": "vest"},
    "missing_gloves":    {"label": "Missing gloves", "severity": "medium", "detection": "ai", "ppe": "gloves"},
    "missing_goggles":   {"label": "Missing eye protection", "severity": "medium", "detection": "ai", "ppe": "goggles"},
    "missing_boots":     {"label": "Missing safety boots", "severity": "medium", "detection": "ai", "ppe": "boots"},
    "restricted_zone":   {"label": "Person in restricted zone", "severity": "high", "detection": "ai"},
    "missing_harness":   {"label": "Missing fall-arrest harness", "severity": "critical", "detection": "manual"},
    "fall_hazard":       {"label": "Unprotected edge or opening", "severity": "critical", "detection": "manual"},
    "unsafe_scaffold":   {"label": "Unsafe scaffolding", "severity": "critical", "detection": "manual"},
    "ladder_misuse":     {"label": "Unsafe ladder use", "severity": "high", "detection": "manual"},
    "machinery_proximity": {"label": "Too close to machinery", "severity": "critical", "detection": "manual"},
    "lifting_operation": {"label": "Unsafe lifting operation", "severity": "critical", "detection": "manual"},
    "excavation":        {"label": "Unsafe excavation", "severity": "critical", "detection": "manual"},
    "electrical":        {"label": "Electrical hazard", "severity": "critical", "detection": "manual"},
    "fire_smoke":        {"label": "Fire or smoke", "severity": "critical", "detection": "manual"},
    "housekeeping":      {"label": "Poor housekeeping or blocked access", "severity": "low", "detection": "manual"},
    "other":             {"label": "Other hazard", "severity": "medium", "detection": "manual"},
}
PPE_CATEGORY = {v["ppe"]: k for k, v in CATALOG.items() if "ppe" in v}

# Status -> (action -> (next status, capability))
TRANSITIONS: dict[str, dict[str, tuple[str, str]]] = {
    "needs_review": {
        "confirm": ("confirmed", "violations.review"),
        "reject": ("false_positive", "violations.review"),
        "inspect": ("needs_inspection", "violations.review"),
    },
    "needs_inspection": {
        "confirm": ("confirmed", "violations.review"),
        "reject": ("false_positive", "violations.review"),
    },
    "false_positive": {"reopen": ("needs_review", "violations.review")},
    "confirmed": {"assign": ("assigned", "violations.assign"), "resolve": ("resolved", "violations.resolve")},
    "assigned": {"assign": ("assigned", "violations.assign"), "resolve": ("resolved", "violations.resolve")},
    "resolved": {"close": ("closed", "violations.verify"), "return": ("assigned", "violations.verify")},
    "closed": {"reopen": ("confirmed", "violations.verify")},
}
UNRESOLVED = ["needs_review", "needs_inspection", "confirmed", "assigned"]
ACTION_REQUIRED = ["confirmed", "assigned"]


def default_severity(category: str, safety_config: dict) -> str:
    return (safety_config or {}).get("severity_overrides", {}).get(category) or CATALOG[category]["severity"]


def add_event(v: Violation, actor: User | None, action: str, *, from_status=None, to_status=None, note=None,
              attachment_key=None) -> None:
    v.events.append(ViolationEvent(
        actor_id=actor.id if actor else None, actor_name=actor.full_name if actor else "SafeSite AI",
        action=action, from_status=from_status, to_status=to_status, note=note, attachment_key=attachment_key))


def notify(db: Session, user_ids, *, kind: str, title: str, body: str = "", project_id=None, violation: Violation | None = None,
           exclude: int | None = None, org_id: int | None = None, link: str | None = None) -> None:
    for uid in set(user_ids) - {exclude, None}:
        db.add(UserNotification(user_id=uid, org_id=org_id, link=link, project_id=project_id or (violation.project_id if violation else None),
                                violation_id=violation.id if violation else None, kind=kind,
                                severity=violation.severity if violation else None, title=title[:200], body=body))


def raise_violation(db: Session, *, project: Project, safety_config: dict, actor: User | None = None, **fields) -> Violation:
    """Create a violation with its first history entry and tell the people who review it."""
    category = fields["category"]
    fields.setdefault("severity", default_severity(category, safety_config))
    v = Violation(project_id=project.id, **fields)
    db.add(v)
    add_event(v, actor, "reported" if actor else "detected", to_status=v.status or "needs_review", note=fields.get("description") or None)
    db.flush()
    label = CATALOG[category]["label"]
    if fields.get("job_id"):
        return v  # an analysed file sends one summary, see jobs.py
    verb = "reported" if actor else "possible detection"
    notify(db, project_user_ids(db, project.id, "violations.review"), kind="violation",
           title=f"{label}: {verb}", body=f"{project.name}" + (f", {v.work_zone}" if v.work_zone else ""), violation=v,
           exclude=actor.id if actor else None)
    return v


def flag_overdue(db: Session) -> int:
    """Notify once per violation whose corrective action has passed its due date."""
    rows = db.query(Violation).filter(Violation.status.in_(ACTION_REQUIRED), Violation.due_date < utcnow(),
                                      Violation.overdue_notified_at.is_(None)).limit(200).all()
    for v in rows:
        v.overdue_notified_at = utcnow()
        add_event(v, None, "overdue", from_status=v.status, to_status=v.status, note="The due date passed without a resolution.")
        notify(db, [v.assigned_to, *project_user_ids(db, v.project_id, "violations.verify")], kind="overdue",
               title=f"Overdue: {CATALOG[v.category]['label']}", body="Corrective action has passed its due date.", violation=v)
    db.commit()
    return len(rows)


def purge_expired_evidence(db: Session) -> int:
    """Delete images of finished violations once the project's retention period has passed."""
    from backend.app.models.safety import MediaJob, ProjectProfile
    purged = 0
    for profile in db.query(ProjectProfile).all():
        days = int((profile.monitoring or {}).get("retention_days") or 365)
        cutoff = utcnow() - timedelta(days=days)
        old = db.query(Violation).filter(Violation.project_id == profile.project_id, Violation.created_at < cutoff,
                                         Violation.status.in_(["closed", "false_positive"]),
                                         Violation.evidence_key.isnot(None)).limit(500).all()
        for v in old:
            storage.delete(v.evidence_key)
            v.evidence_key, v.evidence_purged_at = None, utcnow()
            add_event(v, None, "evidence_deleted", from_status=v.status, to_status=v.status,
                      note=f"Image removed after the {days}-day retention period.")
            purged += 1
        for job in db.query(MediaJob).filter(MediaJob.project_id == profile.project_id, MediaJob.created_at < cutoff,
                                             MediaJob.media_key.isnot(None)).limit(200).all():
            storage.delete(job.media_key)
            job.media_key = None
            purged += 1
    db.commit()
    return purged
