"""A pretend IP camera for local testing: serves a still picture as an MJPEG stream.

    venv/bin/python scripts/test_camera.py photo.jpg
    -> http://127.0.0.1:8899/video.mjpg   (user "site", password "camera")
"""
import base64
import io
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

buf = io.BytesIO()
Image.open(sys.argv[1]).convert("RGB").save(buf, "JPEG", quality=85)  # baseline JPEG, which FFmpeg accepts
FRAME, LOGIN = buf.getvalue(), "Basic " + base64.b64encode(b"site:camera").decode()


class Camera(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != LOGIN:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="camera"')
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        try:
            while True:
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(FRAME) + FRAME + b"\r\n")
                time.sleep(0.1)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_):
        pass


ThreadingHTTPServer(("127.0.0.1", 8899), Camera).serve_forever()
