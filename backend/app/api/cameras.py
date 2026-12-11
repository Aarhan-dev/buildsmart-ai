"""Cameras: management, connection tests, live frames. Stream addresses never leave the server."""
import io
import threading
import time
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.permissions import accessible_project_ids, project_access, visible_violations
from backend.app.core.security import get_current_user
from backend.app.models.models import Project, User
from backend.app.models.safety import ProjectProfile, SiteCamera, Violation
from backend.app.services import camera_urls, cctv
from backend.app.services.audit import audit
from backend.app.services.otp_service import SlidingWindowLimiter, utcnow
from backend.app.services.vision.detector import load_image
from backend.app.services.vision.monitor import Tracker, analyse, public_workers
from backend.app.services.vision.recorder import monitoring_config, record_camera_events, required_ppe

router = APIRouter(prefix="/cameras", tags=["Cameras"])
STALE_AFTER = timedelta(seconds=45)
MAX_FRAME_BYTES = 3 * 1024 * 1024
test_limiter = SlidingWindowLimiter(20, 600)


class Zone(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    severity: Literal["low", "medium", "high", "critical"] = "high"
    polygon: list[tuple[float, float]] = Field(min_length=3, max_length=40)


class CameraIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field("", max_length=2000)
    location: str = Field("", max_length=200)
    work_zone: str | None = Field(None, max_length=120)
    source_type: Literal["webcam", "rtsp", "http"]
    stream_url: str | None = Field(None, max_length=1000)
    username: str | None = Field(None, max_length=200)
    password: str | None = Field(None, max_length=200)


class CameraCreate(CameraIn):
    project_id: int


class CameraPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    description: str | None = Field(None, max_length=2000)
    location: str | None = Field(None, max_length=200)
    work_zone: str | None = Field(None, max_length=120)
    stream_url: str | None = Field(None, max_length=1000)
    username: str | None = Field(None, max_length=200)
    password: str | None = Field(None, max_length=200)
    zones: list[Zone] | None = Field(None, max_length=20)


class StreamTest(BaseModel):
    source_type: Literal["rtsp", "http"]
    stream_url: str = Field(max_length=1000)
    username: str | None = None
    password: str | None = None


def new_camera(body: CameraIn, project_id: int, user_id: int) -> SiteCamera:
    cam = SiteCamera(project_id=project_id, name=body.name.strip(), description=body.description, location=body.location,
                     work_zone=body.work_zone or None, source_type=body.source_type, created_by=user_id)
    if body.source_type != "webcam":
        if not body.stream_url:
            raise HTTPException(422, f"Enter the stream address for {body.name}.")
        url, cam.stream_host = camera_urls.build(body.source_type, body.stream_url, body.username, body.password)
        cam.stream_url_enc = camera_urls.encrypt(url)
    return cam


def effective_status(cam: SiteCamera) -> str:
    """Never report a camera as online without a recent frame."""
    if cam.status == "online" and (not cam.last_seen_at or utcnow() - cam.last_seen_at > STALE_AFTER):
        return "offline"
    return cam.status


def serialize(cam: SiteCamera, manager: bool = True) -> dict:
    """`manager`: whoever may edit the camera also sees which host it connects to."""
    status = effective_status(cam)
    return {"id": cam.id, "project_id": cam.project_id, "name": cam.name, "description": cam.description, "location": cam.location,
            "work_zone": cam.work_zone, "source_type": cam.source_type, "stream_host": cam.stream_host if manager else None, "zones": cam.zones or [],
            "status": status, "live": status == "online" and (cam.monitoring or cam.source_type == "webcam"),
            "status_detail": cam.status_detail if status != "online" else None, "monitoring": cam.monitoring,
            "last_seen_at": cam.last_seen_at, "last_tested_at": cam.last_tested_at, "created_at": cam.created_at}


def get_camera(db: Session, user: User, camera_id: int, capability: str = "cameras.view") -> SiteCamera:
    cam = db.query(SiteCamera).filter(SiteCamera.id == camera_id, SiteCamera.removed_at.is_(None)).first()
    if not cam:
        raise HTTPException(404, "Camera not found.")
    try:
        project_access(db, user, cam.project_id, capability)
    except HTTPException as e:
        if e.status_code == 404:
            raise HTTPException(404, "Camera not found.")
        raise
    return cam


@router.get("")
def list_cameras(project_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if project_id is not None:
        project_access(db, user, project_id, "cameras.view")
        ids = [project_id]
    else:
        ids = accessible_project_ids(db, user, "cameras.view")
    cams = db.query(SiteCamera).filter(SiteCamera.project_id.in_(ids), SiteCamera.removed_at.is_(None)).order_by(SiteCamera.name).all()
    since = utcnow() - timedelta(days=7)
    from sqlalchemy import func
    counts = dict(visible_violations(db, user).filter(Violation.camera_id.in_([c.id for c in cams]), Violation.created_at >= since)
                  .with_entities(Violation.camera_id, func.count()).group_by(Violation.camera_id).all())
    manages = set(accessible_project_ids(db, user, "cameras.manage"))
    return [serialize(c, c.project_id in manages) | {"detections_7d": counts.get(c.id, 0)} for c in cams]


@router.post("", status_code=201)
def add_camera(body: CameraCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project_access(db, user, body.project_id, "cameras.manage")
    cam = new_camera(body, body.project_id, user.id)
    db.add(cam)
    audit(db, user, "Camera added", "Cameras", body.project_id, cam.name)
    db.commit()
    return serialize(cam)


def _test(url: str, user: User) -> dict:
    if not test_limiter.hit(str(user.id)):
        raise HTTPException(429, "Too many connection tests. Please wait a few minutes.")
    import base64
    try:
        r = cctv.test_connection(url)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "width": r["width"], "height": r["height"],
            "snapshot": "data:image/jpeg;base64," + base64.b64encode(r["snapshot"]).decode()}


@router.post("/test")
def test_stream(body: StreamTest, project_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Try an address before saving it (also used while registering a project)."""
    if project_id is not None:
        project_access(db, user, project_id, "cameras.manage")
    url, _ = camera_urls.build(body.source_type, body.stream_url, body.username, body.password)
    return _test(url, user)


@router.patch("/{camera_id}")
def edit_camera(camera_id: int, body: CameraPatch, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id, "cameras.manage")
    data = body.model_dump(exclude_unset=True)
    for key in ("name", "description", "location", "work_zone", "zones"):
        if key in data and (data[key] is not None or key == "work_zone"):
            setattr(cam, key, data[key] or None if key == "work_zone" else data[key])
    if data.get("stream_url"):
        if cam.source_type == "webcam":
            raise HTTPException(422, "A webcam has no stream address.")
        url, cam.stream_host = camera_urls.build(cam.source_type, data["stream_url"], data.get("username"), data.get("password"))
        cam.stream_url_enc, cam.status, cam.status_detail = camera_urls.encrypt(url), "untested", None
    elif data.get("password") or data.get("username"):
        raise HTTPException(422, "Enter the stream address again when you change the login.")
    audit(db, user, "Camera changed", "Cameras", cam.project_id, cam.name)
    db.commit()
    if data.get("stream_url") and cam.monitoring:
        cctv.stop(cam.id)
        cctv.start(cam.id)
    return serialize(cam)


@router.delete("/{camera_id}")
def remove_camera(camera_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id, "cameras.manage")
    cctv.stop(cam.id)
    # Past violations keep their camera name; the stream credentials are erased.
    cam.removed_at, cam.monitoring, cam.stream_url_enc, cam.status = utcnow(), False, None, "offline"
    audit(db, user, "Camera removed", "Cameras", cam.project_id, cam.name)
    db.commit()
    return {"removed": True}


@router.post("/{camera_id}/test")
def test_camera(camera_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id, "cameras.manage")
    if cam.source_type == "webcam":
        raise HTTPException(422, "Test a webcam by opening it in live monitoring.")
    try:
        result = _test(camera_urls.decrypt(cam.stream_url_enc), user)
    except ValueError as e:
        result = {"ok": False, "error": str(e)}
    cam.last_tested_at = utcnow()
    cam.status = "online" if result["ok"] else "error"
    cam.status_detail = result.get("error")
    if result["ok"]:
        cam.last_seen_at = utcnow()
    db.commit()
    return result | {"camera": serialize(cam)}


@router.post("/{camera_id}/monitoring")
def set_monitoring(camera_id: int, enabled: bool, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id, "monitoring.run")
    if cam.source_type == "webcam":
        raise HTTPException(422, "A webcam is monitored while its live view is open in a browser.")
    cam.monitoring = enabled
    if enabled:
        cam.status_detail = "Connecting."
    db.commit()
    if enabled:
        try:
            cctv.start(cam.id)
        except ValueError as e:
            cam.monitoring, cam.status_detail = False, None
            db.commit()
            raise HTTPException(409, str(e))
    else:
        cctv.stop(cam.id)
    audit(db, user, "Monitoring started" if enabled else "Monitoring stopped", "Cameras", cam.project_id, cam.name)
    db.commit()
    return serialize(cam)


@router.get("/{camera_id}/live")
def live_state(camera_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id)
    can_manage = project_access(db, user, cam.project_id).can("cameras.manage")
    latest = cctv.latest(cam.id)
    if not latest:
        return {"camera": serialize(cam, can_manage), "frame": None}
    import base64
    return {"camera": serialize(cam, can_manage), "frame": "data:image/jpeg;base64," + base64.b64encode(latest["jpeg"]).decode(),
            "workers": latest["workers"], "captured_at": latest["at"], "too_dark": latest["too_dark"], "confirm_frames": latest["confirm_frames"]}


# --------------------------------------------------------------------------- webcam frames
class _Session:
    def __init__(self, tracker):
        self.tracker, self.lock, self.used = tracker, threading.Lock(), time.monotonic()


_sessions: dict[tuple[int, int], _Session] = {}
_sessions_lock = threading.Lock()


def _read_frame(body: bytes):
    try:
        image = load_image(io.BytesIO(body))
    except Exception:  # noqa: BLE001
        raise HTTPException(415, "The camera frame could not be read.")
    if image.width * image.height > 12_000_000:
        raise HTTPException(413, "The camera frame is too large.")
    return image


@router.post("/{camera_id}/frames")
async def analyse_frame(camera_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """One JPEG from the browser's own camera. The client waits for each answer before sending the next."""
    body = await request.body()
    if not body or len(body) > MAX_FRAME_BYTES:
        raise HTTPException(413, "The camera frame is empty or too large.")
    from fastapi.concurrency import run_in_threadpool
    return await run_in_threadpool(_process_frame, camera_id, body, db, user)


def _process_frame(camera_id: int, body: bytes, db: Session, user: User) -> dict:
    cam = get_camera(db, user, camera_id, "monitoring.run")
    if cam.source_type != "webcam":
        raise HTTPException(422, "This camera is read by the server.")
    profile = db.get(ProjectProfile, cam.project_id)
    config = monitoring_config(profile)
    image = _read_frame(body)
    with _sessions_lock:
        now = time.monotonic()
        for key in [k for k, s in _sessions.items() if now - s.used > 120]:
            _sessions.pop(key)
        session = _sessions.setdefault((camera_id, user.id), _Session(Tracker(config["confirm_frames"], max_gap_s=8)))
        session.used = now
    with session.lock:
        result = analyse(image, cam.zones, required_ppe(profile))
        events = session.tracker.update(result, time.monotonic())
        created = record_camera_events(db, cam, profile, events, image, result, "live")
    cam.status, cam.last_seen_at, cam.status_detail = "online", utcnow(), None
    db.commit()
    return {"workers": public_workers(result), "too_dark": result["too_dark"], "confirm_frames": config["confirm_frames"],
            "new_violations": [{"id": v.id, "category": v.category, "severity": v.severity} for v in created]}


@router.post("/{camera_id}/stop")
def stop_webcam(camera_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cam = get_camera(db, user, camera_id, "monitoring.run")
    _sessions.pop((camera_id, user.id), None)
    if cam.source_type == "webcam":
        cam.status = "offline"
        db.commit()
    return serialize(cam)
