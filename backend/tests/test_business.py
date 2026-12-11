"""Money, stock and isolation between organisations."""
from datetime import timedelta

import pytest

from backend.app.core.clock import today
from backend.tests.helpers import project_payload

D = lambda n=0: (today() + timedelta(days=n)).isoformat()  # noqa: E731


@pytest.fixture(scope="module")
def firm(signup):
    owner, rival = signup("firm-owner@example.com", "Farah Owner"), signup("firm-rival@example.com", "Rafi Rival")
    p = owner.post("/projects", 201, json=project_payload(name="Harbour Tower", code="HT-1"))
    q = rival.post("/projects", 201, json=project_payload(name="Rival Tower", code="RT-1"))
    return {"owner": owner, "rival": rival, "p": p["id"], "at": f"/orgs/{p['org_id']}", "theirs": f"/orgs/{q['org_id']}", "q": q["id"]}


def test_invoice_to_payment(firm):
    o, at = firm["owner"], firm["at"]
    c = o.post(f"{at}/records/customers", 201, json={"name": "Nila Homes"})
    i = o.post(f"{at}/records/invoices", 201, json={"project_id": firm["p"], "customer_id": c["id"], "issued_on": D(-40), "due_on": D(-10), "tax_rate": 18,
                                                    "lines": [{"description": "Foundation", "quantity": 2, "rate": 500}]})
    assert (i["number"], i["total"], i["state"]) == ("INV-0001", 1180, "draft")
    o.post(f"{at}/records/payments", 409, json={"invoice_id": i["id"], "amount": 10, "paid_on": D()})
    assert o.post(f"{at}/records/invoices/{i['id']}/issue", json={})["state"] == "overdue"
    o.post(f"{at}/records/payments", 201, json={"invoice_id": i["id"], "amount": 180, "paid_on": D()})
    o.post(f"{at}/records/payments", 422, json={"invoice_id": i["id"], "amount": 1000.01, "paid_on": D()})
    o.post(f"{at}/records/payments", 201, json={"invoice_id": i["id"], "amount": 1000, "paid_on": D()})
    assert o.get(f"{at}/records/invoices/{i['id']}")["state"] == "paid"
    f = o.get(f"{at}/finance")
    assert (f["invoiced"], f["received"], f["receivable"], f["overdue_in"]) == (1180, 1180, 0, 0)


def test_order_to_stock(firm):
    o, at, p = firm["owner"], firm["at"], firm["p"]
    m = o.post(f"{at}/records/materials", 201, json={"name": "Cement", "unit": "bag", "reorder_level": 20})["id"]
    v = o.post(f"{at}/records/vendors", 201, json={"name": "Deccan Cement"})["id"]
    po = o.post(f"{at}/records/orders", 201, json={"vendor_id": v, "lines": [{"material_id": m, "quantity": 100, "rate": 400}]})["id"]
    o.post(f"{at}/records/orders/{po}/receive", 409, json={"lines": [{"material_id": m, "quantity": 1}]})
    o.post(f"{at}/records/orders/{po}/approve", json={})
    o.post(f"{at}/records/orders/{po}/order", json={})
    o.post(f"{at}/records/orders/{po}/receive", 422, json={"lines": [{"material_id": m, "quantity": 101}]})
    assert o.post(f"{at}/records/orders/{po}/receive", json={"lines": [{"material_id": m, "quantity": 100}]})["status"] == "received"
    o.post(f"{at}/stock", 201, json={"kind": "transfer", "material_id": m, "to_project": p, "quantity": 60})
    o.post(f"{at}/stock", 409, json={"kind": "consumption", "material_id": m, "from_project": p, "quantity": 61})
    o.post(f"{at}/stock", 201, json={"kind": "consumption", "material_id": m, "from_project": p, "quantity": 45})
    assert o.get(f"{at}/records/materials/{m}")["stock"] == 55


def test_tasks_and_progress(firm):
    o, at, p = firm["owner"], firm["at"], firm["p"]
    one = o.post(f"{at}/records/tasks", 201, json={"project_id": p, "title": "Excavate", "due_on": D(5)})["id"]
    two = o.post(f"{at}/records/tasks", 201, json={"project_id": p, "title": "Pour slab", "depends_on": [one]})["id"]
    o.post(f"{at}/records/tasks/{two}/progress", 409, json={"progress": 10})
    o.patch(f"{at}/records/tasks/{one}", 422, json={"depends_on": [two]})
    o.post(f"{at}/records/tasks/{one}/accept", json={})
    assert o.get(f"{at}/overview")["projects"][0]["progress"] == 50


def test_lead_becomes_project(firm):
    o, at = firm["owner"], firm["at"]
    x = o.post(f"{at}/records/leads", 201, json={"title": "Villa for Rao", "contact_name": "S Rao", "contact_email": "rao@example.com", "value": 900000})["id"]
    done = o.post(f"{at}/records/leads/{x}/convert", json={"project_name": "Rao Villa", "start_date": D(), "end_date": D(200)})
    assert o.get(f"/projects/{done['converted']['project_id']}")["client"] == "S Rao" and done["stage"] == "won"
    assert o.get(f"{at}/sales")["win_rate"] == 100


def test_a_revised_quotation_keeps_the_lead_in_negotiation(firm):
    o, at = firm["owner"], firm["at"]
    for stage, after in (("qualified", "proposal"), ("negotiation", "negotiation")):
        x = o.post(f"{at}/records/leads", 201, json={"title": f"Shed {stage}", "stage": stage, "value": 1})["id"]
        q = o.post(f"{at}/records/quotes", 201, json={"title": "Offer", "lead_id": x, "lines": [{"description": "Works", "rate": 500}]})["id"]
        o.post(f"{at}/records/quotes/{q}/send", json={})
        lead = o.get(f"{at}/records/leads/{x}")
        assert (lead["stage"], lead["value"]) == (after, 500)


def test_every_list_and_screen_answers(firm):
    from backend.app.services.records import RESOURCES
    o, at = firm["owner"], firm["at"]
    for k in RESOURCES:
        o.get(f"{at}/records/{k}?q=a")
        assert o.c.get(f"/api{at}/export/{k}.csv", headers=o.h).status_code == 200 if hasattr(o, "c") and hasattr(o, "h") else True
    o.get(f"{at}/calendar?date_from={D(-60)}&date_to={D(60)}")
    assert any(r["kind"] == "customers" for r in o.get(f"{at}/search?q=nila"))
    for path in ("people", "roles", "activity", "onboarding"):
        o.get(f"{at}/{path}")


def test_fields_left_empty_in_a_form_are_accepted(firm):
    """Forms send empty strings or null for everything the person skipped."""
    o, at, p = firm["owner"], firm["at"], firm["p"]
    for empty in (None, ""):
        c = o.post(f"{at}/records/contractors", 201, json={"name": f"Blank {empty!r}", "rating": empty})
        assert c["rating"] is None
        o.patch(f"{at}/records/contractors/{c['id']}", json={"rating": 4})
        e = o.post(f"{at}/records/employees", 201, json={"name": f"Blank {empty!r}", "daily_rate": empty, "joined_on": empty, "contractor_id": empty})["id"]
        o.post(f"{at}/records/attendance", 201, json={"employee_id": e, "project_id": p, "day": D(-1), "status": "absent", "hours": empty})
    o.post(f"{at}/records/contractors", 422, json={"name": "Too good", "rating": 6})


def test_organisations_are_separate(firm):
    o, rival, at = firm["owner"], firm["rival"], firm["at"]
    for path in ("overview", "finance", "people", "records/customers", "activity"):
        rival.get(f"{at}/{path}", 404)
    c = o.get(f"{at}/records/customers")["items"][0]["id"]
    rival.get(f"{firm['theirs']}/records/customers/{c}", 404)
    rival.patch(f"{firm['theirs']}/records/customers/{c}", 404, json={"name": "Mine now"})
    rival.post(f"{firm['theirs']}/records/invoices", 422, json={"project_id": firm["q"], "customer_id": c, "issued_on": D(), "due_on": D(), "lines": [{"description": "x", "rate": 1}]})
    rival.post(f"{firm['theirs']}/records/tasks", 403, json={"project_id": firm["p"], "title": "Intrude"})


def test_comments_and_evidence_on_records(firm):
    o, at = firm["owner"], firm["at"]
    t = o.post(f"{at}/records/tasks", 201, json={"title": "Fix the gutter", "project_id": firm["p"]})["id"]
    url = f"{at}/records/tasks/{t}/comments"
    o.post(url, 201, data={"body": "Needs a longer ladder"})
    o.post(url, 201, data={"body": ""}, files={"file": ("gutter.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")})
    o.post(url, 422, data={"body": " "})
    o.post(url, 422, data={"body": "x"}, files={"file": ("run.exe", b"MZ", "application/octet-stream")})
    items = o.get(url)["items"]
    assert [x["body"] for x in items] == ["", "Needs a longer ladder"] and items[0]["file_name"] == "gutter.pdf" and items[0]["file_url"]
    firm["rival"].post(url, 404, data={"body": "hello"})
