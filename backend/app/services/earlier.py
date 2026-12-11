"""
Brings in the records people kept in earlier versions, where each owner had one private document.

The document is only read, never changed or deleted. Everything is added in one transaction and the
organisation remembers it, so it cannot happen twice. Nothing is invented: a detail that has no place in
the new records goes into the notes.
"""
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from backend.app.core.clock import today
from backend.app.models import business as b
from backend.app.models.models import User
from backend.app.models.org import Organisation
from backend.app.models.safety import ProjectProfile
from backend.app.models.workspace import UserWorkspace
from backend.app.services.otp_service import utcnow
from backend.app.services.records import ZERO, update_progress

KINDS = {"projects": "projects", "customers": "customers and leads", "units": "units", "payments": "payments", "tasks": "tasks", "milestones": "milestones", "materials": "materials",
         "workers": "workers", "contractors": "contractors", "vendors": "vendors", "expenses": "expenses", "dailyReports": "daily reports"}


def read(db: Session, user: User) -> dict:
    row = db.query(UserWorkspace).filter(UserWorkspace.user_id == user.id).first()
    try:
        data = json.loads(row.data or "{}") if row else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _rows(data: dict, key: str) -> list[dict]:
    return [x for x in data.get(key) or [] if isinstance(x, dict)]


def waiting(db: Session, user: User, org: Organisation) -> list[dict]:
    """What could be brought in, or nothing when it was already done."""
    if org.created_by != user.id or (org.onboarding or {}).get("imported_at"):
        return []
    data = read(db, user)
    return [{"label": label, "count": n} for key, label in KINDS.items() if (n := len(_rows(data, key)))]


def _text(v, n: int = 8000) -> str:
    return str(v or "").strip()[:n]


def _num(v) -> Decimal:
    try:
        d = Decimal(str(v or 0))
        return d if d.is_finite() else ZERO
    except InvalidOperation:
        return ZERO


def _amount(v) -> Decimal:
    return max(ZERO, _num(v)).quantize(Decimal("0.01"))


def _day(v) -> date | None:
    try:
        return date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


def _join(*parts) -> str:
    return "\n".join(p for p in parts if p)


def _note(label: str, value) -> str:
    return f"{label}: {value}" if value not in (None, "", 0, [], {}) else ""


def bring_in(db: Session, user: User, org: Organisation) -> dict:
    from backend.app.api.projects import WorkspaceProject, import_workspace_projects
    data, made, oid = read(db, user), Counter(), org.id
    company = data.get("company") or {}
    for field_, key, n in (("kind", "company_type", 60), ("website", "website", 300), ("contact_email", "email", 255), ("contact_phone", "phone", 40), ("tax_id", "gstin", 60)):
        if not getattr(org, field_):
            setattr(org, field_, _text(company.get(key), n))

    projects = _rows(data, "projects")
    import_workspace_projects([WorkspaceProject(
        client_ref=str(p["id"])[:100], name=_text(p.get("name"), 200) or "Unnamed project", code=_text(p.get("project_code"), 50), location=_text(p.get("location"), 255),
        project_type=_text(p.get("project_type"), 100) or "Residential", start_date=_text(p.get("start_date"), 50), expected_end_date=_text(p.get("expected_end_date"), 50),
        budget=float(_amount(p.get("budget"))), description=_text(p.get("description"), 4000)) for p in projects if p.get("id")], db, user, oid)
    profiles = {p.client_ref: p for p in db.query(ProjectProfile).filter(ProjectProfile.org_id == oid, ProjectProfile.owner_id == user.id)}
    refs = {k: p.project_id for k, p in profiles.items()}
    refs |= {str(p["id"]): p["backend_project_id"] for p in projects if p.get("backend_project_id") in refs.values()}
    ends = {refs[str(p["id"])]: _day(p.get("expected_end_date")) for p in projects if str(p.get("id")) in refs}
    place = lambda x: refs.get(str(x.get("project_id")))  # noqa: E731

    def add(row, kind):
        row.org_id = oid
        db.add(row)
        made[kind] += 1
        return row

    for p in projects:
        for category, value in (p.get("category_budgets") or {}).items():
            if refs.get(str(p["id"])) and _amount(value):
                add(b.Budget(project_id=refs[str(p["id"])], category=_text(category, 60) or "Other", amount=_amount(value)), "budgets")
    towers = {str(t.get("id")): _text(t.get("name"), 80) for t in _rows(data, "towers")}
    for t in _rows(data, "towers"):
        profile = profiles.get(str(t.get("project_id")))
        if profile and _text(t.get("name"), 80) not in (profile.work_zones or []):
            profile.work_zones = [*(profile.work_zones or []), _text(t.get("name"), 80)]

    contractors = {}
    for c in _rows(data, "contractors"):
        paid = _amount(c.get("amount_paid"))
        row = add(b.Contractor(name=_text(c.get("company") or c.get("name"), 200) or "Unnamed contractor", contact_name=_text(c.get("contact_person") or c.get("name"), 200), email=_text(c.get("email"), 255),
                               phone=_text(c.get("phone"), 40), service=_text(c.get("category"), 100), tax_id=_text(c.get("gstin"), 60), rating=c.get("performance_rating") if c.get("performance_rating") in range(1, 6) else None,
                               status="inactive" if c.get("status") == "terminated" else "active", notes=_join(_text(c.get("notes")), _note("Paid, as noted in the earlier version", paid))), "contractors")
        db.flush()
        contractors[str(c.get("id"))] = row.id
        project = refs.get(str(c.get("assigned_project_id")))
        if project and _amount(c.get("contract_value")):
            add(b.Contract(contractor_id=row.id, project_id=project, title=f"{_text(c.get('category'), 80) or 'Works'} contract", value=_amount(c["contract_value"]), start_on=_day(c.get("start_date")),
                           end_on=_day(c.get("end_date")), status={"completed": "completed", "terminated": "terminated"}.get(c.get("status"), "active")), "contracts")
    vendors = {}
    for v in _rows(data, "vendors"):
        row = add(b.Vendor(name=_text(v.get("company") or v.get("name"), 200) or "Unnamed vendor", contact_name=_text(v.get("contact_person") or v.get("name"), 200), email=_text(v.get("email"), 255),
                           phone=_text(v.get("phone"), 40), category=_text(v.get("category"), 100), tax_id=_text(v.get("gstin"), 60), address=_text(v.get("address"), 400),
                           status="inactive" if v.get("status") == "inactive" else "active",
                           notes=_join(_text(v.get("notes")), _note("Supplies", _text(v.get("materials_supplied"))), _note("Purchases noted in the earlier version", _amount(v.get("purchase_value"))),
                                       _note("Paid, as noted in the earlier version", _amount(v.get("amount_paid"))))), "vendors")
        db.flush()
        vendors[str(v.get("id"))] = row.id

    customers, unit_rows = {}, {str(u.get("id")): u for u in _rows(data, "units")}
    for c in _rows(data, "customers"):
        unit = unit_rows.get(str(c.get("unit_id")))
        bought = bool(unit) or c.get("stage") in ("booked", "sold") or _amount(c.get("booking_amount")) > 0
        visits = "\n".join(f"Visit {_text(v.get('date'), 10)}: {_text(v.get('notes'), 500)}" for v in c.get("site_visits") or [] if isinstance(v, dict))
        notes = _join(_text(c.get("notes")), _note("Payment plan", c.get("payment_plan")), _note("Looking for", c.get("bhk_preference")), _note("Budget", c.get("budget_range")),
                      _note("Salesperson", c.get("assigned_salesperson")), visits)
        who = dict(email=_text(c.get("email"), 255), phone=_text(c.get("phone"), 40))
        if bought:
            row = add(b.Customer(name=_text(c.get("name"), 200) or "Unnamed customer", address=_text(c.get("address"), 400), tax_id=_text(c.get("pan"), 60), notes=notes, **who), "customers")
            db.flush()
            customers[str(c.get("id"))] = row.id
        else:
            stage = {"contacted": "contacted", "site_visit": "qualified", "negotiation": "negotiation", "lost": "lost"}.get(c.get("stage"), "new")
            add(b.Lead(title=_text(c.get("name"), 200) or "Unnamed enquiry", contact_name=_text(c.get("name"), 200), contact_email=who["email"], contact_phone=who["phone"], source=_text(c.get("lead_source"), 60),
                       stage=stage, value=_amount(c.get("agreement_value")), lost_reason="Not recorded in the earlier version" if stage == "lost" else "", notes=notes, created_by=user.id), "leads")
    buyer = {str(c.get("unit_id")): c for c in _rows(data, "customers") if c.get("unit_id")}
    seen = set()
    for key, u in unit_rows.items():
        building, number, project = towers.get(str(u.get("tower_id")), ""), _text(u.get("flat_no"), 40), place(u)
        if not project or not number or (project, building, number) in seen:
            continue
        seen.add((project, building, number))
        c = buyer.get(key) or {}
        customer = customers.get(str(u.get("customer_id"))) or customers.get(str(c.get("id")))
        status = {"hold": "held", "booked": "booked", "sold": "sold"}.get(u.get("status"), "available")
        if status in ("booked", "sold") and not customer:
            status = "held"
        add(b.Unit(project_id=project, building=building, floor=int(_num(u.get("floor_number"))), number=number, unit_type=_text(u.get("bhk") or u.get("unit_type"), 60), area=_amount(u.get("carpet_area")),
                   facing=_text(u.get("facing"), 40), parking=_text(u.get("parking"), 80), price=_amount(u.get("total_price")), status=status, customer_id=customer if status != "available" else None,
                   agreed_price=_amount(c.get("agreement_value")) or None if status in ("booked", "sold") else None, booked_on=_day(c.get("booking_date")) if status in ("booked", "sold") else None,
                   notes=_text(u.get("custom_notes"))), "units")

    counters = dict(org.counters or {})

    def number(prefix):
        counters[prefix] = counters.get(prefix, 0) + 1
        return f"{prefix}-{counters[prefix]:04d}"

    received = defaultdict(list)
    for p in _rows(data, "payments"):
        if str(p.get("customer_id")) in customers and _amount(p.get("amount")):
            received[str(p["customer_id"])].append(p)
    for c in _rows(data, "customers"):
        key = str(c.get("id"))
        got, value, project = received.get(key, []), _amount(c.get("agreement_value")), place(c)
        if key not in customers or not project or not (got or value):
            continue
        total = max(value, sum((_amount(p["amount"]) for p in got), ZERO))
        start = _day(c.get("booking_date")) or _day(c.get("created_at")) or today()
        due = max(start, ends.get(project) or today() + timedelta(days=30))
        unit = unit_rows.get(str(c.get("unit_id"))) or {}
        line = f"Sale of unit {unit.get('flat_no')}" if unit.get("flat_no") else "Sale agreement"
        inv = add(b.Invoice(number=number("INV"), project_id=project, customer_id=customers[key], issued_on=start, due_on=due, status="issued", subtotal=total, tax=ZERO, total=total, created_by=user.id,
                            lines=[{"description": line, "quantity": 1, "unit": "", "rate": float(total), "amount": float(total)}], notes="Brought in from the earlier version. Due date: the project's finish date."), "invoices")
        db.flush()
        for p in got:
            add(b.Payment(direction="in", invoice_id=inv.id, project_id=project, amount=_amount(p["amount"]), paid_on=_day(p.get("date")) or start, method=_text(p.get("payment_method"), 40).replace("Transfer", "transfer") or "Other",
                          reference=_text(p.get("transaction_ref"), 120), notes=_text(p.get("notes"), 400), receipt_number=_text(p.get("receipt_no"), 40) or number("RCT"), created_by=user.id), "payments")

    for x in _rows(data, "expenses"):
        amount = _amount(x.get("amount"))
        if not amount:
            continue
        spent = _day(x.get("date")) or _day(x.get("created_at")) or today()
        tax = _amount(x.get("gst_amount"))
        row = add(b.Expense(project_id=place(x), category=_text(x.get("category"), 60) or "Other", description=_text(x.get("description"), 400) or "Expense", amount=amount, tax=tax if tax < amount else ZERO, spent_on=spent,
                            due_on=spent if x.get("payment_status") == "overdue" else None, bill_number=_text(x.get("invoice_ref"), 60), vendor_id=vendors.get(str(x.get("vendor_id"))),
                            contractor_id=contractors.get(str(x.get("contractor_id"))), status="approved", decided_by=user.id, decided_at=utcnow(), decision_note="Brought in from the earlier version", created_by=user.id), "expenses")
        if x.get("payment_status") == "paid":
            db.flush()
            add(b.Payment(direction="out", expense_id=row.id, project_id=row.project_id, amount=amount, paid_on=spent, method="Other", notes="Marked as paid in the earlier version", receipt_number=number("PAY"), created_by=user.id), "payments")

    materials = {}
    for m in _rows(data, "materials"):
        name, unit = _text(m.get("name"), 200), _text(m.get("unit"), 20) or "unit"
        if not name:
            continue
        key = (name.lower(), unit.lower())
        if key not in materials:
            materials[key] = add(b.Material(name=name, category=_text(m.get("category"), 80), unit=unit, reorder_level=max(ZERO, _num(m.get("min_stock_level"))), unit_cost=_amount(m.get("purchase_rate"))), "materials")
            db.flush()
        if _num(m.get("current_stock")) > 0:
            add(b.StockMove(material_id=materials[key].id, project_id=place(m), kind="opening", quantity=_num(m["current_stock"]), unit_cost=_amount(m.get("purchase_rate")), note="Stock in the earlier version", created_by=user.id), "stock")

    for w in _rows(data, "workers"):
        start = _day(w.get("joining_date")) or today()
        row = add(b.Employee(name=_text(w.get("name"), 200) or "Unnamed worker", code=_text(w.get("worker_code"), 40), phone=_text(w.get("phone"), 40), designation=_text(w.get("role"), 120),
                             contractor_id=contractors.get(str(w.get("contractor_id"))), joined_on=start, status=w.get("status") if w.get("status") in ("active", "on_leave", "inactive") else "active"), "workers")
        if place(w) and row.status != "inactive":
            db.flush()
            add(b.Assignment(employee_id=row.id, project_id=place(w), duty=row.designation, start_on=start), "assignments")

    touched = set()
    for m in _rows(data, "milestones"):
        due = _day(m.get("target_date"))
        if place(m) and due and _text(m.get("name"), 200):
            add(b.Milestone(project_id=place(m), name=_text(m["name"], 200), due_on=due, done_on=due if m.get("status") == "completed" else None), "milestones")
    for t in _rows(data, "tasks"):
        project = place(t)
        if not project or not _text(t.get("name"), 200):
            continue
        done = t.get("status") == "completed"
        add(b.Task(project_id=project, title=_text(t["name"], 200), description=_join(_text(t.get("description")), _note("Assigned to", t.get("assigned_person"))), contractor_id=contractors.get(str(t.get("contractor_id"))),
                   work_zone=towers.get(str(t.get("tower_id")), ""), priority={"urgent": "critical"}.get(t.get("priority"), t.get("priority") if t.get("priority") in ("low", "medium", "high") else "medium"),
                   status="done" if done else "in_progress" if t.get("status") in ("in_progress", "delayed") else "todo", progress=100 if done else min(95, max(0, int(_num(t.get("progress_pct"))))),
                   start_on=_day(t.get("start_date")), due_on=_day(t.get("deadline")), done_at=utcnow() if done else None, created_by=user.id), "tasks")
        touched.add(project)
    days = {}
    for r in _rows(data, "dailyReports"):
        project, day = place(r), _day(r.get("date"))
        if not project or not day:
            continue
        work, issues = _text(r.get("work_completed")), _join(_text(r.get("problems")), _note("Safety", r.get("safety_incidents")))
        if (project, day) in days:
            row = days[project, day]
            row.work_done, row.issues, row.workers = _join(row.work_done, work), _join(row.issues, issues), row.workers + int(_num(r.get("workers_count")))
            continue
        days[project, day] = add(b.SiteReport(project_id=project, day=day, weather=_text(r.get("weather"), 80), workers=max(0, int(_num(r.get("workers_count")))), work_done=work or "Not recorded", issues=issues,
                                              equipment=_text(r.get("equipment_used")), plan="", created_by=user.id), "reports")
    for project in touched:
        update_progress(db, project)
    org.counters = counters
    org.onboarding = {**(org.onboarding or {}), "imported_at": utcnow().isoformat()}
    return dict(made)
