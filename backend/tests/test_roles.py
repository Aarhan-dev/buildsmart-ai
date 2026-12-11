"""Invitations, roles and what each of them must NOT be able to do. Every attempt goes to the server directly."""
import re
from datetime import timedelta

import pytest

from backend.app.core.clock import today
from backend.tests.helpers import OUTBOX, project_payload

D = lambda n=0: (today() + timedelta(days=n)).isoformat()  # noqa: E731


def link_for(email):
    mail = next(m for m in reversed(OUTBOX) if m["to"] == email and "#/invite/" in m["text"])
    return re.search(r"#/invite/(\S+)", mail["text"]).group(1)


@pytest.fixture(scope="module")
def co(signup):
    """One organisation, two projects (people are assigned to the first only), one person per role."""
    owner = signup("rb-owner@example.com", "Omar Owner")
    p1 = owner.post("/projects", 201, json=project_payload(name="Assigned", code="RB-1"))
    p2 = owner.post("/projects", 201, json=project_payload(name="Unassigned", code="RB-2"))
    org = p1["org_id"]
    assert p2["org_id"] == org
    at = f"/orgs/{org}"
    made = {k: owner.post(f"{at}/records/{k}", 201, json=v)["id"] for k, v in {
        "contractors": {"name": "Own Contractor"}, "employees": {"name": "Own Employee", "daily_rate": 900}, "customers": {"name": "Own Client"}}.items()}
    other = {k: owner.post(f"{at}/records/{k}", 201, json={"name": "Someone Else"})["id"] for k in made}
    people = {"owner": owner}
    links = {"contractor": {"contractor_id": made["contractors"]}, "employee": {"employee_id": made["employees"]}, "customer": {"customer_id": made["customers"]}}
    for role in ("admin", "project_manager", "finance_manager", "sales_manager", "workforce_manager", "safety_officer", "site_engineer", "site_supervisor", "contractor", "employee", "customer",
                 "viewer"):
        email = f"rb-{role}@example.com"
        owner.post(f"{at}/invites", 201, json={"email": email, "role": role, "projects": [{"project_id": p1["id"]}], **links.get(role, {})})
        person = signup(email, role.replace("_", " ").title())
        token = link_for(email)
        assert person.get(f"/org-invites/{token}")["email"] == email
        assert person.post(f"/org-invites/{token}/accept")["org_id"] == org
        people[role] = person
    return {"at": at, "org": org, "p1": p1["id"], "p2": p2["id"], "made": made, "other": other, **people}


# role -> {record type: (can list, can create)} ; a missing type means neither
def _payloads(co, p, role):
    return {"customers": {"name": "New client"}, "leads": {"title": "New lead"}, "contractors": {"name": "New contractor"}, "vendors": {"name": "New vendor"}, "employees": {"name": "New person"},
            "tasks": {"project_id": p, "title": "New task"}, "milestones": {"project_id": p, "name": "New milestone", "due_on": D(30)},
            "site-reports": {"project_id": p, "day": D(), "work_done": "Shuttering"}, "site-notes": {"project_id": p, "kind": "issue", "title": "Water leak"},
            "budgets": {"project_id": p, "category": f"For {role}", "amount": 100}, "expenses": {"project_id": p, "category": "Steel", "description": "Rebar", "amount": 50, "spent_on": D()},
            "materials": {"name": "Sand"}, "audits": {"project_id": p, "kind": "quality", "title": "Slab check", "scheduled_on": D(3)},
            "contracts": {"project_id": p, "contractor_id": co["made"]["contractors"], "title": "Masonry", "value": 1000}}


ALLOWED = {
    "admin": set("customers leads contractors vendors employees tasks milestones site-reports site-notes budgets expenses materials audits contracts".split()),
    "project_manager": set("contractors vendors employees tasks milestones site-reports site-notes budgets expenses materials audits contracts".split()),
    "finance_manager": {"customers", "budgets", "expenses"},
    "sales_manager": {"customers", "leads"},
    "workforce_manager": {"employees", "contractors", "contracts"},
    "safety_officer": {"tasks", "site-reports", "site-notes", "audits"},
    "site_engineer": {"tasks", "milestones", "site-reports", "site-notes"},
    "site_supervisor": {"tasks", "milestones", "site-reports", "site-notes"},
    "contractor": set(), "employee": set(), "customer": set(), "viewer": set(),
}


@pytest.mark.parametrize("role", ALLOWED)
def test_each_role_creates_only_what_it_may(co, role):
    for kind, body in _payloads(co, co["p1"], role).items():
        co[role].post(f"{co['at']}/records/{kind}", 201 if kind in ALLOWED[role] else 403, json=body)


@pytest.mark.parametrize("role", ["project_manager", "safety_officer", "site_engineer", "site_supervisor", "contractor", "employee", "customer", "viewer"])
def test_projects_without_an_assignment_stay_closed(co, role):
    x, at, p2 = co[role], co["at"], co["p2"]
    assert p2 not in [p["id"] for p in x.get("/projects")]
    x.get(f"/projects/{p2}", 404)
    x.get(f"{at}/overview?project_id={p2}", 404)
    assert x.c.post(f"/api{at}/records/tasks", headers=x.h, json={"project_id": p2, "title": "Intrude"}).status_code in (403, 422)
    secret = co["owner"].post(f"{at}/records/tasks", 201, json={"project_id": p2, "title": f"Secret {role}"})["id"]
    x.get(f"{at}/records/tasks/{secret}", 404)
    x.patch(f"{at}/records/tasks/{secret}", 404, json={"title": "Changed"})
    x.post(f"{at}/records/tasks/{secret}/accept", 404, json={})
    r = x.c.get(f"/api{at}/records/tasks?project_id={p2}", headers=x.h)
    assert r.status_code == 403 or r.json()["total"] == 0


def test_money_is_hidden_from_people_without_finance(co):
    at = co["at"]
    for role in ("sales_manager", "workforce_manager", "safety_officer", "site_engineer", "site_supervisor", "contractor", "employee", "customer", "viewer"):
        co[role].get(f"{at}/finance", 403)
        co[role].get(f"{at}/finance?project_id={co['p1']}", 403 if role not in ("sales_manager", "workforce_manager") else 403)
        co[role].get(f"{at}/records/budgets", 403)
        co[role].get(f"{at}/export/expenses.csv", 403)
        assert "budget" not in co[role].get(f"/projects/{co['p1']}")
        for p in co[role].get(f"{at}/overview")["projects"]:
            assert not {"budget", "spent", "received"} & set(p)
    for role in ("safety_officer", "site_supervisor", "viewer"):
        co[role].get(f"{at}/records/customers", 403)
    co["site_supervisor"].get(f"{at}/records/employees")
    assert "daily_rate" not in co["site_supervisor"].get(f"{at}/records/employees/{co['made']['employees']}")


def test_administrators_cannot_approve_or_pay(co):
    owner, admin, finance, at = co["owner"], co["admin"], co["finance_manager"], co["at"]
    e = admin.post(f"{at}/records/expenses", 201, json={"project_id": co["p1"], "category": "Cement", "description": "Bags", "amount": 700, "spent_on": D()})
    assert e["status"] == "submitted" and "approve" not in e["actions"]
    admin.post(f"{at}/records/expenses/{e['id']}/approve", 409, json={})
    admin.patch(f"{at}/records/expenses/{e['id']}", json={"status": "approved", "decided_by": 1})
    assert owner.get(f"{at}/records/expenses/{e['id']}")["status"] == "submitted"  # a status cannot be typed in
    assert finance.post(f"{at}/records/expenses/{e['id']}/approve", json={})["state"] == "approved"
    admin.post(f"{at}/records/payments", 403, json={"expense_id": e["id"], "amount": 700, "paid_on": D()})
    assert finance.post(f"{at}/records/payments", 201, json={"expense_id": e["id"], "amount": 700, "paid_on": D()})["direction"] == "out"


def test_contractors_employees_and_clients_see_only_their_own(co):
    owner, at, p = co["owner"], co["at"], co["p1"]
    mine, theirs = co["made"], co["other"]
    new = lambda kind, **d: owner.post(f"{at}/records/{kind}", 201, json=d)["id"]  # noqa: E731
    t1, t2 = new("tasks", project_id=p, title="Brickwork", contractor_id=mine["contractors"]), new("tasks", project_id=p, title="Wiring", contractor_id=theirs["contractors"])
    t3 = new("tasks", project_id=p, title="Cleaning", employee_id=mine["employees"])
    k1, k2 = (new("contracts", project_id=p, contractor_id=i, title="Deal", value=10) for i in (mine["contractors"], theirs["contractors"]))
    line = [{"description": "Stage 1", "rate": 100}]
    i1, i2 = (new("invoices", project_id=p, customer_id=c, issued_on=D(), due_on=D(9), lines=line) for c in (mine["customers"], theirs["customers"]))
    ids = lambda who, kind: {x["id"] for x in co[who].get(f"{at}/records/{kind}")["items"]}  # noqa: E731
    assert ids("contractor", "tasks") == {t1} and ids("employee", "tasks") == {t3}
    assert k1 in ids("contractor", "contracts") and k2 not in ids("contractor", "contracts")
    assert ids("contractor", "contractors") == {mine["contractors"]} and ids("employee", "employees") == {mine["employees"]}
    assert "rating" not in co["contractor"].get(f"{at}/records/contractors/{mine['contractors']}")
    assert ids("customer", "invoices") == set()  # drafts are not shown
    owner.post(f"{at}/records/invoices/{i1}/issue", json={}), owner.post(f"{at}/records/invoices/{i2}/issue", json={})
    assert ids("customer", "invoices") == {i1}
    co["customer"].get(f"{at}/records/invoices/{i2}", 404)
    co["customer"].get(f"{at}/records/tasks", 403)
    co["contractor"].get(f"{at}/records/tasks/{t2}", 404)
    # They can hand work in, but not accept it themselves.
    done = co["contractor"].post(f"{at}/records/tasks/{t1}/progress", json={"status": "submitted", "note": "Finished"})
    assert done["status"] == "submitted" and "accept" not in done["actions"]
    co["contractor"].post(f"{at}/records/tasks/{t1}/accept", 409, json={})
    co["contractor"].patch(f"{at}/records/tasks/{t1}", 403, json={"weight": 50})
    assert co["project_manager"].post(f"{at}/records/tasks/{t1}/accept", json={})["status"] == "done"
    r = co["customer"].post(f"{at}/records/site-notes", 201, json={"project_id": p, "kind": "request", "title": "Move a socket"})
    assert r["kind"] == "request"
    co["customer"].post(f"{at}/records/site-notes", 403, json={"project_id": p, "kind": "instruction", "title": "Work at night"})


def test_nobody_raises_their_own_access(co):
    at, uid = co["at"], lambda r: co[r].user["id"]
    for role in ("admin", "finance_manager", "project_manager", "viewer"):
        assert co[role].c.patch(f"/api{at}/people/{uid(role)}", headers=co[role].h, json={"role": "owner"}).status_code in (403, 409)
    admin = co["admin"]
    admin.patch(f"{at}/people/{uid('viewer')}", 403, json={"role": "admin"})
    admin.patch(f"{at}/people/{uid('owner')}", 403, json={"status": "suspended"})
    admin.patch(f"{at}/people/{uid('viewer')}", 403, json={"role": "finance_manager"})         # includes payments, which administrators lack
    admin.patch(f"{at}/people/{uid('viewer')}", 403, json={"grants": ["payments.manage"]})
    admin.post(f"{at}/roles", 403, json={"name": "Cashier", "permissions": ["payments.manage"]})
    admin.post(f"{at}/invites", 403, json={"email": "new-owner@example.com", "role": "owner"})
    co["project_manager"].post(f"{at}/invites", 403, json={"email": "x@example.com", "role": "viewer"})
    co["project_manager"].patch(f"/projects/{co['p1']}/members/{uid('viewer')}", 403, json={"role": "finance_manager"})
    co["project_manager"].patch(f"/projects/{co['p1']}/members/{uid('project_manager')}", 409, json={"role": "safety_officer"})
    co["viewer"].patch(at, 403, json={"name": "Mine"})
    co["site_engineer"].get(f"{at}/people", 403)


def test_custom_role_grants_and_limits(co, signup):
    owner, at = co["owner"], co["at"]
    role = owner.post(f"{at}/roles", 201, json={"name": "Store keeper", "permissions": ["procurement.view", "procurement.stock"]})["id"]
    owner.post(f"{at}/roles", 422, json={"name": "Odd", "permissions": ["everything"]})
    owner.post(f"{at}/invites", 201, json={"email": "rb-store@example.com", "role": role, "projects": [{"project_id": co["p1"]}]})
    keeper = signup("rb-store@example.com", "Sam Store")
    invite = keeper.get("/my-invites")[0]
    assert invite["role_label"] == "Store keeper"
    keeper.post(f"/my-invites/{invite['id']}/accept")
    keeper.get(f"{at}/records/materials")
    keeper.post(f"{at}/records/materials", 403, json={"name": "Gravel"})
    uid = keeper.user["id"]
    owner.patch(f"{at}/people/{uid}", json={"grants": ["procurement.create"]})
    keeper.post(f"{at}/records/materials", 201, json={"name": "Gravel"})
    owner.patch(f"{at}/people/{uid}", json={"revokes": ["procurement.view"]})
    keeper.get(f"{at}/records/materials", 403)
    owner.delete(f"{at}/roles/{role.split(':')[1]}", 409)
    owner.patch(f"{at}/people/{uid}", json={"status": "suspended"})
    keeper.get(f"{at}/records/materials", 404)
    keeper.get(f"/projects/{co['p1']}", 404)
    assert keeper.get("/orgs") == []
    owner.patch(f"{at}/people/{uid}", json={"status": "active"})
    owner.delete(f"{at}/people/{uid}")
    keeper.get(f"/projects/{co['p1']}", 404)
    trail = " ".join(x["action"] for x in owner.get(f"{at}/activity?module=People"))
    for action in ("Role created", "Person invited", "Invitation accepted", "Permissions changed", "Access suspended", "Access restored", "Person removed"):
        assert action in trail


def test_invitations_are_personal_and_single_use(co, signup):
    owner, at = co["owner"], co["at"]
    thief = signup("rb-thief@example.com", "Theo Thief")
    i = owner.post(f"{at}/invites", 201, json={"email": "rb-late@example.com", "role": "sales_manager"})
    assert i["email_sent"] and i["status"] == "pending"
    first = link_for("rb-late@example.com")
    thief.post(f"/org-invites/{first}/accept", 403)
    owner.post(f"{at}/invites/{i['id']}/resend")
    second = link_for("rb-late@example.com")
    late = signup("rb-late@example.com", "Lara Late")
    late.post(f"/org-invites/{first}/accept", 404)   # a newer email replaced this link
    late.post(f"/org-invites/{second}/accept")
    late.post(f"/org-invites/{second}/accept", 404)  # used
    gone = owner.post(f"{at}/invites", 201, json={"email": "rb-gone@example.com", "role": "sales_manager"})
    owner.delete(f"{at}/invites/{gone['id']}")
    thief.get(f"/org-invites/{link_for('rb-gone@example.com')}", 404)
    from backend.app.core.database import SessionLocal
    from backend.app.models.org import OrgInvite
    old = owner.post(f"{at}/invites", 201, json={"email": "rb-old@example.com", "role": "sales_manager"})
    with SessionLocal() as db:
        row = db.get(OrgInvite, old["id"])
        assert link_for("rb-old@example.com") not in row.token_hash  # only a hash is stored
        row.expires_at -= timedelta(days=8)
        db.commit()
    thief.get(f"/org-invites/{link_for('rb-old@example.com')}", 404)
    assert next(x for x in owner.get(f"{at}/people")["invites"] if x["id"] == old["id"])["status"] == "expired"
    assert thief.get("/orgs") == []  # the same email domain opens nothing


def test_the_last_owner_stays(co):
    owner, at = co["owner"], co["at"]
    uid = owner.user["id"]
    owner.delete(f"{at}/people/{uid}", 409)
    owner.patch(f"{at}/people/{uid}", 409, json={"role": "viewer"})


def test_one_person_two_organisations(co, signup):
    late = co["finance_manager"]
    mine = late.post("/orgs", 201, json={"name": "Side Business"})
    assert {o["role"] for o in late.get("/orgs")} == {"owner", "finance_manager"}
    late.post(f"/orgs/{mine['id']}/records/customers", 201, json={"name": "Private client"})
    late.get(f"/orgs/{mine['id']}/people")
    co["owner"].get(f"/orgs/{mine['id']}/people", 404)
    assert all(x["name"] != "Private client" for x in co["owner"].get(f"{co['at']}/records/customers")["items"])


def test_work_goes_only_to_people_who_can_open_it(co):
    o, at, p = co["owner"], co["at"], co["p1"]
    ids = {x["role"]: x["user_id"] for x in o.get(f"{at}/people")["people"]}
    for role, status in (("customer", 422), ("sales_manager", 422), ("employee", 201), ("contractor", 201)):
        o.post(f"{at}/records/tasks", status, json={"project_id": p, "title": f"For {role}", "assignee_id": ids[role]})
    # The same person, but a project they are not on.
    o.post(f"{at}/records/tasks", 422, json={"project_id": co["p2"], "title": "Elsewhere", "assignee_id": ids["employee"]})
    o.post(f"{at}/records/leads", 422, json={"title": "Lead", "assigned_to": ids["site_supervisor"]})
    lead = o.post(f"{at}/records/leads", 201, json={"title": "Lead", "assigned_to": ids["sales_manager"]})
    assert lead["assigned_to"] == ids["sales_manager"]


# The four roles of a site. What each may open or change besides business records; everything else must answer 403.
FOUR = ("owner", "site_engineer", "site_supervisor", "contractor")


def test_the_four_site_roles_on_every_area(co):
    at, p1 = co["at"], co["p1"]
    owner = co["owner"]
    cam = owner.post("/cameras", 201, json={"project_id": p1, "name": "Gate", "source_type": "webcam"})["id"]
    doc = owner.post("/site-data/documents/upload", data={"project_id": str(p1), "title": "Plan"}, files={"file": ("plan.pdf", b"%PDF-1.4 plan", "application/pdf")})["id"]
    visit = {"project_id": p1, "title": "Scaffold check", "checklist": ["Guard rails"], "scheduled_for": D(1) + "T09:00:00Z"}
    everyone, staff, none = set(FOUR), {"owner", "site_engineer", "site_supervisor"}, {"owner"}
    engineer = {"owner", "site_engineer"}
    checks = [  # (who may, method, path, body)
        (everyone, "get", "/projects", {}), (everyone, "get", f"/projects/{p1}", {}), (everyone, "get", f"{at}/overview", {}), (everyone, "get", f"/dashboard?project_id={p1}", {}),
        (everyone, "get", f"/violations?project_id={p1}", {}),
        # sites
        (none, "patch", f"/projects/{p1}", {"json": {"name": "Assigned"}}),
        (none, "post", f"/projects/{p1}/members", {"json": {"user_id": 10 ** 6, "role": "viewer"}}),
        # users and administration
        (none, "patch", at, {"json": {"name": "RB Builders"}}),
        (none, "post", f"{at}/invites", {"json": {"email": "four@example.com", "role": "viewer", "projects": [{"project_id": p1}]}}),
        (none, "patch", f"{at}/people/{co['viewer'].user['id']}", {"json": {"role": "viewer"}}),
        (none, "post", f"{at}/roles", {"json": {"name": "Four {role}", "permissions": ["tasks.view"]}}),
        # cameras and analysis
        (staff, "get", f"/cameras?project_id={p1}", {}), (staff, "get", f"/uploads?project_id={p1}", {}),
        (engineer, "patch", f"/cameras/{cam}", {"json": {"name": "Gate"}}), (engineer, "post", "/cameras", {"json": {"project_id": p1, "name": "Cam {role}", "source_type": "webcam"}}),
        # reports and inspections
        (engineer, "get", f"/reports/summary?project_id={p1}", {}), (engineer, "get", f"/reports/violations.csv?project_id={p1}", {}),
        (engineer, "get", f"/reports/safety.pdf?project_id={p1}", {}), (engineer, "post", "/inspections", {"json": visit}),
        # money
        (none, "get", f"{at}/finance?project_id={p1}", {}), (none, "get", f"{at}/sales", {}),
        # documents: everyone here may read and add, only the owner may delete (checked last)
        (everyone, "get", f"/site-data/documents?project_id={p1}", {}), (none, "delete", f"/site-data/documents/{doc}", {}),
    ]
    wrong = []
    for may, method, path, body in checks:
        for role in reversed(FOUR):  # the owner last, because some requests change something
            sent = {"json": {k: v.replace("{role}", role) if isinstance(v, str) else v for k, v in body["json"].items()}} if "json" in body else {}
            r = getattr(co[role].c, method)(f"/api{path}", headers=co[role].h, **sent)
            ok = r.status_code != 403 and r.status_code < 500 if role in may else r.status_code in (403, 404)
            if not ok:
                wrong.append((role, method, path, r.status_code, r.text[:120]))
    assert not wrong, "\n".join(map(str, wrong))
    for role in FOUR[1:]:  # the activity log shows other people's work only to those who may see it
        assert {e["user"] for e in co[role].get(f"{at}/activity")} <= {co[role].user["full_name"]}, role


def test_the_four_site_roles_on_a_violation(co):
    """Engineer and supervisor see every violation of their site, a contractor only what concerns them, and only the owner closes."""
    p1 = co["p1"]
    made = co["owner"].post("/violations", 201, data={"project_id": p1, "category": "housekeeping", "severity": "high", "description": "Loose boards at the hoist"})
    vid = made["id"]
    for role, code in {"owner": 200, "site_engineer": 200, "site_supervisor": 200, "contractor": 404}.items():
        co[role].get(f"/violations/{vid}", code)
        assert (vid in [v["id"] for v in co[role].get(f"/violations?project_id={p1}")["items"]]) == (code == 200), role
    act = f"/violations/{vid}/actions"
    due = {"action": "assign", "assigned_to": co["contractor"].user["id"], "due_date": D(2), "corrective_action": "Clear the boards"}
    co["site_supervisor"].post(act, 403, json=due)
    co["contractor"].post(act, 404, json=due)
    if co["owner"].get(f"/violations/{vid}")["status"] == "needs_review":
        co["site_supervisor"].post(act, 403, json={"action": "confirm"})
        co["site_engineer"].post(act, json={"action": "confirm"})
    co["site_engineer"].post(act, json=due)
    assert co["contractor"].get(f"/violations/{vid}")["id"] == vid  # now it concerns them
    co["contractor"].post(act, json={"action": "resolve", "note": "Boards removed"})
    for role in ("contractor", "site_supervisor", "site_engineer"):
        co[role].post(act, 403, json={"action": "close", "note": "ok"})
    co["owner"].post(act, json={"action": "close", "note": "Checked on site"})
