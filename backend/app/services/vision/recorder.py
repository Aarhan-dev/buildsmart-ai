"""Turns confirmed tracker events into stored violations with evidence."""
import io
from datetime import timedelta

from PIL import Image
from sqlalchemy.orm import Session

from backend.app.models.models import Project
from backend.app.models.safety import ProjectProfile, SiteCamera, Violation
from backend.app.services import storage
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import raise_violation
from backend.app.services.vision.monitor import Event, nearby

DEFAULTS = {"confirm_frames": 3, "cooldown_minutes": 10, "sample_seconds": 1.0, "retention_days": 365}


def monitoring_config(profile: ProjectProfile) -> dict:
    return {**DEFAULTS, **{k: v for k, v in (profile.monitoring or {}).items() if v is not None}}


def required_ppe(profile: ProjectProfile) -> list[str]:
    return list((profile.safety or {}).get("required_ppe", ["helmet", "vest"]))


def average(v: Violation, score: float) -> float:
    """The mean over all frames that showed it. The best single frame would promise more than the model can keep."""
    n = max(v.occurrences or 1, 1)
    return round(((v.confidence or score) * n + score) / (n + 1), 3)


def jpeg(image: Image.Image, max_side: int = 1280, quality: int = 85) -> bytes:
    im = image.copy()
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def store_evidence(project_id: int, image: Image.Image) -> str:
    """The frame as captured. Boxes are kept as data, never drawn over the original."""
    return storage.save(storage.new_key(project_id, "evidence", "jpg"), jpeg(image))


def record_camera_events(db: Session, camera: SiteCamera, profile: ProjectProfile, events: list[Event], image: Image.Image,
                         result: dict, source: str) -> list[Violation]:
    """Camera sources: match against recent records so restarts and re-entries do not duplicate."""
    if not events:
        return []
    now = utcnow()
    cooldown = timedelta(minutes=float(monitoring_config(profile)["cooldown_minutes"]))
    created, evidence = [], None
    for e in events:
        recent = (db.query(Violation)
                  .filter(Violation.camera_id == camera.id, Violation.category == e.category,
                          Violation.last_seen_at >= now - cooldown, Violation.status != "closed")
                  .order_by(Violation.id.desc()).limit(20).all())
        existing = next((v for v in recent if v.boxes and nearby(v.boxes[0]["last"], e.box)), None)
        if existing:
            existing.confidence = average(existing, e.score)
            existing.occurrences += 1
            existing.last_seen_at = now
            existing.boxes = [{**existing.boxes[0], "last": e.box}]
            continue
        evidence = evidence or store_evidence(camera.project_id, image)
        v = raise_violation(
            db, project=db.get(Project, camera.project_id), safety_config=profile.safety, camera_id=camera.id, source=source,
            category=e.category, status="needs_review", work_zone=camera.work_zone, confidence=e.score, people_count=1,
            occurrences=e.frames, verified_frames=e.frames, model_version=result["model_version"],
            boxes=[{"bbox": e.box, "last": e.box}], evidence_key=evidence, first_seen_at=now, last_seen_at=now,
            description=f"Zone: {e.zone['name']}" if e.category == "restricted_zone" and e.zone else "",
            **({"severity": e.zone["severity"]} if e.category == "restricted_zone" and e.zone and e.zone.get("severity") else {}))
        created.append(v)
    db.commit()
    return created
