"""Fills the LOCAL development database with one example organisation, through the real API.

    venv/bin/python scripts/sample_data.py

Every record is invented and lives only in .local/dev.db. The script refuses any other database.
Sign in with one of the addresses below and the password in PASSWORD.
"""
import json
import os
import random
import re
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
(ROOT / ".local").mkdir(exist_ok=True)
os.environ.update(
    APP_ENV="development", DATABASE_URL=f"sqlite:///{ROOT}/.local/dev.db", UPLOAD_DIR=str(ROOT / ".local/uploads"), STORAGE_PROVIDER="local",
    EMAIL_PROVIDER="console", APP_URL="http://localhost:3000", CORS_ORIGINS="http://localhost:3000", SUPABASE_URL="", SUPABASE_SERVICE_ROLE_KEY="",
    SECRET_KEY="local-development-only-not-a-secret-0123456789", OTP_MAX_SENDS_PER_IP_PER_HOUR="1000")

from backend.app.services import email_service  # noqa: E402

MAIL: list[tuple[str, str]] = []
email_service.send_email = lambda to, subject, text, html: MAIL.append((to, text))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.core.clock import today, use_zone  # noqa: E402
from backend.main import app  # noqa: E402

PASSWORD = "Sample-site-360"
PEOPLE = {
    "admin": ("Meera Joshi", "Operations director"), "project_manager": ("Arjun Nair", "Project manager"), "site_engineer": ("Kavya Rao", "Structural engineer"),
    "site_supervisor": ("Imran Shaikh", "Site supervisor"), "safety_officer": ("Lina Fernandes", "Safety officer"), "finance_manager": ("Dev Malhotra", "Finance manager"),
    "sales_manager": ("Sara Khan", "Sales manager"), "contractor": ("Ravi Patil", "Patil Formwork"), "employee": ("Joseph Dsouza", "Bar bender"), "customer": ("Anita Desai", "Client"),
}
rnd = random.Random(360)
ZONE = os.environ.get("TZ") or os.path.realpath("/etc/localtime").split("zoneinfo/")[-1]  # this computer's zone, so "today" is today here
use_zone(ZONE)
T = today()
D = lambda n=0: (T + timedelta(days=n)).isoformat()  # noqa: E731


class Person:
    def __init__(self, c, r):
        self.c, self.user, self.h = c, r["user"], {"Authorization": f"Bearer {r['access_token']}"}

    def call(self, method, path, body=None, **kw):
        r = getattr(self.c, method)(f"/api{path}", headers=self.h, **({"json": body} if body is not None else {}), **kw)
        if r.status_code >= 400:
            raise SystemExit(f"{method.upper()} {path}: {r.status_code} {r.text[:500]}\n{json.dumps(body, default=str)[:500]}")
        return r.json()

    def get(self, path): return self.call("get", path)
    def post(self, path, body=None, **kw): return self.call("post", path, body if body is not None or kw else {}, **kw)
    def patch(self, path, body): return self.call("patch", path, body)
    def put(self, path, body): return self.call("put", path, body)


def mail(to, pattern):
    return next(m for m in (re.search(pattern, t) for a, t in reversed(MAIL) if a == to) if m).group(1)


def run(c: TestClient) -> None:
    owner_mail = "owner.sample@example.com"
    if c.post("/api/auth/login", json={"email": owner_mail, "password": PASSWORD}).status_code == 200:
        raise SystemExit("The sample organisation is already there. Delete .local/dev.db to start again.")
    c.post("/api/auth/send-signup-otp", json={"email": owner_mail, "full_name": "Nikhil Deshmukh"}).raise_for_status()
    r = c.post("/api/auth/verify-signup-otp", json={
        "email": owner_mail, "otp": mail(owner_mail, r"\b(\d{6})\b"), "full_name": "Nikhil Deshmukh", "password": PASSWORD, "title": "Managing director", "focus": "business",
        "organisation": {"name": "Deshmukh Constructions", "kind": "General contractor", "location": "Pune", "country": "India", "size": "51 to 200",
                         "preferences": {"currency": "INR", "time_zone": "Asia/Kolkata", "date_format": "DD/MM/YYYY"}}})
    r.raise_for_status()
    o = Person(c, r.json())
    org = o.get("/orgs")[0]["id"]
    at = f"/orgs/{org}"
    new = lambda records, /, **b: o.post(f"{at}/records/{records}", b)  # noqa: E731
    do = lambda kind, i, action, **b: o.post(f"{at}/records/{kind}/{i}/{action}", b)  # noqa: E731

    # --- customers, contractors, vendors
    customers = [new("customers", name=n, company=co, email=e, phone=p, address=a)["id"] for n, co, e, p, a in [
        ("Anita Desai", "Riverside Housing Society", "client.sample@example.com", "+91 98200 11021", "Baner Road, Pune"), ("Farhan Qureshi", "Qureshi Logistics", "farhan.sample@example.com", "+91 98200 11022", "Chakan MIDC, Pune"),
        ("Sunita Rao", "", "sunita.sample@example.com", "+91 98200 11023", "Kothrud, Pune"), ("Mark Pereira", "Pereira Hospitality", "mark.sample@example.com", "+91 98200 11024", "Panaji, Goa")]]
    contractors = [new("contractors", name=n, contact_name=p, service=s, rating=g, email=e, phone="+91 98900 2200" + str(i))["id"] for i, (n, p, s, g, e) in enumerate([
        ("Patil Formwork", "Ravi Patil", "Formwork and shuttering", 4, "contractor.sample@example.com"), ("Sai Electricals", "Sanjay Kale", "Electrical", 5, "sai.sample@example.com"), ("BlueLine Plumbing", "Asha More", "Plumbing", 3, "blueline.sample@example.com")])]
    vendors = [new("vendors", name=n, category=k, contact_name=p, payment_terms="30 days")["id"] for n, k, p in [("Deccan Cement Depot", "Cement", "V. Kulkarni"), ("Sahyadri Steel", "Reinforcement steel", "M. Shinde"), ("Mula Aggregates", "Sand and aggregate", "P. Jagtap")]]

    # --- projects
    def project(name, code, start, end, status, customer, zones, phase, **kw):
        return o.post("/projects", {"org_id": org, "name": name, "code": code, "customer_id": customer, "project_type": kw.get("type", "Residential"), "status": status, "start_date": D(start), "expected_end_date": D(end),
                                    "organisation": {"client_name": kw["client"], "contact_name": "Imran Shaikh", "contact_phone": "+91 98220 33001"}, "address": {"line": kw["line"], "city": "Pune", "state": "Maharashtra", "country": "India"},
                                    "work_zones": zones, "construction": {"phase": phase, "floors": kw.get("floors"), "expected_workforce": kw.get("people"), "working_hours": "Mon to Sat, 08:00 to 18:00"},
                                    "safety": {"required_ppe": ["helmet", "vest"], "hazards": ["Work at height", "Lifting operations"], "inspection_frequency_days": 7, "emergency_contacts": [{"name": "Lina Fernandes", "role": "Safety officer", "phone": "+91 98220 33002"}]}})["id"]
    a = project("Riverside Heights", "RH-01", -240, 300, "active", customers[0], ["Tower A", "Tower B", "Podium", "Basement"], "Structure", client="Riverside Housing Society", line="Baner Road", floors=14, people=85)
    b = project("Chakan Cold Store", "CC-07", -120, 90, "active", customers[1], ["Main hall", "Loading dock"], "Envelope and facade", type="Industrial", client="Qureshi Logistics", line="MIDC Phase 2, Chakan", floors=2, people=40)
    v = project("Rao Residence", "RR-03", 25, 330, "planning", customers[2], ["Plot"], "Pre-construction", client="Sunita Rao", line="Kothrud", floors=3, people=12)

    # --- people with access
    roles = {"contractor": {"contractor_id": contractors[0]}, "customer": {"customer_id": customers[0]}}
    workers = []
    for i, (n, des, dep) in enumerate([("Joseph Dsouza", "Bar bender", "Structure"), ("Prakash Gaikwad", "Mason", "Structure"), ("Sunil Wagh", "Carpenter", "Formwork"), ("Mahesh Jadhav", "Crane operator", "Plant"), ("Vikas Pawar", "Electrician", "Services"),
                                       ("Rehan Ansari", "Mason", "Structure"), ("Ganesh Bhosale", "Helper", "General"), ("Tanvi Kulkarni", "Quantity surveyor", "Office"), ("Amol Salunke", "Scaffolder", "Structure"), ("Nasreen Sheikh", "Painter", "Finishing")]):
        workers.append(new("employees", name=n, code=f"E-{101 + i}", designation=des, department=dep, daily_rate=900 + 75 * i, joined_on=D(-400 + 25 * i), phone=f"+91 97300 44{i:03d}", email="employee.sample@example.com" if not i else "",
                           certifications=[{"name": "Work at height", "number": f"WH-{2200 + i}", "expires_on": D([18, 200, -6, 45, 320][i % 5])}] if i in (0, 2, 3, 8) else [])["id"])
    roles["employee"] = {"employee_id": workers[0]}
    team = {"owner": o}
    for role, (name, title) in PEOPLE.items():
        email = {"customer": "client.sample@example.com"}.get(role, f"{role.replace('_', '-')}.sample@example.com")
        projects = [] if role in ("admin", "finance_manager", "sales_manager") else [{"project_id": a, "role": role}] + ([{"project_id": b, "role": role}] if role in ("project_manager", "site_engineer", "safety_officer", "site_supervisor") else []) + ([{"project_id": v, "role": role}] if role in ("project_manager", "site_engineer") else [])
        o.post(f"{at}/invites", {"email": email, "role": role, "title": title, "projects": projects, **roles.get(role, {})})
        r = c.post("/api/auth/join", json={"token": mail(email, r"#/invite/([\w-]+)"), "full_name": name, "password": PASSWORD, "phone": ""})
        if r.status_code >= 400:
            raise SystemExit(f"join {role}: {r.text}")
        team[role] = Person(c, r.json())
    uid = {k: p.user["id"] for k, p in team.items()}

    # --- plan
    ms = {}
    for pid, rows in {a: [("Foundation complete", -150, -152), ("Podium slab complete", -60, -55), ("Tower A structure to floor 7", 12, None), ("Tower B structure to floor 7", 60, None), ("Services first fix", 130, None)],
                      b: [("Steel frame erected", -40, -38), ("Roof and wall panels", 9, None), ("Refrigeration plant ready", 55, None)], v: [("Drawings approved", 20, None), ("Excavation", 50, None)]}.items():
        for n, due, done in rows:
            ms[n] = new("milestones", project_id=pid, name=n, due_on=D(due), done_on=D(done) if done is not None else None, shared=True)["id"]
    def task(pid, title, m, start, due, status="todo", progress=0, after=(), who=None, weight=2, **kw):
        t = new("tasks", project_id=pid, title=title, milestone_id=ms.get(m), start_on=D(start), due_on=D(due), weight=weight, depends_on=list(after), **({"assignee_id": uid[who]} if who else {}), **kw)["id"]
        if status == "done":
            do("tasks", t, "accept")
        elif status != "todo" or progress:
            do("tasks", t, "progress", status=status, progress=progress, note="Waiting for the crane slot on the east side." if status == "blocked" else "")
        return t
    t1 = task(a, "Excavate and shore the basement", "Foundation complete", -235, -190, "done", who="site_engineer", weight=3, work_zone="Basement")
    t2 = task(a, "Raft foundation", "Foundation complete", -188, -152, "done", after=[t1], weight=4, work_zone="Basement")
    t3 = task(a, "Podium columns and slab", "Podium slab complete", -150, -56, "done", after=[t2], weight=4, work_zone="Podium")
    t4 = task(a, "Tower A, floors 1 to 4", "Tower A structure to floor 7", -54, -14, "done", after=[t3], weight=4, work_zone="Tower A")
    t5 = task(a, "Tower A, floor 5 reinforcement", "Tower A structure to floor 7", -13, -3, "in_progress", 70, [t4], "site_engineer", 2, priority="high", work_zone="Tower A")
    t6 = task(a, "Tower A, floor 5 formwork", "Tower A structure to floor 7", -8, 4, "in_progress", 45, [t4], None, 2, contractor_id=contractors[0], work_zone="Tower A")
    t7 = task(a, "Pour floor 5 slab", "Tower A structure to floor 7", 5, 8, after=[t5, t6], who="site_supervisor", priority="critical", work_zone="Tower A")
    task(a, "Tower A, floors 6 and 7", "Tower A structure to floor 7", 9, 30, after=[t7], weight=4, work_zone="Tower A")
    task(a, "Tower B, floors 1 to 3", "Tower B structure to floor 7", -20, 18, "blocked", 30, [t3], "site_engineer", 4, priority="high", work_zone="Tower B")
    task(a, "Edge protection on floor 5", "Tower A structure to floor 7", -4, 1, "submitted", 100, who="site_supervisor", weight=1, priority="high", work_zone="Tower A")
    task(a, "Cut and bend bars for floor 6", "Tower A structure to floor 7", -2, 6, "in_progress", 20, employee_id=workers[0], weight=1, work_zone="Podium")
    task(a, "Electrical conduits, floors 1 to 4", "Services first fix", 10, 45, contractor_id=contractors[1], weight=3)
    u1 = task(b, "Steel frame", "Steel frame erected", -110, -40, "done", weight=5, work_zone="Main hall")
    u2 = task(b, "Insulated wall panels", "Roof and wall panels", -36, 6, "in_progress", 75, [u1], "site_engineer", 4, work_zone="Main hall")
    task(b, "Roof sheeting", "Roof and wall panels", -20, 9, "in_progress", 60, [u1], "site_supervisor", 3, priority="high", work_zone="Main hall")
    task(b, "Dock levellers", "Refrigeration plant ready", 8, 25, after=[u2], weight=2, work_zone="Loading dock")
    task(v, "Structural drawings", "Drawings approved", -5, 15, "in_progress", 40, who="project_manager")

    # --- money
    for pid, rows in {a: [("Materials", 42000000), ("Labour", 23000000), ("Subcontractors", 28000000), ("Equipment", 9000000), ("Permits and fees", 2500000)], b: [("Materials", 15500000), ("Labour", 6400000), ("Subcontractors", 5200000), ("Equipment", 3100000)]}.items():
        for k, amount in rows:
            new("budgets", project_id=pid, category=k, amount=amount)
    def bill(pid, cat, desc, amount, when, paid=1.0, approve=True, **kw):
        e = new("expenses", project_id=pid, category=cat, description=desc, amount=amount, tax=round(amount * .18) if cat in ("Materials", "Subcontractors", "Equipment") else 0, spent_on=D(when), due_on=D(when + 30), **kw)
        if approve:
            do("expenses", e["id"], "approve")
            if paid:
                new("payments", expense_id=e["id"], amount=round(e["amount"] * paid), paid_on=D(min(0, when + 24)), reference=f"UTR{rnd.randint(10**8, 10**9)}")
    for m in range(8, 0, -1):
        bill(a, "Labour", f"Crew wages, period {9 - m}", 1150000 + rnd.randint(-120, 160) * 1000, -30 * m)
        bill(a, "Materials", ["Cement", "Reinforcement steel", "Sand and aggregate", "Ready-mix concrete"][m % 4], 2300000 + rnd.randint(-600, 900) * 1000, -30 * m + 6, vendor_id=vendors[m % 3], bill_number=f"B-{880 + m}", paid=1 if m > 1 else 0)
    for m in range(4, 0, -1):
        bill(b, "Labour", f"Crew wages, period {5 - m}", 620000 + rnd.randint(-60, 80) * 1000, -30 * m)
        bill(b, "Materials", ["Panels", "Structural steel", "Anchors and bolts", "Roof sheets"][m % 4], 2700000 + rnd.randint(-400, 700) * 1000, -30 * m + 3, vendor_id=vendors[1], paid=.5 if m == 1 else 1)
    bill(a, "Equipment", "Tower crane hire", 1450000, -48, paid=0)
    bill(a, "Subcontractors", "Formwork, floors 1 to 4", 2650000, -20, paid=0, contractor_id=contractors[0])
    bill(a, "Equipment", "Concrete pump, two days", 86000, -2, approve=False)
    bill(b, "Materials", "Extra door frames", 148000, -1, approve=False, vendor_id=vendors[1])
    bill(None, "Office", "Site office rent", 95000, -12)
    def invoice(pid, customer, title, amount, when, paid, terms=30, issue=True):
        i = new("invoices", project_id=pid, customer_id=customer, issued_on=D(when), due_on=D(when + terms), tax_rate=18, lines=[{"description": title, "quantity": 1, "unit": "stage", "rate": amount}])
        if issue:
            do("invoices", i["id"], "issue")
            if paid:
                new("payments", invoice_id=i["id"], amount=round(i["total"] * paid), paid_on=D(min(0, when + 22)), reference=f"NEFT{rnd.randint(10**6, 10**7)}")
    invoice(a, customers[0], "Mobilisation advance", 6500000, -225, 1); invoice(a, customers[0], "Foundation complete", 11500000, -148, 1); invoice(a, customers[0], "Podium slab complete", 9800000, -52, .6)  # noqa: E702
    invoice(a, customers[0], "Tower A, floors 1 to 4", 8400000, -10, 0); invoice(a, customers[0], "Tower A, floor 5 to 7", 7900000, 0, 0, issue=False)  # noqa: E702
    invoice(b, customers[1], "Advance", 5200000, -112, 1); invoice(b, customers[1], "Steel frame erected", 8700000, -37, .4)  # noqa: E702

    # --- contracts, sales
    new("contracts", contractor_id=contractors[0], project_id=a, title="Formwork, towers A and B", scope="Supply, erect and strike formwork for 14 floors", value=14500000, start_on=D(-70), end_on=D(200), payment_terms="Monthly, 30 days")
    new("contracts", contractor_id=contractors[1], project_id=a, title="Electrical installation", scope="First and second fix, panels, lighting", value=8200000, start_on=D(10), end_on=D(260), payment_terms="By milestone")
    new("contracts", contractor_id=contractors[2], project_id=b, title="Drainage and water supply", scope="Complete installation", value=2600000, start_on=D(-30), end_on=D(60))
    for title, name, stage, value, follow, src in [("Villa in Koregaon Park", "Dr Irani", "qualified", 18500000, 3, "Referral"), ("School extension", "Vidya Trust", "proposal", 32000000, -2, "Tender portal"), ("Warehouse in Ranjangaon", "Omkar Foods", "negotiation", 41000000, 1, "Referral"),
                                                   ("Clinic fit-out", "Dr Bhide", "new", 4200000, 5, "Website"), ("Bungalow renovation", "R. Phadke", "contacted", 2900000, 0, "Website"), ("Row houses, Wakad", "Amey Realty", "new", 56000000, 8, "Trade fair"), ("Hotel block", "Pereira Hospitality", "qualified", 64000000, 11, "Existing customer")]:
        x = new("leads", title=title, contact_name=name, contact_phone="+91 98111 55" + str(rnd.randint(100, 999)), stage=stage, value=value, follow_up_on=D(follow), source=src, assigned_to=uid["sales_manager"])["id"]
        if stage in ("proposal", "negotiation"):
            q = new("quotes", title=title, lead_id=x, tax_rate=18, valid_until=D(20), lines=[{"description": "Civil works", "quantity": 1, "unit": "lot", "rate": value * .7}, {"description": "Services", "quantity": 1, "unit": "lot", "rate": value * .3}])["id"]
            do("quotes", q, "send")
    w = new("leads", title="Cold store, Chakan", contact_name="Farhan Qureshi", customer_id=customers[1], value=29000000, source="Referral", stage="negotiation")["id"]
    o.patch(f"{at}/records/leads/{w}", {"stage": "won"})
    x = new("leads", title="Office tower, Hinjawadi", contact_name="TechPark LLP", value=120000000, source="Tender portal", stage="proposal")["id"]
    o.patch(f"{at}/records/leads/{x}", {"stage": "lost", "lost_reason": "Price"})
    for tower in ("Tower A", "Tower B"):
        o.post(f"{at}/units/generate", {"project_id": a, "building": tower, "first_floor": 1, "last_floor": 7, "per_floor": 4, "unit_type": "2 BHK", "area": 890, "price": 7600000})
    units = o.get(f"{at}/records/units?project_id={a}&size=200")["items"]
    for i, u in enumerate(rnd.sample(units, 24)):
        st = ["sold", "booked", "sold", "held"][i % 4]
        o.patch(f"{at}/records/units/{u['id']}", {"status": st, **({"customer_id": customers[i % 4], "agreed_price": 7450000, "booked_on": D(-rnd.randint(5, 120))} if st != "held" else {})})

    # --- materials
    mats = [new("materials", name=n, code=k, unit=un, unit_cost=c_, reorder_level=lv, category=cat)["id"] for n, k, un, c_, lv, cat in [
        ("Cement OPC 53", "CEM-53", "bag", 410, 300, "Cement"), ("TMT bar 16 mm", "TMT-16", "tonne", 61500, 8, "Steel"), ("TMT bar 10 mm", "TMT-10", "tonne", 62800, 6, "Steel"), ("River sand", "SND-R", "m³", 2100, 40, "Aggregate"), ("Binding wire", "BW-18", "kg", 88, 120, "Steel"), ("Safety helmet", "PPE-H", "piece", 240, 25, "Safety")]]
    def order(vendor, pid, lines, state, when):
        x = new("orders", vendor_id=vendor, project_id=pid, tax_rate=18, expected_on=D(when), lines=[{"material_id": mats[i], "quantity": q, "rate": r_} for i, q, r_ in lines])["id"]
        for s in ("approve", "order", "receive")[:state]:
            do("orders", x, s, **({"lines": [{"material_id": mats[i], "quantity": q} for i, q, _ in lines]} if s == "receive" else {}))
    order(vendors[0], a, [(0, 900, 405)], 3, -25); order(vendors[1], a, [(1, 22, 61000), (2, 12, 62500), (4, 260, 86)], 3, -18); order(vendors[2], b, [(3, 70, 2050)], 3, -12)  # noqa: E702
    order(vendors[0], a, [(0, 600, 408)], 2, -1); order(vendors[1], b, [(1, 6, 61200)], 0, 10); order(vendors[0], None, [(5, 60, 235)], 3, -30)  # noqa: E702
    for i, q in ((0, 640), (1, 15), (2, 5.5), (4, 190)):
        o.post(f"{at}/stock", {"kind": "consumption", "material_id": mats[i], "from_project": a, "quantity": q, "note": "Tower A, floors 4 and 5"})
    o.post(f"{at}/stock", {"kind": "transfer", "material_id": mats[5], "to_project": a, "quantity": 40})
    eng, sup = team["site_engineer"], team["site_supervisor"]
    eng.post(f"{at}/records/material-requests", {"project_id": a, "material_id": mats[2], "quantity": 4, "needed_on": D(3), "reason": "Floor 6 slab"})
    sup.post(f"{at}/records/material-requests", {"project_id": a, "material_id": mats[0], "quantity": 350, "needed_on": D(5), "reason": "Floor 5 slab and columns"})

    # --- site, workforce
    for i, e in enumerate(workers):
        new("assignments", employee_id=e, project_id=b if i in (4, 6, 9) else a, duty=["Reinforcement", "Masonry", "Formwork", "Crane", "Electrical", "Masonry", "General", "Surveying", "Scaffold", "Painting"][i], start_on=D(-60), end_on=D(60))
    for n in range(-12, 1):
        if (T + timedelta(days=n)).weekday() == 6:
            continue
        for pid in (a, b):
            rows = o.get(f"{at}/crew?project_id={pid}&day={D(n)}")["rows"]
            o.put(f"{at}/crew", {"project_id": pid, "day": D(n), "rows": [{"employee_id": x["employee_id"], "status": (s := rnd.choices(["present", "half_day", "absent", "leave"], [86, 5, 6, 3])[0]), "hours": {"present": 8, "half_day": 4}.get(s)} for x in rows]})
    for n, w, done, issue in [(-3, "Clear", "Fixed 70% of the floor 5 reinforcement in Tower A. Formwork on the east bay closed.", ""), (-2, "Light rain", "Formwork on the west bay. Curing of floor 4 columns.", "Rain stopped lifting for two hours."), (-1, "Clear", "Reinforcement inspection on floor 5. Edge protection installed on three sides.", "Crane booked by Tower B until noon.")]:
        sup.post(f"{at}/records/site-reports", {"project_id": a, "day": D(n), "weather": w, "workers": 60 + n, "work_done": done, "issues": issue, "equipment": "Tower crane, 2 hoists, bar bender", "plan": "Finish floor 5 reinforcement."})
    eng.post(f"{at}/records/site-notes", {"project_id": a, "kind": "issue", "title": "Column C4 rebar cover too small", "detail": "Measured 18 mm, drawing asks for 40 mm.", "severity": "high", "work_zone": "Tower A", "assigned_to": uid["site_supervisor"], "due_on": D(1)})
    team["project_manager"].post(f"{at}/records/site-notes", {"project_id": a, "kind": "instruction", "title": "Keep the fire lane on the north side clear", "severity": "medium", "assigned_to": uid["site_supervisor"]})
    team["customer"].post(f"{at}/records/site-notes", {"project_id": a, "kind": "request", "title": "When can the committee visit the show flat?", "detail": "We are eight people and prefer a Saturday.", "severity": "low"})

    # --- audits and safety
    saf = team["safety_officer"]
    q = new("audits", project_id=a, kind="quality", title="Concrete quality, floors 1 to 4", scope="Cube results, cover, finish", scheduled_on=D(-9), auditor_id=uid["safety_officer"])["id"]
    do("audits", q, "start")
    f1 = saf.post(f"{at}/records/findings", {"audit_id": q, "title": "Honeycombing at beam B12", "severity": "high", "corrective_action": "Chip, clean and repair with polymer mortar.", "assigned_to": uid["site_engineer"], "due_on": D(-1)})["id"]
    saf.post(f"{at}/records/findings", {"audit_id": q, "title": "Cube register not signed for floor 3", "severity": "low", "corrective_action": "Complete the register.", "assigned_to": uid["site_supervisor"], "due_on": D(4)})
    eng.post(f"{at}/records/findings/{f1}/fix", {"note": "Repaired on site, photos filed."})
    new("audits", project_id=a, kind="safety", title="Work at height", scope="Scaffolds, edges, harnesses", scheduled_on=D(4), auditor_id=uid["safety_officer"])
    new("audits", project_id=b, kind="contractor", title="BlueLine Plumbing performance", contractor_id=contractors[2], scheduled_on=D(12))
    for pid, n, title in ((a, 2, "Weekly safety walk"), (b, 5, "Dock and hall walk-round")):
        saf.post("/inspections", {"project_id": pid, "title": title, "scheduled_for": f"{D(n)}T09:00:00Z", "assigned_to": uid["site_supervisor"], "checklist": ["Protective equipment worn", "Edges and openings protected", "Scaffolds tagged", "Access routes clear"]})
    for pid, cat, sev, zone, text in [(a, "fall_hazard", "critical", "Tower A", "Two metres of floor 5 have no guard rail on the south side."), (a, "housekeeping", "medium", "Podium", "Formwork panels stored on the escape route."), (b, "electrical", "high", "Loading dock", "Extension lead lies in a puddle next to the dock.")]:
        sup.call("post", "/violations", None, data={"project_id": pid, "category": cat, "severity": sev, "work_zone": zone, "description": text})
    for pid, name, loc in ((a, "Gate 1", "North entrance"), (a, "Tower A hoist", "Level 5 landing"), (b, "Loading dock", "Dock 2")):
        o.post("/cameras", {"project_id": pid, "name": name, "source_type": "webcam", "location": loc})
    print("Done. Sign in at http://localhost:3000 with owner.sample@example.com or:", ", ".join(sorted({"client.sample@example.com" if k == "customer" else f"{k.replace('_', '-')}.sample@example.com" for k in PEOPLE})))


if __name__ == "__main__":
    with TestClient(app, headers={"X-Time-Zone": ZONE}) as client:
        run(client)
