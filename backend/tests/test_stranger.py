"""Every route, called by a signed-in person from another organisation with real ids and a valid body."""
from backend.app.services.records import RESOURCES
from backend.tests.helpers import project_payload

# Routes about the caller only, or that start something new of their own.
OWN = {"/api/projects", "/api/projects/draft", "/api/orgs", "/api/orgs/permissions", "/api/notifications/read", "/api/meta", "/api/uploads/limits", "/api/notifications", "/api/my-invites", "/api/invites", "/api/dashboard", "/api/violations",
       "/api/violations/summary", "/api/cameras", "/api/inspections", "/api/uploads", "/api/reports/summary", "/api/reports/safety.pdf", "/api/reports/violations.csv"}


def sample(schema, spec, project_id, name=""):
    """A value that passes validation, from the API's own description."""
    if "$ref" in schema:
        return sample(spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]], spec, project_id, name)
    for key in ("anyOf", "oneOf", "allOf"):
        if key in schema:
            return sample(next(s for s in schema[key] if s.get("type") != "null"), spec, project_id, name)
    if "enum" in schema:
        return schema["enum"][0]
    if "const" in schema:
        return schema["const"]
    kind = schema.get("type")
    if kind == "object":
        return {k: sample(v, spec, project_id, k) for k, v in schema.get("properties", {}).items() if k in schema.get("required", []) or k == "project_id"}
    if kind == "array":
        return [sample(schema["items"], spec, project_id, name) for _ in range(schema.get("minItems", 0))]
    if kind in ("integer", "number"):
        return project_id if name == "project_id" else max(1, schema.get("minimum", 1))
    if kind == "boolean":
        return True
    if schema.get("format") == "date":
        return "2026-12-01"
    if schema.get("format") == "date-time":
        return "2026-12-01T09:00:00Z"
    if "email" in name:
        return "stranger.target@example.com"
    if name == "role":
        return "viewer"
    return "Sample text"


def form(schema, spec, project_id):
    fields = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    binary = {k for k, v in fields["properties"].items() if "binary" in str(v) or "contentMediaType" in str(v)}
    data = {k: sample(v, spec, project_id, k) for k, v in fields["properties"].items() if k not in binary and (k in fields.get("required", []) or k == "project_id")}
    return {"data": data, "files": {k: ("a.pdf", b"%PDF-1.4", "application/pdf") for k in binary} or None}


def test_a_stranger_gets_nothing_from_any_route(client, signup):
    owner, stranger = signup("sweep.owner@example.com", "Sana Owner"), signup("sweep.stranger@example.com", "Stu Stranger")
    stranger.post("/orgs", 201, json={"name": "Stranger Works"})
    org = owner.post("/orgs", 201, json={"name": "Swept Builders"})["id"]
    project = owner.post("/projects", 201, json=project_payload(name="Swept Tower", org_id=org))["id"]
    task = owner.post(f"/orgs/{org}/records/tasks", 201, json={"title": "Private task", "project_id": project})["id"]
    customer = owner.post(f"/orgs/{org}/records/customers", 201, json={"name": "Private customer"})["id"]
    camera = owner.post("/cameras", 201, json={"project_id": project, "name": "Private camera", "source_type": "webcam"})["id"]
    violation = owner.post("/violations", 201, data={"project_id": project, "category": "housekeeping", "severity": "low", "description": "Private finding"})["id"]
    ids = {"org_id": org, "project_id": project, "user_id": owner.user["id"], "camera_id": camera, "violation_id": violation, "row_id": task, "answer": "accept"}
    before = owner.get(f"/orgs/{org}/overview"), owner.get(f"/projects/{project}"), owner.get(f"/orgs/{org}/people")

    spec = client.get("/openapi.json").json()
    reached, unproven, checked = [], [], 0
    for path, methods in spec["paths"].items():
        if path in OWN or not path.startswith("/api/") or path.startswith(("/api/auth/", "/api/media/", "/api/org-invites/")):
            continue
        for kind in (RESOURCES if "{kind}" in path else [None]):
            url = path.replace("{kind}", kind or "")
            for name in [p.split("}")[0] for p in url.split("{")[1:]]:
                url = url.replace("{%s}" % name, str({"customers": customer}.get(kind, ids["row_id"]) if name == "row_id" else ids.get(name, 1)))
            for method, about in methods.items():
                params = {p["name"]: project if p["name"] == "project_id" else sample(p["schema"], spec, project, p["name"])
                          for p in about.get("parameters", []) if p["in"] == "query" and (p.get("required") or p["name"] == "project_id")}
                body = about.get("requestBody", {}).get("content", {})
                args = {"json": sample(body["application/json"]["schema"], spec, project)} if "application/json" in body else \
                    form(next(iter(body.values()))["schema"], spec, project) if body else {}
                r = client.request(method, url, headers=stranger.h, params=params, **args)
                checked += 1
                if r.status_code < 400:
                    reached.append(f"{method} {url} {r.status_code} {r.text[:120]}")
                elif r.status_code == 422:
                    unproven.append(f"{method} {url} {r.text[:160]}")
                assert "Private" not in r.text and "Swept" not in r.text, f"{method} {url} names something of the other organisation"
    assert before == (owner.get(f"/orgs/{org}/overview"), owner.get(f"/projects/{project}"), owner.get(f"/orgs/{org}/people"))
    assert not reached, "\n".join(reached)
    assert not unproven, "refused for the body, not for the person:\n" + "\n".join(unproven)
    assert checked > 150
