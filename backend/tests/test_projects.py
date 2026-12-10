from backend.tests.helpers import OUTBOX, project_payload


def test_registration_creates_everything(signup):
    u = signup("reg@example.com", "Reg Builder")
    u.put("/projects/draft", json={"data": {"name": "Half done", "cameras": [{"name": "Gate", "password": "secret", "stream_url": "rtsp://a:b@c/1"}]}})
    draft = u.get("/projects/draft")["data"]
    assert draft["name"] == "Half done" and "password" not in draft["cameras"][0] and "stream_url" not in draft["cameras"][0]
    p = u.post("/projects", 201, json=project_payload(
        name="Reg Plaza", code="REG-1", invites=[{"email": "new.person@example.com", "role": "site_engineer"}],
        cameras=[{"name": "Gate", "source_type": "rtsp", "stream_url": "rtsp://203.0.113.9:554/live", "username": "adm", "password": "p@ss/word"}]))
    assert p["role"] == "owner" and p["code"] == "REG-1" and p["work_zones"] == ["Tower A", "Basement"] and p["invites_not_emailed"] == []
    assert any(m["to"] == "new.person@example.com" for m in OUTBOX)
    assert u.get("/projects/draft")["data"] is None
    cams = u.get(f"/cameras?project_id={p['id']}")
    assert cams[0]["status"] == "untested" and cams[0]["stream_host"] == "203.0.113.9:554"
    assert "p@ss" not in str(cams) and "adm" not in str(cams)


def test_validation_and_duplicates(signup):
    u = signup("dup@example.com", "Dup")
    u.post("/projects", 422, json=project_payload(start_date="2027-01-01", expected_end_date="2026-01-01"))
    u.post("/projects", 422, json=project_payload(name=""))
    u.post("/projects", 201, json=project_payload(name="Twice", code="DUP-9"))
    assert u.post("/projects", 409, json=project_payload(name="twice"))["detail"]["code"] == "duplicate_name"
    u.post("/projects", 201, json=project_payload(name="twice", allow_duplicate=True))
    u.post("/projects", 409, json=project_payload(name="Other", code="dup-9"))


def test_import_links_older_workspace_projects_once(signup):
    u = signup("old@example.com", "Old")
    item = {"client_ref": "proj_1720000000000", "name": "Legacy", "code": "LEG-1", "location": "Baner"}
    assert u.post("/projects/import", json=[item])["linked"] == 1
    assert u.post("/projects/import", json=[item])["linked"] == 0
    assert u.get("/projects")[0]["client_ref"] == "proj_1720000000000"


def test_outsiders_see_nothing(team):
    out, pid = team["outsider"], team["id"]
    for path in (f"/projects/{pid}", f"/projects/{pid}/members", f"/cameras?project_id={pid}", f"/violations?project_id={pid}", f"/uploads?project_id={pid}",
                 f"/inspections?project_id={pid}", f"/dashboard?project_id={pid}", f"/reports/summary?project_id={pid}", f"/site-data/documents?project_id={pid}",
                 f"/audit-logs?project_id={pid}"):
        out.get(path, 404)
    assert out.get("/projects") == [] and out.get("/violations")["total"] == 0
    out.post(f"/projects/{pid}/invites", 404, json={"email": "x@example.com", "role": "viewer"})
    out.patch(f"/projects/{pid}", 404, json={"name": "Mine now"})


def test_roles_limit_what_members_can_do(team):
    pid = team["id"]
    team["viewer"].patch(f"/projects/{pid}", 403, json={"name": "No"})
    team["viewer"].post("/cameras", 403, json={"project_id": pid, "name": "x", "source_type": "webcam"})
    team["site_engineer"].post(f"/projects/{pid}/invites", 403, json={"email": "x@example.com", "role": "viewer"})
    team["site_engineer"].delete(f"/projects/{pid}", 403)
    team["contractor"].get(f"/cameras?project_id={pid}", 403)
    assert "budget" not in team["viewer"].get(f"/projects/{pid}")
    assert all(m["email"] is None or m["role"] == "viewer" for m in team["viewer"].get(f"/projects/{pid}/members")["members"])


def test_owner_is_protected_and_invites_are_personal(team):
    pid, owner = team["id"], team["owner"]
    owner.delete(f"/projects/{pid}/members/{owner.user['id']}", 409)
    owner.patch(f"/projects/{pid}/members/{team['viewer'].user['id']}", 422, json={"role": "emperor"})
    invite = owner.post(f"/projects/{pid}/invites", 201, json={"email": "someone@example.com", "role": "viewer"})
    team["outsider"].post(f"/invites/{invite['id']}/accept", 404)
    owner.delete(f"/projects/{pid}/invites/{invite['id']}")


def test_documents_are_private(team, client):
    pid = team["id"]
    owner = team["owner"]
    doc = owner.post("/site-data/documents/upload", files={"file": ("plan.pdf", b"%PDF-1.4 hello")}, data={"project_id": f"proj_{pid}", "title": "Plan"})
    contract = owner.post("/site-data/documents/upload", files={"file": ("c.pdf", b"%PDF-1.4 x")}, data={"project_id": str(pid), "title": "C", "category": "contracts"})
    assert client.get(doc["file_url"]).content == b"%PDF-1.4 hello"
    assert client.get(doc["file_url"][:-4] + "AAAA").status_code == 403
    seen = [d["id"] for d in team["viewer"].get(f"/site-data/documents?project_id={pid}")]
    assert doc["id"] in seen and contract["id"] not in seen
    owner.post("/site-data/documents/upload", 415, files={"file": ("x.html", b"<script>")}, data={"project_id": str(pid), "title": "x"})
    team["viewer"].post("/site-data/documents/upload", 403, files={"file": ("plan.pdf", b"%PDF")}, data={"project_id": str(pid), "title": "x"})
    team["outsider"].delete(f"/site-data/documents/{doc['id']}", 404)


def test_forged_workspace_reference_gives_no_access(team):
    """client_ref is chosen by the client: copying someone else's must not expose their documents."""
    out = team["outsider"]
    out.post("/projects/import", json=[{"client_ref": str(team["id"]), "name": "Fake"}])
    assert out.get(f"/site-data/documents?project_id={team['id']}") == []
    out.delete(f"/projects/{out.get('/projects')[0]['id']}")


def test_screens_do_not_repeat_queries(team):
    """The database can be far from the API: each query is a round trip the person waits for."""
    from sqlalchemy import event
    from backend.app.core.database import engine
    seen = []
    count = lambda *a: seen.append(a[2])  # noqa: E731
    event.listen(engine, "before_cursor_execute", count)
    try:
        for path, most in {f"/dashboard?project_id={team['id']}": 10, "/projects": 6, "/violations": 5, "/notifications": 3, "/workspace": 2}.items():
            seen.clear()
            team["owner"].get(path)
            assert len(seen) <= most, f"{path}: {len(seen)} queries"
    finally:
        event.remove(engine, "before_cursor_execute", count)
