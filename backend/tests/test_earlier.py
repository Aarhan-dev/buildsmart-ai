"""Records from the version where each owner kept one private document."""
import json

from backend.tests.helpers import project_payload


def test_earlier_records_come_in_once(signup):
    from backend.app.core.database import SessionLocal
    from backend.app.models.workspace import UserWorkspace
    u = signup("earlier@example.com", "Edda Earlier")
    org = u.post("/orgs", 201, json={"name": "Earlier Co"})["id"]
    at = f"/orgs/{org}"
    data = {
        "projects": [{"id": "proj_17", "name": "Legacy", "project_code": "LEG-1", "location": "Baner", "start_date": "2025-01-01", "expected_end_date": "2027-01-01", "budget": 1000, "category_budgets": {"Materials": 600}}],
        "towers": [{"id": "t1", "project_id": "proj_17", "name": "Tower A"}],
        "units": [{"id": "u1", "project_id": "proj_17", "tower_id": "t1", "flat_no": "101", "floor_number": 1, "bhk": "2 BHK", "carpet_area": 800, "total_price": 500, "status": "sold", "customer_id": "c1"}],
        "customers": [{"id": "c1", "name": "Meera", "phone": "98", "email": "m@example.com", "project_id": "proj_17", "unit_id": "u1", "agreement_value": 500, "booking_date": "2025-02-01", "stage": "sold"},
                      {"id": "c2", "name": "Anil", "phone": "97", "email": "", "stage": "site_visit", "project_id": "proj_17", "unit_id": ""}],
        "payments": [{"id": "p1", "customer_id": "c1", "unit_id": "u1", "amount": 200, "date": "2025-02-02", "payment_method": "UPI", "receipt_no": "R-77"}],
        "contractors": [{"id": "k1", "name": "Raj", "company": "Raj Civil", "phone": "96", "category": "Civil", "contract_value": 300, "assigned_project_id": "proj_17", "amount_paid": 100}],
        "vendors": [{"id": "v1", "name": "Steel Co", "company": "", "phone": "", "category": "Steel"}],
        "expenses": [{"id": "e1", "project_id": "proj_17", "amount": 80, "category": "Materials", "date": "2025-03-01", "vendor_id": "v1", "description": "Rebar", "payment_status": "paid"},
                     {"id": "e2", "project_id": "proj_17", "amount": 20, "category": "Labour", "date": "2025-03-02", "description": "Crew", "payment_status": "pending"}],
        "materials": [{"id": "m1", "project_id": "proj_17", "name": "Cement", "unit": "Bags", "current_stock": 40, "min_stock_level": 10, "purchase_rate": 5}],
        "workers": [{"id": "w1", "project_id": "proj_17", "worker_code": "W-1", "name": "Sunil", "role": "Mason", "contractor_id": "k1", "joining_date": "2025-01-05", "status": "active"}],
        "milestones": [{"id": "ms", "project_id": "proj_17", "name": "Plinth", "target_date": "2025-06-01", "status": "completed"}],
        "tasks": [{"id": "ts", "project_id": "proj_17", "name": "Slab", "start_date": "2025-06-02", "deadline": "2025-07-01", "priority": "urgent", "status": "completed", "progress_pct": 100, "assigned_person": "Vik"}],
        "dailyReports": [{"id": "d1", "project_id": "proj_17", "date": "2025-04-01", "weather": "Dry", "workers_count": 9, "work_completed": "Columns"}, "broken"],
    }
    with SessionLocal() as db:
        db.add(UserWorkspace(user_id=u.user["id"], data=json.dumps(data)))
        db.commit()
    assert {x["label"]: x["count"] for x in u.get(f"{at}/onboarding")["earlier_records"]}["expenses"] == 2
    u.post(f"{at}/import-earlier")
    u.post(f"{at}/import-earlier", 409)
    assert u.get(f"{at}/onboarding")["earlier_records"] == []
    f = u.get(f"{at}/finance")
    assert (f["budget"], f["spent"], f["paid"], f["invoiced"], f["received"]) == (600, 100, 80, 500, 200)
    rows = lambda k: u.get(f"{at}/records/{k}")["items"]  # noqa: E731
    assert rows("units")[0]["customer_name"] == "Meera" and rows("units")[0]["building"] == "Tower A"
    assert rows("leads")[0]["stage"] == "qualified" and rows("materials")[0]["stock"] == 40
    assert "paid" not in str(rows("contractors")[0]).lower() or "100" in rows("contractors")[0]["notes"]
    assert "Vik" in rows("tasks")[0]["description"] and rows("employees")[0]["projects"][0]["name"] == "Legacy"
    assert u.get("/projects")[0]["progress"] == 100
    # New numbers continue after the ones handed out here.
    c = rows("customers")[0]["id"]
    n = u.post(f"{at}/records/invoices", 201, json={"project_id": u.get("/projects")[0]["id"], "customer_id": c, "issued_on": "2025-01-01", "due_on": "2025-01-01", "lines": [{"description": "x", "rate": 1}]})
    assert n["number"] == "INV-0002"


def test_the_open_organisation_narrows_every_list(signup):
    u = signup("two-orgs@example.com", "Tova Two")
    a, b = (u.post("/orgs", 201, json={"name": n})["id"] for n in ("First Co", "Second Co"))
    for org, name in ((a, "In first"), (b, "In second")):
        u.post("/projects", 201, json=project_payload(name=name, code=f"TO-{org}", org_id=org))
    assert len(u.get("/projects")) == 2
    u.h["X-Org"] = str(b)
    assert [p["name"] for p in u.get("/projects")] == ["In second"]
    assert u.get("/dashboard")["projects"] == 1
    u.h["X-Org"] = "1"  # somebody else's: opens nothing
    assert u.get("/projects") == []


def test_projects_from_before_organisations_are_adopted_at_start(client, signup):
    """The first start after the update, on a database that already holds projects and teams."""
    from backend.app.core.database import SessionLocal
    from backend.app.models.org import Organisation, OrgMember
    from backend.app.models.safety import ProjectMember, ProjectProfile
    from backend.app.services.organisations import adopt_projects
    old, mate = signup("old-owner@example.com", "Omar Old"), signup("old-mate@example.com", "Mia Mate")
    pid = old.post("/projects", 201, json=project_payload(name="Before", code="BF-1"))["id"]
    with SessionLocal() as db:
        db.add(ProjectMember(project_id=pid, user_id=mate.user["id"], role="site_engineer", work_zones=[]))
        mine = [m.org_id for m in db.query(OrgMember).filter(OrgMember.user_id.in_([old.user["id"], mate.user["id"]]))]
        db.query(ProjectProfile).filter(ProjectProfile.project_id == pid).update({"org_id": None})
        db.query(OrgMember).filter(OrgMember.org_id.in_(mine)).delete()
        db.commit()
        assert adopt_projects(db) == 1
        org = db.query(ProjectProfile).filter(ProjectProfile.project_id == pid).one().org_id
        assert {(m.user_id, m.role) for m in db.query(OrgMember).filter(OrgMember.org_id == org)} == {(old.user["id"], "owner"), (mate.user["id"], "site_engineer")}
        assert adopt_projects(db) == 0 and db.get(Organisation, org)
    assert pid in [p["id"] for p in mate.get("/projects")]
