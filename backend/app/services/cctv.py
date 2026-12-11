"""
CCTV gateway: the backend connects to network cameras so browsers never see their address.

One thread per monitored camera reads the stream continuously (to stay at the live edge),
analyses a frame every `sample_seconds`, keeps the latest frame in memory for viewers and
reconnects with back-off. A camera is only "online" after a frame has really been decoded.
"""
import logging
import os
import threading
import time

os.environ.setdefault("OPENCV_LOG_LEVEL", "SILENT")
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")  # ffmpeg would print stream URLs with passwords
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS",
                      "rtsp_transport;tcp|protocol_whitelist;rtsp,rtsps,rtp,srtp,udp,tcp,tls,http,https,httpproxy,crypto|max_redirects;0")

from PIL import Image  # noqa: E402

from backend.app.core.config import settings  # noqa: E402
from backend.app.core.database import SessionLocal  # noqa: E402
from backend.app.models.safety import ProjectProfile, SiteCamera  # noqa: E402
from backend.app.services import camera_urls  # noqa: E402
from backend.app.services.otp_service import utcnow  # noqa: E402
from backend.app.services.vision.monitor import Tracker, analyse, public_workers  # noqa: E402
from backend.app.services.vision.recorder import jpeg, monitoring_config, record_camera_events, required_ppe  # noqa: E402

logger = logging.getLogger("safesite.cctv")
OPEN_TIMEOUT_MS = 8000


def _open(url: str):
    import cv2
    camera_urls.check_host(url)
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG,
                           [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, OPEN_TIMEOUT_MS, cv2.CAP_PROP_READ_TIMEOUT_MSEC, OPEN_TIMEOUT_MS])
    if not cap.isOpened():
        cap.release()
        raise ValueError("No video could be opened at this address. Check the address, port, user name and password, "
                         "and that the camera is reachable from the server.")
    return cap


def _to_image(frame) -> Image.Image:
    import cv2
    return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def test_connection(url: str) -> dict:
    """Opens the stream and decodes a frame. Raises ValueError with a user-facing reason."""
    cap = _open(url)
    try:
        ok, frame = cap.read()
        if not ok or frame is None:
            raise ValueError("The camera answered but sent no video.")
        h, w = frame.shape[:2]
        return {"width": w, "height": h, "snapshot": jpeg(_to_image(frame), 640, 75)}
    finally:
        cap.release()


class Worker(threading.Thread):
    def __init__(self, camera_id: int):
        super().__init__(name=f"cctv-{camera_id}", daemon=True)
        self.camera_id = camera_id
        self.stop_event = threading.Event()
        self.latest: dict | None = None  # {jpeg, workers, at}

    def _status(self, status: str, detail: str | None = None) -> None:
        with SessionLocal() as db:
            camera = db.get(SiteCamera, self.camera_id)
            if camera:
                camera.status, camera.status_detail = status, detail
                if status == "online":
                    camera.last_seen_at = utcnow()
                db.commit()

    def run(self) -> None:
        backoff = 2
        while not self.stop_event.is_set():
            try:
                with SessionLocal() as db:
                    camera = db.get(SiteCamera, self.camera_id)
                    if not camera or camera.removed_at or not camera.monitoring:
                        return
                    url = camera_urls.decrypt(camera.stream_url_enc)
                self._stream(url)
                backoff = 2
                raise ValueError("The video stream stopped.")
            except ValueError as e:
                reason = str(e)
            except Exception as e:  # noqa: BLE001
                logger.error("Camera %s failed: %s", self.camera_id, e.__class__.__name__)
                reason = "Unexpected error while reading the stream."
            if self.stop_event.is_set():
                break
            self.latest = None
            try:
                self._status("offline", f"{reason} Reconnecting automatically.")
            except Exception:  # noqa: BLE001
                pass
            self.stop_event.wait(backoff)
            backoff = min(backoff * 2, 60)

    def _stream(self, url: str) -> None:
        cap = _open(url)
        next_analysis, last_status, tracker, interval = 0.0, 0.0, None, 1.0
        try:
            while not self.stop_event.is_set():
                if not cap.grab():
                    return
                now = time.monotonic()
                if now < next_analysis:
                    continue
                ok, frame = cap.retrieve()
                if not ok:
                    return
                image = _to_image(frame)
                with SessionLocal() as db:
                    camera = db.get(SiteCamera, self.camera_id)
                    if not camera or camera.removed_at or not camera.monitoring:
                        self.stop_event.set()
                        return
                    profile = db.get(ProjectProfile, camera.project_id)
                    config = monitoring_config(profile)
                    interval = max(0.5, float(config["sample_seconds"]))
                    tracker = tracker or Tracker(config["confirm_frames"], max_gap_s=interval * 5)
                    result = analyse(image, camera.zones, required_ppe(profile))
                    record_camera_events(db, camera, profile, tracker.update(result, now), image, result, "cctv")
                self.latest = {"jpeg": jpeg(image, 960, 72), "workers": public_workers(result), "at": utcnow(),
                               "too_dark": result["too_dark"], "confirm_frames": config["confirm_frames"]}
                if now - last_status > 15:
                    self._status("online")
                    last_status = now
                next_analysis = time.monotonic() + interval
        finally:
            cap.release()


_workers: dict[int, Worker] = {}
_lock = threading.Lock()


def start(camera_id: int) -> None:
    with _lock:
        for cid in [c for c, w in _workers.items() if not w.is_alive()]:
            _workers.pop(cid)
        if camera_id in _workers:
            return
        if len(_workers) >= settings.MAX_CCTV_WORKERS:
            raise ValueError(f"This server monitors up to {settings.MAX_CCTV_WORKERS} network cameras at once. Stop another camera first.")
        _workers[camera_id] = Worker(camera_id)
        _workers[camera_id].start()


def stop(camera_id: int) -> None:
    with _lock:
        worker = _workers.pop(camera_id, None)
    if worker:
        worker.stop_event.set()


def latest(camera_id: int) -> dict | None:
    worker = _workers.get(camera_id)
    return worker.latest if worker else None


def resume_all() -> None:
    """Restart monitoring that was on before the server restarted."""
    with SessionLocal() as db:
        ids = [c.id for c in db.query(SiteCamera).filter(SiteCamera.monitoring.is_(True), SiteCamera.removed_at.is_(None),
                                                         SiteCamera.source_type != "webcam").all()]
    for cid in ids:
        try:
            start(cid)
        except ValueError as e:
            logger.warning("Camera %s not resumed: %s", cid, e)


def stop_all() -> None:
    for cid in list(_workers):
        stop(cid)
