import io
import time
from datetime import datetime, timedelta

import pytest
from PIL import Image

from backend.tests.helpers import ROOT

SITE = ROOT / "ai-monitoring/test_images/site.jpg"


def photo(color=(200, 120, 60)):
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, "JPEG")
    return buf.getvalue()


def report(who, pid, **over):
    data = {"project_id": pid, "category": "unsafe_scaffold", "severity": "critical", "description": "Loose planks on level 3", "work_zone": "Tower A", **over}
    return who.post("/violations", 201, data=data, files={"photo": ("p.jpg", photo())})


def test_full_lifecycle(team, client):
    pid = team["id"]
    v = report(team["contractor"], pid)
    assert v["status"] == "needs_review" and client.get(v["evidence_url"]).status_code == 200
    team["contractor"].post(f"/violations/{v['id']}/actions", 403, json={"action": "confirm"})
    team["viewer"].post(f"/violations/{v['id']}/comments", 403, data={"note": "hi"})
    officer, contractor = team["safety_officer"], team["contractor"]
    v = officer.post(f"/violations/{v['id']}/actions", json={"action": "confirm"})
    officer.post(f"/violations/{v['id']}/actions", 422, json={"action": "assign"})
    due = (datetime.utcnow() + timedelta(days=2)).isoformat()
    v = officer.post(f"/violations/{v['id']}/actions", json={"action": "assign", "assigned_to": contractor.user["id"], "corrective_action": "Fix planks", "due_date": due})
    assert v["status"] == "assigned" and v["assignee"] == "Contractor"
    assert contractor.get("/notifications?unread=true")["items"][0]["violation_id"] == v["id"]
    contractor.post(f"/violations/{v['id']}/comments", data={"note": "Done tomorrow"}, files={"photo": ("a.jpg", photo())})
    contractor.post(f"/violations/{v['id']}/actions", 422, json={"action": "resolve"})
    v = contractor.post(f"/violations/{v['id']}/actions", json={"action": "resolve", "note": "Planks replaced"})
    contractor.post(f"/violations/{v['id']}/actions", 403, json={"action": "close"})
    v = officer.post(f"/violations/{v['id']}/actions", json={"action": "return", "note": "Level 4 too"})
    assert v["status"] == "assigned" and v["resolved_at"] is None
    contractor.post(f"/violations/{v['id']}/actions", json={"action": "resolve", "note": "Both levels done"})
    v = officer.post(f"/violations/{v['id']}/actions", json={"action": "close"})
    assert v["status"] == "closed" and [e["action"] for e in v["events"]] == ["reported", "confirm", "assign", "comment", "resolve", "return", "resolve", "close"]
    officer.post(f"/violations/{v['id']}/actions", 409, json={"action": "close"})
    assert team["viewer"].get(f"/violations/{v['id']}")["actions"] == []


def test_contractor_sees_only_their_work(team):
    pid = team["id"]
    v = report(team["site_engineer"], pid, description="Not for contractors")
    team["contractor"].get(f"/violations/{v['id']}", 404)
    assert v["id"] not in [x["id"] for x in team["contractor"].get("/violations")["items"]]
    team["outsider"].get(f"/violations/{v['id']}", 404)
    team["outsider"].post(f"/violations/{v['id']}/actions", 404, json={"action": "reject", "note": "x"})


def test_filters_dashboard_and_reports_agree(team):
    pid, o = team["id"], team["owner"]
    v = report(team["safety_officer"], pid, category="electrical", severity="high", description="=HYPERLINK(1)")
    o.post(f"/violations/{v['id']}/actions", json={"action": "assign", "assigned_to": team["site_engineer"].user["id"], "corrective_action": "Isolate",
                                                   "due_date": (datetime.utcnow() - timedelta(hours=2)).isoformat()})
    listed = o.get(f"/violations?project_id={pid}&status=open")["total"]
    dash, rep = o.get(f"/dashboard?project_id={pid}"), o.get(f"/reports/summary?project_id={pid}")
    assert dash["open"] == listed == rep["open"] and dash["overdue"] == rep["overdue"] >= 1
    assert sum(d["total"] for d in rep["trend"]) == rep["total"]
    assert o.get(f"/violations?project_id={pid}&overdue=true")["items"][0]["id"] == v["id"]
    text = o.get(f"/reports/violations.csv?project_id={pid}").text
    assert "'=HYPERLINK(1)" in text
    assert o.get(f"/reports/safety.pdf?project_id={pid}").content[:4] == b"%PDF"
    from backend.app.core.database import SessionLocal
    from backend.app.services.safety import flag_overdue
    with SessionLocal() as db:
        flag_overdue(db)
        assert flag_overdue(db) == 0  # only once
    assert team["site_engineer"].get("/notifications")["items"][0]["kind"] == "overdue"


def test_inspection(team):
    i = team["safety_officer"].post("/inspections", 201, json={"project_id": team["id"], "title": "Weekly", "scheduled_for": "2026-12-12T09:00:00", "checklist": ["A", "B"]})
    team["viewer"].post(f"/inspections/{i['id']}/complete", 403, json={"checklist": [{"text": "A", "result": "pass"}]})
    team["site_engineer"].post(f"/inspections/{i['id']}/complete", 422, json={"checklist": [{"text": "A", "result": None}]})
    done = team["site_engineer"].post(f"/inspections/{i['id']}/complete", json={"checklist": [{"text": "A", "result": "pass"}, {"text": "B", "result": "fail"}]})
    # Finished before the planned day: it still belongs in a report that ends today.
    counted = team["owner"].get(f"/reports/summary?project_id={team['id']}&date_to={done['completed_at'][:10]}")["inspections"]
    assert (counted["completed"], counted["items_failed"]) == (1, 1)
    assert done["passed"] == 1 and done["failed"] == 1


def wait(api, job_id, seconds=90):
    for _ in range(seconds * 2):
        j = api.get(f"/uploads/{job_id}")
        if j["status"] in ("done", "failed"):
            return j
        time.sleep(0.5)
    raise AssertionError("analysis did not finish")


def test_photo_upload(team, client):
    e, pid = team["site_engineer"], team["id"]
    e.post("/uploads", 415, files={"file": ("x.jpg", b"not an image")}, data={"project_id": pid})
    e.post("/uploads", 415, files={"file": ("x.mp4", b"not a video at all")}, data={"project_id": pid})
    team["viewer"].post("/uploads", 403, files={"file": ("x.jpg", photo())}, data={"project_id": pid})
    job = e.post("/uploads", 202, files={"file": ("site.jpg", SITE.read_bytes())}, data={"project_id": pid, "work_zone": "Tower A"})
    done = wait(e, job["id"])
    assert done["status"] == "done", done["error"]
    assert done["result"]["people"] >= 1 and all(v["status"] == "needs_review" for v in done["violations"])
    assert client.get(done["media_url"]).status_code == 200
    assert e.get(f"/reports/uploads/{job['id']}.pdf").content[:4] == b"%PDF"
    team["outsider"].get(f"/uploads/{job['id']}", 404)


def test_everybody_gets_an_answer_for_every_item(team):
    """What the photo and video pages show: each person, each item with its state, and an overall assessment."""
    e, pid = team["site_engineer"], team["id"]
    done = wait(e, e.post("/uploads", 202, files={"file": ("site3.jpg", SITE.with_name("site3.jpg").read_bytes())}, data={"project_id": pid})["id"])
    people = done["result"]["workers"]
    assert len(people) >= 3 and done["result"]["model_version"]
    for w in people:
        assert {"helmet", "vest", "gloves", "goggles"} <= set(w["ppe"]) and w["assessment"] in ("possible", "uncertain", "compliant"), "one photo never confirms"
        for p in w["ppe"].values():
            assert p["state"] in ("present", "missing", "uncertain") and (p["state"] != "uncertain" or p["reason"])
            assert not (p["state"] == "missing" and p["score"] < .7), "nothing is called missing on a weak score"
    assert not done["violations"], "all four wear a helmet and a vest"
    photos, videos = e.get(f"/uploads?kind=image&project_id={pid}"), e.get(f"/uploads?kind=video&project_id={pid}")
    assert job_ids(photos) >= {done["id"]} and done["id"] not in job_ids(videos)
    assert all("workers" not in (u["result"] or {}) and "frames" not in (u["result"] or {}) for u in photos + videos), "lists stay small"


def job_ids(rows):
    return {u["id"] for u in rows}


def make_video(path, frames):
    import cv2
    import numpy as np
    h, w = np.asarray(frames[0]).shape[:2]
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (w, h))
    for f in frames:
        out.write(cv2.cvtColor(np.asarray(f), cv2.COLOR_RGB2BGR))
    out.release()


def test_video_upload_does_not_duplicate(team, tmp_path):
    """Twelve seconds of the same still scene: each finding appears once, not once per frame."""
    e, pid = team["site_engineer"], team["id"]
    im = Image.open(SITE.with_name("site2.jpg")).convert("RGB")  # two people in a vest, one clearly without a helmet
    im.thumbnail((960, 960))
    im = im.crop((0, 0, im.width // 2 * 2, im.height // 2 * 2))
    make_video(tmp_path / "v.mp4", [im] * 120)
    job = wait(e, e.post("/uploads", 202, files={"file": ("v.mp4", (tmp_path / "v.mp4").read_bytes())}, data={"project_id": pid})["id"])
    assert job["status"] == "done", job["error"]
    assert job["result"]["frames_analysed"] >= 12
    frames = job["result"]["frames"]
    assert len(frames) >= 10 and frames[0][0] < frames[-1][0] and len(frames[0][1][0]) == 9, "the people of each moment, to show over the video"
    assert 1 <= len(job["violations"]) <= job["result"]["people"]
    assert all(v["video_offset_s"] is not None and v["occurrences"] > 3 for v in job["violations"])


def test_broken_video_fails_clearly(team):
    e = team["site_engineer"]
    job = e.post("/uploads", 202, files={"file": ("bad.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 500)}, data={"project_id": team["id"]})
    done = wait(e, job["id"])
    assert done["status"] == "failed" and "could not be read" in done["error"]


@pytest.mark.parametrize("source", ["webcam"])
def test_webcam_frames(team, source):
    e, pid = team["site_engineer"], team["id"]
    cam = e.post("/cameras", 201, json={"project_id": pid, "name": "Laptop", "source_type": source,})
    assert cam["status"] == "untested" and not cam["live"]
    e.patch(f"/cameras/{cam['id']}", json={"zones": [{"name": "Whole frame", "severity": "critical", "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]]}]})
    counts = [len(e.post(f"/cameras/{cam['id']}/frames", content=SITE.read_bytes())["new_violations"]) for _ in range(6)]
    assert counts[0] == counts[1] == 0, "a single frame must never raise a violation"
    assert counts[2] >= 1 and sum(counts[3:]) == 0, counts
    zone = e.get(f"/violations?camera_id={cam['id']}&category=restricted_zone")["items"]
    assert zone and zone[0]["severity"] == "critical" and zone[0]["occurrences"] >= 3
    assert next(c for c in e.get(f"/cameras?project_id={pid}") if c["id"] == cam["id"])["live"]
    e.post(f"/cameras/{cam['id']}/frames", 415, content=b"garbage")
    team["viewer"].post(f"/cameras/{cam['id']}/frames", 403, content=SITE.read_bytes())
    assert e.post(f"/cameras/{cam['id']}/stop")["status"] == "offline"


def test_days_follow_the_users_time_zone(monkeypatch):
    """23:30 UTC on 31 March is already 1 April in India."""
    from datetime import date, datetime
    from backend.app.core import clock
    clock.use_zone("Asia/Kolkata")
    try:
        assert clock.local(datetime(2026, 3, 31, 23, 30)).date() == date(2026, 4, 1)
        assert clock.day_start(date(2026, 4, 1)) == datetime(2026, 3, 31, 18, 30)
        assert clock.to_utc(datetime.fromisoformat("2026-04-01T00:00:00+05:30")) == datetime(2026, 3, 31, 18, 30)
        clock.use_zone("../../etc/passwd")
        assert clock.zone_name() == "UTC"
    finally:
        clock.use_zone(None)
