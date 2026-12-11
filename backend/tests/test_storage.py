"""The Supabase storage provider, through the real client library, against a stand-in for its HTTP interface."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from backend.app.core.config import settings
from backend.app.services import storage
from backend.tests.test_safety import SITE, wait

KEY = "eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.c2lnbmF0dXJl"


@pytest.fixture
def bucket(monkeypatch):
    state = {"buckets": {}, "files": {}}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def answer(self, code, body):
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json" if raw is not body else "application/octet-stream")
            self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

        def handle_any(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            path = self.path.split("?")[0].removeprefix("/storage/v1")
            signed = path.startswith("/object/sign/") and "token=ok" in self.path
            if not signed and self.headers.get("Authorization") != f"Bearer {KEY}":
                return self.answer(403, {"message": "no key"})
            missing = {"statusCode": "404", "error": "not_found", "message": "not found"}
            if path.startswith("/bucket/"):
                b = state["buckets"].get(path[8:]); return self.answer(200 if b else 404, b or missing)
            if path == "/bucket":
                b = json.loads(body); state["buckets"][b["id"]] = {**b, "owner": "", "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z"}
                return self.answer(200, {"name": b["id"]})
            name = path.removeprefix("/object/").removeprefix("sign/")
            if self.command == "POST" and path.startswith("/object/sign/"):
                return self.answer(200, {"signedURL": f"/object/sign/{name}?token=ok"}) if name in state["files"] else self.answer(400, missing)
            if self.command in ("POST", "PUT"):
                start = body.index(b"\r\n\r\n", body.index(b"filename=")) + 4
                state["files"][name] = body[start:body.rindex(b"\r\n--")]
                return self.answer(200, {"Key": name, "Id": "1"})
            if self.command == "DELETE":
                for f in json.loads(body)["prefixes"]: state["files"].pop(f"{name}/{f}", None)
                return self.answer(200, [])
            return self.answer(200, state["files"][name]) if name in state["files"] else self.answer(400, missing)
        do_GET = do_POST = do_PUT = do_DELETE = handle_any

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for k, v in {"STORAGE_PROVIDER": "supabase", "SUPABASE_URL": f"http://127.0.0.1:{server.server_port}", "SUPABASE_SERVICE_ROLE_KEY": KEY}.items():
        monkeypatch.setattr(type(settings), k, v)
    monkeypatch.setattr(storage, "_supabase", None)
    yield state
    server.shutdown()


def test_bucket_is_private_and_files_round_trip(bucket, tmp_path):
    source = tmp_path / "clip.mp4"; source.write_bytes(b"\x00\r\nvideo" * 5000)
    key = storage.save_file(storage.new_key(1, "media", "mp4"), source)
    assert bucket["buckets"]["safesite-private"]["public"] is False
    assert storage.read(key) == source.read_bytes()
    assert storage.download(key, tmp_path / "copy.mp4").read_bytes() == source.read_bytes()
    storage.delete(key)
    assert not bucket["files"]


def test_upload_analysis_and_signed_delivery(bucket, team, client, monkeypatch):
    """Where evidence is kept, whatever the model thinks of this photo: the first person is said to have no helmet."""
    from backend.app.services.vision import monitor
    real = monitor.assess

    def bare_headed(*args):
        workers = real(*args)
        workers[0].ppe["helmet"] = {"state": "missing", "score": .9, "reason": None}
        return workers
    monkeypatch.setattr(monitor, "assess", bare_headed)
    e = team["site_engineer"]
    job = wait(e, e.post("/uploads", 202, files={"file": ("s.jpg", SITE.read_bytes())}, data={"project_id": team["id"]})["id"])
    assert job["status"] == "done" and job["violations"]
    r = client.get(job["violations"][0]["evidence_url"], follow_redirects=False)
    assert r.status_code == 302 and "token=ok" in r.headers["location"]
    bucket["files"].clear()
    assert client.get(job["violations"][0]["evidence_url"], follow_redirects=False).status_code == 404
