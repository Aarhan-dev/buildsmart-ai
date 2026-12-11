"""
Background media analysis and housekeeping.

Jobs live in the database, so a restart resumes them. One worker thread per process: video
analysis is CPU bound and a second one would only starve the API.
"""
import logging
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.models.models import Project
from backend.app.models.safety import MediaJob, ProjectProfile, SiteCamera
from backend.app.services import storage
from backend.app.core.permissions import project_user_ids
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import flag_overdue, notify, purge_expired_evidence, raise_violation
from backend.app.services.vision.detector import get_detector, load_image
from backend.app.services.vision.monitor import Tracker, analyse, findings, nearby, public_workers, rel, short
from backend.app.services.vision.recorder import average, monitoring_config, required_ppe, store_evidence

logger = logging.getLogger("safesite.jobs")
KEEP_FRAMES = 450  # moments of a video whose people can be looked at again
_wake = threading.Event()
_stop = threading.Event()
_thread: threading.Thread | None = None


class JobError(Exception):
    """Message is shown to the user."""


def submit() -> None:
    _wake.set()


def _zones(db: Session, job: MediaJob) -> list[dict]:
    camera = db.get(SiteCamera, job.camera_id) if job.camera_id else None
    return (camera.zones or []) if camera else []


def _raise(db, job, profile, project, **fields):
    return raise_violation(db, project=project, safety_config=profile.safety, job_id=job.id, camera_id=job.camera_id,
                           status="needs_review", work_zone=job.work_zone, people_count=1, **fields)


def process_image(db: Session, job: MediaJob) -> None:
    project, profile = db.get(Project, job.project_id), db.get(ProjectProfile, job.project_id)
    import io
    image = load_image(io.BytesIO(storage.read(job.media_key)))
    result = analyse(image, _zones(db, job), required_ppe(profile))
    evidence, raised = None, {}
    for w in result["workers"]:
        for category, score in findings(w).items():
            evidence = evidence or store_evidence(job.project_id, image)
            _raise(db, job, profile, project, source="photo", category=category, confidence=score, occurrences=1, verified_frames=1,
                   model_version=result["model_version"], boxes=[{"bbox": rel(w.box, image.size)}], evidence_key=evidence)
            raised[category] = raised.get(category, 0) + 1
    job.result = {"workers": public_workers(result), "too_dark": result["too_dark"], "brightness": result["brightness"],
                  "people": len(result["workers"]), "findings": raised, "model_version": result["model_version"],
                  "width": image.width, "height": image.height}


def process_video(db: Session, job: MediaJob) -> None:
    import cv2
    project, profile = db.get(Project, job.project_id), db.get(ProjectProfile, job.project_id)
    config, zones, ppe = monitoring_config(profile), _zones(db, job), required_ppe(profile)
    with tempfile.TemporaryDirectory() as tmp:
        path = storage.download(job.media_key, Path(tmp) / ("video" + Path(job.media_key).suffix))
        cap = cv2.VideoCapture(str(path))
        try:
            fps, total = cap.get(cv2.CAP_PROP_FPS) or 0, cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
            if not cap.isOpened() or fps <= 0:
                raise JobError("This video could not be read. Try exporting it as MP4 (H.264).")
            duration = total / fps if total > 0 else 0
            if duration > settings.MAX_VIDEO_MINUTES * 60:
                raise JobError(f"Videos can be up to {settings.MAX_VIDEO_MINUTES} minutes long.")
            step = max(1, round(fps * min(float(config["sample_seconds"]), 2.0) / 2))
            tracker = Tracker(config["confirm_frames"], max_gap_s=4.0)
            index, analysed, dark, peak_people = 0, 0, 0, 0
            open_findings: dict[tuple[int, str], object] = {}
            timeline, frames, every = [], [], 1
            last_saved = time.monotonic()
            while cap.grab():
                if index % step == 0:
                    ok, frame = cap.retrieve()
                    if not ok:
                        break
                    t = index / fps
                    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    result = analyse(image, zones, ppe)
                    analysed += 1
                    dark += result["too_dark"]
                    peak_people = max(peak_people, len(result["workers"]))
                    events = tracker.update(result, t + 0.001)
                    if (analysed - 1) % every == 0:
                        frames.append([round(t, 2), short(result)])
                        if len(frames) > 2 * KEEP_FRAMES:  # a long video: keep every second one from here on
                            frames, every = frames[::2], every * 2
                    for e in events:
                        v = open_findings.get((e.track_id, e.category))
                        if v is None:
                            # A worker who left the frame and came back close by is the same finding.
                            v = next((x for (tid, c), x in open_findings.items() if c == e.category
                                      and t - x.boxes[0]["t"] < 30 and nearby(x.boxes[0]["last"], e.box)
                                      and not any(k.id == tid and k.last_t > t - 0.01 for k in tracker.tracks)), None)
                        if v is None:
                            v = _raise(db, job, profile, project, source="video", category=e.category, confidence=e.score,
                                       occurrences=e.frames, verified_frames=e.frames, model_version=result["model_version"],
                                       boxes=[{"bbox": e.box, "last": e.box, "t": t}], video_offset_s=round(t, 1),
                                       evidence_key=store_evidence(job.project_id, image))
                            timeline.append(v)
                        else:
                            v.confidence = average(v, e.score)
                            v.occurrences += 1
                            v.boxes = [{**v.boxes[0], "last": e.box, "t": t}]
                        open_findings[(e.track_id, e.category)] = v
                    if time.monotonic() - last_saved > 1.5:
                        job.progress = min(0.99, index / total) if total else 0.5
                        db.commit()
                        last_saved = time.monotonic()
                        if _stop.is_set():
                            raise InterruptedError
                index += 1
            if analysed == 0:
                raise JobError("No frames could be read from this video.")
            counts: dict[str, int] = {}
            for v in timeline:
                counts[v.category] = counts.get(v.category, 0) + 1
            job.result = {"duration_s": round(index / fps, 1), "frames_analysed": analysed, "sample_interval_s": round(step / fps, 2),
                          "confirm_frames": config["confirm_frames"], "people": peak_people, "findings": counts,
                          "model_version": get_detector().card["version"], "frames": frames, "too_dark": dark > analysed / 2, "dark_share": round(dark / analysed, 2)}
        finally:
            cap.release()


def run_next(db: Session) -> bool:
    job = (db.query(MediaJob).filter(MediaJob.status == "queued").order_by(MediaJob.created_at)
           .with_for_update(skip_locked=True).first())
    if not job:
        return False
    job.status, job.progress = "processing", 0.0
    db.commit()
    job_id = job.id
    try:
        (process_image if job.kind == "image" else process_video)(db, job)
        job.status, job.progress, job.finished_at = "done", 1.0, utcnow()
        n = sum((job.result or {}).get("findings", {}).values())
        reviewers = project_user_ids(db, job.project_id, "violations.review") if n else []
        notify(db, [job.created_by, *reviewers], kind="analysis", project_id=job.project_id, title=f"Analysis finished: {job.filename}",
               body=f"{n} possible violation{'' if n == 1 else 's'} to review." if n else "No possible violations found.")
        db.commit()
    except InterruptedError:
        db.rollback()
        db.get(MediaJob, job_id).status = "queued"
        db.commit()
    except Exception as e:  # noqa: BLE001
        db.rollback()
        logger.exception("Media job %s failed", job_id)
        job = db.get(MediaJob, job_id)
        if job:
            job.status, job.finished_at = "failed", utcnow()
            job.error = str(e) if isinstance(e, JobError) else "The file could not be analysed. Please try again."
            db.commit()
    return True


def _discard_partial(db: Session) -> None:
    """Jobs interrupted by a crash start again; findings already saved from them are replaced."""
    from backend.app.models.safety import UserNotification, Violation
    for job in db.query(MediaJob).filter(MediaJob.status == "processing").all():
        for v in db.query(Violation).filter(Violation.job_id == job.id, Violation.status == "needs_review").all():
            db.query(UserNotification).filter(UserNotification.violation_id == v.id).delete()
            storage.delete(v.evidence_key)
            db.delete(v)
        job.status = "queued"
    db.commit()


def _loop() -> None:
    recovered, next_housekeeping = False, 0.0
    while not _stop.is_set():
        try:
            with SessionLocal() as db:
                if not recovered:
                    _discard_partial(db)
                    recovered = True
                while not _stop.is_set() and run_next(db):
                    pass
                if time.monotonic() >= next_housekeeping:
                    flag_overdue(db)
                    purge_expired_evidence(db)
                    next_housekeeping = time.monotonic() + 900
        except Exception as e:  # noqa: BLE001  the database may be asleep; try again later
            logger.warning("Background worker will retry: %s", e.__class__.__name__)
        _wake.wait(timeout=60)
        _wake.clear()


def start() -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="media-jobs", daemon=True)
    _thread.start()


def stop() -> None:
    _stop.set()
    _wake.set()
    if _thread:
        _thread.join(timeout=15)
