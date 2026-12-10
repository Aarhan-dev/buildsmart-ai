"""Network cameras against a real local MJPEG stream (HTTP). RTSP needs a device and is not covered."""
import io
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image

from backend.app.core.config import settings
from backend.app.services import camera_urls
from backend.tests.helpers import ROOT

_buf = io.BytesIO()
Image.open(ROOT / "ai-monitoring/test_images/site.jpg").convert("RGB").resize((1280, 920)).save(_buf, "JPEG", quality=85)
FRAME = _buf.getvalue()  # baseline JPEG, as cameras send


class Camera(BaseHTTPRequestHandler):
    def do_GET(self):
        import base64
        if self.headers.get("Authorization") != "Basic " + base64.b64encode(b"admin:s3cret").decode():
            self.send_response(401); self.send_header("WWW-Authenticate", "Basic realm=cam"); self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
        self.end_headers()
        try:
            while not self.server.down:
                self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(FRAME) + FRAME + b"\r\n")
                time.sleep(0.1)
        except OSError:
            pass

    def log_message(self, *a):
        pass


def serve(port=0):
    s = ThreadingHTTPServer(("127.0.0.1", port), Camera)
    s.down, s.daemon_threads = False, True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def until(fn, seconds=40):
    for _ in range(seconds * 4):
        value = fn()
        if value:
            return value
        time.sleep(0.25)
    raise AssertionError("timed out")


def test_connect_monitor_drop_and_reconnect(team):
    e, pid = team["site_engineer"], team["id"]
    server = serve()
    port = server.server_port
    url = f"http://127.0.0.1:{port}/video.mjpg"
    bad = e.post(f"/cameras/test?project_id={pid}", json={"source_type": "http", "stream_url": url, "username": "admin", "password": "wrong"})
    assert bad["ok"] is False and "wrong" not in str(bad)
    cam = e.post("/cameras", 201, json={"project_id": pid, "name": "Gate", "source_type": "http", "stream_url": url, "username": "admin", "password": "s3cret"})
    ok = e.post(f"/cameras/{cam['id']}/test")
    assert ok["ok"] and ok["snapshot"].startswith("data:image/jpeg")
    e.post(f"/cameras/{cam['id']}/monitoring?enabled=true")
    live = until(lambda: (r := e.get(f"/cameras/{cam['id']}/live"))["frame"] and r)
    assert live["camera"]["live"] and live["workers"] and "s3cret" not in str(live)
    server.down = True
    server.shutdown(); server.server_close()
    lost = until(lambda: (r := e.get(f"/cameras/{cam['id']}/live"))["camera"]["status"] == "offline" and r)
    assert lost["frame"] is None and not lost["camera"]["live"]
    server = serve(port)
    until(lambda: e.get(f"/cameras/{cam['id']}/live")["frame"])
    e.post(f"/cameras/{cam['id']}/monitoring?enabled=false")
    until(lambda: e.get(f"/cameras/{cam['id']}/live")["frame"] is None)
    e.delete(f"/cameras/{cam['id']}")
    e.get(f"/cameras/{cam['id']}/live", 404)
    server.down = True
    server.shutdown()


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://10.1.2.3/", "http://169.254.169.254/latest", "http://[::1]/", "http://localhost:8000/"])
def test_private_addresses_are_refused_by_default(url, monkeypatch):
    monkeypatch.setattr(type(settings), "ALLOW_PRIVATE_CAMERA_HOSTS", False)
    with pytest.raises(ValueError):
        camera_urls.check_host(url)


def test_metadata_address_is_refused_even_on_site():
    with pytest.raises(ValueError):
        camera_urls.check_host("http://169.254.169.254/latest")


def test_only_stream_schemes(team):
    for url in ("file:///etc/passwd", "ftp://x/y", "gopher://x", "just text"):
        team["site_engineer"].post("/cameras", 422, json={"project_id": team["id"], "name": "x", "source_type": "http", "stream_url": url})


def test_stored_address_is_encrypted():
    full, host = camera_urls.build("rtsp", "rtsp://cam.example.com:554/s1", "admin", "p@ss:word/1")
    assert host == "cam.example.com:554" and full == "rtsp://admin:p%40ss%3Aword%2F1@cam.example.com:554/s1"
    token = camera_urls.encrypt(full)
    assert "admin" not in token and camera_urls.decrypt(token) == full
