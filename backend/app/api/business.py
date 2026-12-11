"""
Business records: lists, changes, exports and the steps that move them along.

Everything goes through `services/records.py`, which decides what a person may see and which records
belong together. Steps with consequences (approving, paying, receiving goods) are actions of their own,
run in one transaction, and never happen by editing a status field.
"""
import csv
import io
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import String, cast, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.clock import today
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.permissions import OrgAccess, org_access, project_user_ids
from backend.app.core.security import get_current_user
from backend.app.models import business as b
from backend.app.models.models import Project, User
from backend.app.models.org import OrgMember
from backend.app.models.safety import ProjectMember, ProjectProfile
from backend.app.services import records as rec
from backend.app.services import storage
from backend.app.services.audit import audit
from backend.app.services.otp_service import utcnow
from backend.app.services.records import RESOURCES, ZERO, Resource, fetch, may, money, next_number, scope, serialize
from backend.app.services.safety import notify

router = APIRouter(prefix="/orgs/{org_id}", tags=["Business records"])
EVIDENCE = {"pdf", "png", "jpg", "jpeg", "webp", "doc", "docx", "xls", "xlsx", "csv", "txt"}
FORBIDDEN = "Your role does not allow this."
DONE = {"send": "sent", "pay": "paid", "start": "started", "complete": "completed", "cancel": "cancelled", "fix": "fixed", "verify": "verified", "reopen": "reopened", "approve": "approved",
        "reject": "rejected", "issue": "issued", "void": "voided", "order": "sent to the vendor", "receive": "received", "fulfil": "handed out", "accept": "accepted", "return": "returned",
        "progress": "progress updated", "close": "closed", "convert": "won"}


def resource(kind: str) -> Resource:
    if kind not in RESOURCES:
        raise HTTPException(404, "Not found.")
    return RESOURCES[kind]


def log(db: Session, a: OrgAccess, r: Resource, action: str, row, detail: str = "", old: str | None = None, new: str | None = None) -> None:
    name = getattr(row, r.title) or f"#{row.id}"
    name = f"{name:%d %b %Y}" if isinstance(name, date) else str(name)
    audit(db, a.user, action, r.module, getattr(row, "project_id", None), f"{name}{': ' + detail if detail else ''}", r.one.capitalize(), row.id, org_id=a.org.id, old=old, new=new)


def validated(r: Resource, data: dict) -> BaseModel:
    try:
        return r.schema.model_validate(data)
    except ValidationError as e:
        raise RequestValidationError([x | {"loc": ("body", *x["loc"])} for x in e.errors(include_url=False, include_context=False)])


def allow(a: OrgAccess, r: Resource, perm: str, project_id: int | None = None) -> None:
    if not may(a, r, perm, project_id=project_id):
        raise HTTPException(403, FORBIDDEN)


def values(r: Resource, body: BaseModel) -> dict:
    """Plain values for the table; lists go in as JSON."""
    out = body.model_dump()
    for k, v in out.items():
        if isinstance(v, list):
            out[k] = body.model_dump(mode="json", include={k})[k]
    return out


# ------------------------------------------------------------------ reading
def select_rows(a: OrgAccess, db: Session, r: Resource, params: dict, q: str | None, date_from: date | None, date_to: date | None):
    where = scope(a, r)
    if where is None:
        raise HTTPException(403, FORBIDDEN)
    rows = db.query(r.model).filter(where)
    columns = r.model.__table__.columns
    for name, value in params.items():
        if value in (None, ""):
            continue
        if name in r.filters:
            rows = rows.filter(r.filters[name](db, a, value))
        elif name in columns and name != "org_id":
            column = getattr(r.model, name)
            if value == "none":
                rows = rows.filter(column.is_(None))
            elif isinstance(columns[name].type.python_type, type) and columns[name].type.python_type is int:
                try:
                    rows = rows.filter(column.in_([int(v) for v in value.split(",")]))
                except ValueError:
                    raise HTTPException(422, f"Unknown value for {name}.")
            elif columns[name].type.python_type is bool:
                rows = rows.filter(column.is_(value in ("1", "true")))
            elif columns[name].type.python_type is str:
                rows = rows.filter(column.in_(value.split(",")))
    if "archived" in r.filters and "archived" not in params:
        rows = rows.filter(r.model.archived_at.is_(None))
    if q and r.search:
        like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        rows = rows.filter(or_(*(cast(getattr(r.model, c), String).ilike(like, escape="\\") for c in r.search)))
    day = r.sort.split(",")[0].lstrip("-") if r.sort.lstrip("-") != "name" else "created_at"
    if date_from or date_to:
        column = getattr(r.model, day) if day not in ("id", "category", "building") else r.model.created_at
        if date_from:
            rows = rows.filter(column >= date_from)
        if date_to:
            rows = rows.filter(column < date_to + timedelta(days=1))
    return rows


def ordered(r: Resource, rows, sort: str | None):
    by = []
    for key in (sort or r.sort).split(",")[:3]:
        name = key.lstrip("-")
        if name not in r.model.__table__.columns or name == "org_id":
            raise HTTPException(422, "Unknown sort order.")
        column = getattr(r.model, name)
        by.append((column.desc() if key.startswith("-") else column.asc()).nullslast())
    return rows.order_by(*by, r.model.id.desc())


@router.get("/records/{kind}")
def list_records(org_id: int, kind: str, request: Request, q: str | None = Query(None, max_length=100), sort: str | None = Query(None, max_length=40), page: int = Query(1, ge=1, le=10000),
                 size: int = Query(25, ge=1, le=200), date_from: date | None = None, date_to: date | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    known = {"q", "sort", "page", "size", "date_from", "date_to"}
    rows = select_rows(a, db, r, {k: v for k, v in request.query_params.items() if k not in known}, q, date_from, date_to)
    total = rows.order_by(None).with_entities(func.count(r.model.id)).scalar()
    items = serialize(db, a, r, ordered(r, rows, sort).offset((page - 1) * size).limit(size).all()) if total else []
    ids = a.project_ids(r.create)
    return {"items": items, "total": total, "page": page, "size": size, "can_create": may_create(a, r), "create_in": ids}


def may_create(a: OrgAccess, r: Resource) -> bool:
    if r.key == "site-notes" and "site.own" in a.everything():
        return True
    return a.can_somewhere(r.create)


CSV_SKIP = {"user_id", "file_key", "can_edit", "can_delete", "mine", "places", "waiting_for", "depends_on", "projects"}


def safe_cell(v) -> str:
    """Spreadsheets run cells that start with these characters as formulas."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") and not isinstance(v, (int, float)) else s


@router.get("/export/{kind}.csv")
def export(org_id: int, kind: str, request: Request, q: str | None = Query(None, max_length=100), sort: str | None = None, date_from: date | None = None, date_to: date | None = None,
           db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    allow(a, r, r.export or r.view) if r.directory or not r.has_project else a.require_somewhere(r.export or r.view)
    rows = select_rows(a, db, r, {k: v for k, v in request.query_params.items() if k not in {"q", "sort", "date_from", "date_to"}}, q, date_from, date_to)
    if r.has_project and not r.directory and r.export:
        rows = rows.filter(or_(r.model.project_id.in_(a.project_ids(r.export)), r.model.project_id.is_(None)))
    items = serialize(db, a, r, ordered(r, rows, sort).limit(10000).all())
    out = io.StringIO()
    writer = csv.writer(out)
    pointers = {*r.refs, *r.users}
    columns = [k for k in (items[0] if items else {}) if k not in CSV_SKIP and k not in pointers]
    writer.writerow([c.replace("_", " ").capitalize() for c in columns])
    for d in items:
        writer.writerow(["; ".join(", ".join(f"{k} {v}" for k, v in x.items() if v not in ("", None)) for x in d[c]) if isinstance(d[c], list) else safe_cell(d[c]) for c in columns])
    audit(db, user, "Data exported", r.module, None, f"{len(items)} {r.key.replace('-', ' ')}", org_id=org_id)
    db.commit()
    return Response("﻿" + out.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{kind}-{today()}.csv"'})


@router.get("/records/{kind}/{row_id}")
def read_record(org_id: int, kind: str, row_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    row = fetch(db, a, r, row_id)
    out = serialize(db, a, r, [row])[0]
    out["actions"] = actions_for(a, r, row, out)
    if kind == "contractors":
        out["performance"] = performance(db, a, row)
    return out


def performance(db: Session, a: OrgAccess, c: b.Contractor) -> dict:
    """Counted from tasks and findings, only in projects the viewer can see."""
    ids = a.project_ids("tasks.view", "tasks.own")
    tasks = db.query(b.Task.status, b.Task.due_on, b.Task.done_at).filter(b.Task.contractor_id == c.id, b.Task.project_id.in_(ids)).all()
    done = [t for t in tasks if t.status == "done"]
    dated = [t for t in done if t.due_on and t.done_at]
    return {"tasks": len(tasks), "done": len(done), "late": sum(t.status != "done" and bool(t.due_on) and t.due_on < today() for t in tasks),
            "on_time_rate": round(100 * sum(t.done_at.date() <= t.due_on for t in dated) / len(dated)) if dated else None}


# ------------------------------------------------------------------ writing
@router.post("/records/{kind}", status_code=201)
def create_record(org_id: int, kind: str, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    if not r.schema:
        raise HTTPException(405, "These records are made by an action.")
    body = validated(r, payload)
    data = values(r, body)
    project_id = data.get("project_id")
    if kind == "findings":
        project_id = data["project_id"] = fetch(db, a, RESOURCES["audits"], data["audit_id"]).project_id
    requesting = kind == "site-notes" and data["kind"] == "request" and "site.own" in (a.projects[project_id].perms if project_id in a.projects else ())
    if kind == "payments":
        pass  # checked against the invoice or expense it pays, see _pay
    elif not requesting:
        allow(a, r, r.create, project_id)
    rec.check_refs(db, a, r, data)
    row = CREATE.get(kind, _plain_create)(db, a, r, body, data)
    for column in ("created_by", "recorded_by"):
        if hasattr(row, column):
            setattr(row, column, user.id)
    row.org_id = org_id
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, {"budgets": "This project already has a budget for that category.", "site-reports": "You already wrote a report for that day. Edit it instead.",
                                  "attendance": "Attendance for that day is already recorded.", "units": "This project already has a unit with that number."}.get(kind, "This record already exists."))
    if kind != "attendance":
        log(db, a, r, f"{r.one.capitalize()} created", row, f"{a.org.preferences.get('currency', '')} {row.amount:,.2f}" if kind in ("payments", "expenses", "budgets") else "")
    AFTER_CREATE.get(kind, lambda *_: None)(db, a, row)
    db.commit()
    return read_record(org_id, kind, row.id, db, user)


def _plain_create(db, a, r, body, data):
    return r.model(**data)


def _new_quote(db, a, r, body, data):
    if not data["customer_id"] and not data["lead_id"]:
        raise HTTPException(422, "Choose the lead or customer this is for.")
    return b.Quote(**data | rec.price(body.lines, body.tax_rate), number=next_number(db, a, {"estimate": "EST", "quotation": "QUO", "proposal": "PRO"}[body.kind]))


def _new_invoice(db, a, r, body, data):
    return b.Invoice(**data | rec.price(body.lines, body.tax_rate), number=next_number(db, a, "INV"))


def _order_lines(db, a, body):
    found = {i for i, in db.query(b.Material.id).filter(b.Material.org_id == a.org.id, b.Material.id.in_([x.material_id for x in body.lines]))}
    if any(x.material_id not in found for x in body.lines):
        raise HTTPException(422, "Choose materials from the list.")
    subtotal = sum((money(x.quantity * x.rate) for x in body.lines), ZERO)
    tax = money(subtotal * body.tax_rate / 100)
    return {"lines": [{"material_id": x.material_id, "quantity": float(x.quantity), "rate": float(x.rate), "received": 0} for x in body.lines],
            "subtotal": subtotal, "tax": tax, "total": subtotal + tax}


def _new_order(db, a, r, body, data):
    return b.Order(**data | _order_lines(db, a, body), number=next_number(db, a, "PO"))


def _new_task(db, a, r, body, data):
    data["depends_on"] = rec.check_dependencies(db, data["project_id"], None, data["depends_on"])
    if data["assignee_id"] or data["contractor_id"] or data["employee_id"]:
        _may_assign(a, data["project_id"], data["assignee_id"])
    t = b.Task(**data)
    _task_state(db, t)
    return t


def _may_assign(a: OrgAccess, project_id: int, assignee: int | None) -> None:
    if not a.can("tasks.assign", project_id) and assignee != a.user.id:
        raise HTTPException(403, "Your role does not allow assigning tasks to others.")


def _task_state(db, t: b.Task) -> None:
    """Keeps status, progress and the finish date consistent."""
    if t.status in ("in_progress", "submitted", "done"):
        waiting = unfinished_titles(db, t)
        if waiting:
            raise HTTPException(409, f"This task has to wait for: {', '.join(waiting[:3])}.")
    if t.status in ("done", "submitted"):
        t.progress = 100
    elif t.progress == 100:
        t.progress = 95
    t.done_at = (t.done_at or utcnow()) if t.status == "done" else None


unfinished_titles = rec.unfinished


def _new_note(db, a, r, body, data):
    if not a.can("site.create", data["project_id"]):
        data |= {"kind": "request", "status": "open", "assigned_to": None}
    return b.SiteNote(**data)


def _new_payment(db, a, r, body, data):
    """Records money that already moved. Locks what it pays, so two people cannot pay it twice."""
    if body.invoice_id:
        target = fetch(db, a, RESOURCES["invoices"], body.invoice_id, lock=True)
        if target.status != "issued":
            raise HTTPException(409, "Issue the invoice before recording a payment.")
        total, column, value, direction, prefix = target.total, b.Payment.invoice_id, target.id, "in", "RCT"
    else:
        target = fetch(db, a, RESOURCES["expenses"], body.expense_id, lock=True)
        if target.status != "approved":
            raise HTTPException(409, "Approve the expense before recording a payment.")
        total, column, value, direction, prefix = target.amount, b.Payment.expense_id, target.id, "out", "PAY"
    if not a.can("payments.manage", target.project_id):
        raise HTTPException(403, FORBIDDEN)
    paid = money(db.query(func.sum(b.Payment.amount)).filter(column == value, b.Payment.voided_at.is_(None)).scalar())
    if body.amount > total - paid:
        raise HTTPException(422, "Already paid in full." if paid >= total else f"Only {total - paid:,.2f} is still due.")
    return b.Payment(**data, project_id=target.project_id, direction=direction, receipt_number=next_number(db, a, prefix))


def _new_audit(db, a, r, body, data):
    if data["kind"] == "contractor" and not data["contractor_id"]:
        raise HTTPException(422, "Choose the contractor to audit.")
    return b.Audit(**data)


def _new_attendance(db, a, r, body, data):
    return b.Attendance(**data)


CREATE = {"quotes": _new_quote, "invoices": _new_invoice, "orders": _new_order, "tasks": _new_task, "site-notes": _new_note, "payments": _new_payment, "audits": _new_audit,
          "attendance": _new_attendance}


# ------------------------------------------------------------------ telling people
def _tell(db, a, users, title, body="", project_id=None, link=None, kind="work"):
    notify(db, users, kind=kind, title=title, body=body[:300], project_id=project_id, org_id=a.org.id, link=link, exclude=a.user.id)


def org_people(db: Session, a: OrgAccess, perm: str, project_id: int | None) -> list[int]:
    """Who holds a permission: in the project, or across the organisation for records without one."""
    if project_id:
        return project_user_ids(db, project_id, perm)
    from backend.app.core.permissions import custom_roles, role_permissions
    custom = custom_roles(db, [a.org.id])
    out = []
    for m in db.query(OrgMember).filter(OrgMember.org_id == a.org.id, OrgMember.status == "active"):
        perms, everywhere = role_permissions(m.role, custom)
        if everywhere and perm in (perms | set(m.grants or ())) - set(m.revokes or ()):
            out.append(m.user_id)
    return out


def _task_people(db, t: b.Task) -> set[int]:
    people = {t.assignee_id}
    if t.contractor_id:
        people.add(db.query(b.Contractor.user_id).filter(b.Contractor.id == t.contractor_id).scalar())
    if t.employee_id:
        people.add(db.query(b.Employee.user_id).filter(b.Employee.id == t.employee_id).scalar())
    return people - {None}


def _after_task(db, a, t):
    rec.update_progress(db, t.project_id)
    _tell(db, a, _task_people(db, t), f"New task: {t.title}", f"Due {t.due_on:%d %b %Y}" if t.due_on else "", t.project_id, f"tasks/{t.id}")


def _after_note(db, a, n):
    if n.kind == "request":
        people = org_people(db, a, "site.edit", n.project_id)
    elif n.kind == "instruction" and not n.assigned_to:
        people = org_people(db, a, "site.own", n.project_id)
    else:
        people = [n.assigned_to]
    _tell(db, a, people, f"{n.kind.capitalize()}: {n.title}", n.detail, n.project_id, "site")


def _after_expense(db, a, e):
    _tell(db, a, org_people(db, a, "finance.approve", e.project_id), f"Expense to approve: {e.description}", f"{e.amount:,.2f}", e.project_id, f"finance/expenses/{e.id}", "money")


def _after_request(db, a, q):
    _tell(db, a, org_people(db, a, "procurement.approve", q.project_id), "Material requested", q.reason, q.project_id, "materials?tab=requests")


def _after_audit(db, a, x):
    _tell(db, a, [x.auditor_id], f"Audit planned: {x.title}", f"{x.scheduled_on:%d %b %Y}", x.project_id, f"audits/{x.id}")


def _after_finding(db, a, f):
    _tell(db, a, [f.assigned_to], f"Corrective action: {f.title}", f.corrective_action, f.project_id, f"audits/{f.audit_id}")


def _after_lead(db, a, x):
    _tell(db, a, [x.assigned_to], f"Lead assigned to you: {x.title}", "", None, f"sales/{x.id}")


def _after_order(db, a, o):
    _tell(db, a, org_people(db, a, "procurement.approve", o.project_id), f"Purchase order to approve: {o.number}", f"{o.total:,.2f}", o.project_id, f"materials/orders/{o.id}", "money")


AFTER_CREATE = {"tasks": _after_task, "site-notes": _after_note, "expenses": _after_expense, "material-requests": _after_request, "audits": _after_audit, "findings": _after_finding,
                "leads": _after_lead, "orders": _after_order}


# ------------------------------------------------------------------ changing and removing
EDITABLE = {  # status -> records can still be rewritten
    "quotes": ("draft", "sent"), "invoices": ("draft",), "orders": ("draft",), "expenses": ("submitted", "rejected"), "material-requests": ("requested",), "findings": ("open",)}


def mine_to_fix(a: OrgAccess, r: Resource, row) -> bool:
    """People can correct what they sent in themselves until someone acted on it."""
    return (r.key in ("expenses", "material-requests", "site-reports") and row.created_by == a.user.id and may(a, r, r.create, row)
            and (r.key == "site-reports" or row.status in EDITABLE[r.key]))


@router.patch("/records/{kind}/{row_id}")
def update_record(org_id: int, kind: str, row_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    row = fetch(db, a, r, row_id, lock=True)
    if not r.schema or kind == "payments":
        raise HTTPException(409, "This record cannot be edited. Void it and record it again.")
    if not may(a, r, r.edit, row) and not mine_to_fix(a, r, row):
        raise HTTPException(403, FORBIDDEN)
    if kind in EDITABLE and row.status not in EDITABLE[kind]:
        raise HTTPException(409, f"This {r.one} is {row.status.replace('_', ' ')} and can no longer be edited.")
    fields = r.schema.model_fields
    current = {k: getattr(row, k) for k in fields}
    body = validated(r, current | {k: v for k, v in payload.items() if k in fields})
    data = values(r, body)
    if data.get("project_id") != current.get("project_id"):
        if kind not in ("leads", "quotes"):
            raise HTTPException(409, "A record cannot move to another project.")
    changed_refs = {k: v for k, v in data.items() if v != current.get(k)} | {"project_id": data.get("project_id")}
    rec.check_refs(db, a, r, changed_refs)
    if kind in ("quotes", "invoices"):
        data |= rec.price(body.lines, body.tax_rate)
    elif kind == "orders":
        data |= _order_lines(db, a, body)
    elif kind == "tasks":
        data["depends_on"] = rec.check_dependencies(db, row.project_id, row.id, data["depends_on"])
        if any(data[k] != current[k] for k in ("assignee_id", "contractor_id", "employee_id")):
            _may_assign(a, row.project_id, data["assignee_id"])
        if data["status"] == "done" and row.status != "done":
            _may_accept(a, row)
    elif kind == "leads" and data["stage"] in ("won", "lost") and row.stage != data["stage"]:
        data["closed_at"] = utcnow()
    elif kind == "expenses" and row.status == "rejected":
        data |= {"status": "submitted", "decided_by": None, "decided_at": None}
    before = {k: getattr(row, k) for k in data}
    changes = {k: v for k, v in data.items() if v != before[k] and k not in ("subtotal", "tax", "closed_at")}
    if not changes:
        return read_record(org_id, kind, row_id, db, user)
    for k, v in data.items():
        setattr(row, k, v)
    if kind == "tasks":
        _task_state(db, row)
    show = lambda d: "; ".join(f"{k.removesuffix('_id').replace('_', ' ')}: {'changed' if isinstance(d[k], list) else d[k]}" for k in changes)[:1000]  # noqa: E731
    log(db, a, r, f"{r.one.capitalize()} changed", row, ", ".join(k.removesuffix("_id").replace("_", " ") for k in changes), show(before), show(data))
    if kind == "tasks":
        rec.update_progress(db, row.project_id)
        if {"assignee_id", "contractor_id", "employee_id"} & set(changes):
            _tell(db, a, _task_people(db, row), f"Task assigned to you: {row.title}", f"Due {row.due_on:%d %b %Y}" if row.due_on else "", row.project_id, f"tasks/{row.id}")
    elif kind == "leads" and "assigned_to" in changes:
        _after_lead(db, a, row)
    elif kind == "audits" and "auditor_id" in changes:
        _after_audit(db, a, row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Another record already uses these details.")
    return read_record(org_id, kind, row_id, db, user)


# type -> records that keep it from being deleted
USED_BY = {"contractors": [(b.Contract, "contractor_id"), (b.Expense, "contractor_id"), (b.Task, "contractor_id"), (b.Employee, "contractor_id"), (b.Audit, "contractor_id")],
           "contracts": [(b.Expense, "contract_id")], "vendors": [(b.Order, "vendor_id"), (b.Expense, "vendor_id")], "employees": [(b.Attendance, "employee_id"), (b.Task, "employee_id")],
           "milestones": [(b.Invoice, "milestone_id"), (b.Task, "milestone_id")], "leads": [(b.Quote, "lead_id")]}
ARCHIVE = {"customers", "materials"}


@router.delete("/records/{kind}/{row_id}")
def delete_record(org_id: int, kind: str, row_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    row = fetch(db, a, r, row_id, lock=True)
    if not may(a, r, r.delete, row) and not mine_to_fix(a, r, row):
        raise HTTPException(403, FORBIDDEN)
    if kind in ARCHIVE:
        row.archived_at = None if row.archived_at else utcnow()
        log(db, a, r, f"{r.one.capitalize()} {'archived' if row.archived_at else 'restored'}", row)
        db.commit()
        return {"archived": bool(row.archived_at)}
    if kind in ("payments", "stock-moves"):
        raise HTTPException(409, "These records stay for good. Void the payment or correct the stock instead.")
    if kind in ("invoices", "orders", "quotes") and row.status != "draft" or kind == "expenses" and row.status == "approved" or kind == "material-requests" and row.status not in EDITABLE[kind]:
        raise HTTPException(409, f"This {r.one} is {row.status.replace('_', ' ')} and cannot be deleted.")
    if kind == "leads" and row.project_id:
        raise HTTPException(409, "This lead became a project and cannot be deleted.")
    for model, column in USED_BY.get(kind, ()):
        if db.query(model.id).filter(getattr(model, column) == row_id).first():
            raise HTTPException(409, f"This {r.one} is used by other records. Make it inactive instead." if hasattr(row, "status") else f"This {r.one} is used by other records.")
    if kind == "tasks":
        for t in db.query(b.Task).filter(b.Task.project_id == row.project_id):
            if row_id in (t.depends_on or []):
                t.depends_on = [i for i in t.depends_on if i != row_id]
    log(db, a, r, f"{r.one.capitalize()} deleted", row)
    for c in db.query(b.Comment).filter(b.Comment.entity == kind, b.Comment.entity_id == row_id).all():
        if c.file_key:
            storage.delete(c.file_key)
        db.delete(c)
    project_id = getattr(row, "project_id", None)
    db.delete(row)
    if kind == "tasks":
        rec.update_progress(db, project_id)
    db.commit()
    return {"deleted": True}


# ------------------------------------------------------------------ steps
class ActionIn(BaseModel):
    note: str = Field("", max_length=2000)
    progress: int | None = Field(None, ge=0, le=100)
    status: str | None = Field(None, max_length=20)
    lines: list[dict] = Field([], max_length=200)
    project_name: str = Field("", max_length=200)
    start_date: date | None = None
    end_date: date | None = None


def _may_accept(a: OrgAccess, t: b.Task) -> None:
    handed_in = t.status == "submitted" or t.contractor_id
    if not (a.can("tasks.approve", t.project_id) or (a.can("tasks.edit", t.project_id) and not handed_in)):
        raise HTTPException(403, "Someone who accepts work on this project has to finish this task.")


def actions_for(a: OrgAccess, r: Resource, row, d: dict) -> list[str]:
    """Names of the steps this person can take now. The buttons follow this list; the server checks again."""
    can = lambda p: may(a, r, p, row)  # noqa: E731
    s = getattr(row, "status", None)
    k = r.key
    if k == "quotes":
        return (["send"] if s == "draft" else ["accept", "reject"] if s == "sent" else []) if can("sales.edit") else []
    if k == "leads":
        return (["convert"] if not row.project_id and s is None and row.stage != "lost" else []) if can("sales.edit") else []
    if k == "invoices":
        return (["issue"] if s == "draft" and can("finance.edit") else []) + (["pay"] if d["balance"] > 0 and can("payments.manage") else []) + (
            ["void"] if s == "issued" and not d["paid"] and can("finance.delete") else [])
    if k == "expenses":
        return (["approve", "reject"] if s == "submitted" and can("finance.approve") else []) + (["pay"] if d["balance"] > 0 and can("payments.manage") else [])
    if k == "payments":
        return ["void"] if not row.voided_at and can("payments.manage") else []
    if k == "orders":
        return ((["approve"] if s == "draft" and can("procurement.approve") else []) + (["order"] if s == "approved" and can("procurement.create") else [])
                + (["receive"] if s in ("ordered", "part_received") and can("procurement.stock") else [])
                + (["cancel"] if s in ("draft", "approved", "ordered") and can("procurement.delete") else []))
    if k == "material-requests":
        return (["approve", "reject"] if s == "requested" and can("procurement.approve") else []) + (["fulfil"] if s == "approved" and can("procurement.stock") else [])
    if k == "audits":
        return (["start"] if s == "scheduled" and can("audits.perform") else ["complete"] if s == "in_progress" and can("audits.perform") else []) + (
            ["cancel"] if s in ("scheduled", "in_progress") and can("audits.delete") else [])
    if k == "findings":
        return (["fix"] if s == "open" and (row.assigned_to == a.user.id or can("audits.perform")) else []) + (["verify", "reopen"] if s == "fixed" and can("audits.verify") else [])
    if k == "tasks":
        accept = can("tasks.approve") or (can("tasks.edit") and not (s == "submitted" or row.contractor_id))
        return (["progress"] if s != "done" and (can("tasks.edit") or d["mine"]) else []) + (["accept"] if s != "done" and accept else []) + (
            ["return"] if s in ("submitted", "done") and can("tasks.approve") else [])
    if k == "site-notes":
        return ["close" if s != "closed" else "reopen"] if can("site.edit") or row.assigned_to == a.user.id else []
    return []


# Declared before the general "/{action}" route, which would otherwise answer for it.
@router.post("/records/{kind}/{row_id}/comments", status_code=201)
async def add_comment(org_id: int, kind: str, row_id: int, body: str = Form("", max_length=8000), channel: str = Form("", max_length=20), file: UploadFile | None = File(None),
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    row = fetch(db, a, r, row_id)
    if not _can_comment(a, r, row):
        raise HTTPException(403, FORBIDDEN)
    if not body.strip() and not file:
        raise HTTPException(422, "Write something or attach a file.")
    key = name = ""
    if file:
        name = Path(file.filename or "file").name[:200]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in EVIDENCE:
            raise HTTPException(422, "Attach a photo, PDF, Word, Excel, CSV or text file.")
        data = await file.read(25 * 1024 * 1024 + 1)
        if len(data) > 25 * 1024 * 1024:
            raise HTTPException(413, "Files can be up to 25 MB.")
        key = storage.save(storage.new_key(getattr(row, "project_id", None) or 0, "records", ext), data)
    db.add(b.Comment(org_id=org_id, entity=kind, entity_id=row_id, project_id=getattr(row, "project_id", None), body=body.strip(), channel=channel, file_key=key, file_name=name, author_id=user.id))
    people = {getattr(row, c, None) for c in ("created_by", "assigned_to", "assignee_id", "auditor_id")} | (_task_people(db, row) if kind == "tasks" else set())
    _tell(db, a, people, f"{user.full_name} commented", body or name, getattr(row, "project_id", None), LINKS.get(kind, "{id}").format(id=row_id) if kind in LINKS else None)
    db.commit()
    return comments(org_id, kind, row_id, db, user)


@router.post("/records/{kind}/{row_id}/{action}")
def act(org_id: int, kind: str, row_id: int, action: str, body: ActionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    if kind == "projects" or action == "pay":
        raise HTTPException(404, "Not found.")
    row = fetch(db, a, r, row_id, lock=True)
    if action not in actions_for(a, r, row, serialize(db, a, r, [row])[0]):
        raise HTTPException(409, "This step is not available. Someone may have changed the record, or your role does not include it.")
    before = getattr(row, "status", None)
    extra = STEPS[kind](db, a, row, action, body) or {}
    after = getattr(row, "status", None)
    log(db, a, r, f"{r.one.capitalize()} {DONE.get(action, action)}", row, body.note.strip(), before if before != after else None, after if before != after else None)
    db.commit()
    return read_record(org_id, kind, row_id, db, user) | extra


def _quote_step(db, a, x, action, body):
    x.status = {"send": "sent", "accept": "accepted", "reject": "rejected"}[action]
    if action == "send":
        x.issued_on = today()
    lead = db.query(b.Lead).filter(b.Lead.id == x.lead_id).first() if x.lead_id else None
    if lead and lead.stage not in ("won", "lost"):
        if action == "send":
            lead.value = x.total
            if lead.stage != "negotiation":  # a revised offer does not undo progress
                lead.stage = "proposal"
        elif action == "accept":
            lead.stage, lead.value, lead.closed_at = "won", x.total, utcnow()


def _lead_step(db, a, x, action, body):
    """A won lead becomes a customer and, when asked, a project. Nothing is typed twice."""
    if not a.can("customers.create"):
        raise HTTPException(403, "Your role does not allow adding customers.")
    if not x.customer_id:
        name = x.contact_name or x.title
        same = db.query(b.Customer).filter(b.Customer.org_id == a.org.id, b.Customer.email == x.contact_email, b.Customer.email != "").first()
        if same:
            x.customer_id = same.id
        else:
            c = b.Customer(org_id=a.org.id, name=name, email=x.contact_email, phone=x.contact_phone, address=x.location)
            db.add(c)
            db.flush()
            log(db, a, RESOURCES["customers"], "Customer created", c, "from a lead")
            x.customer_id = c.id
    quotes = db.query(b.Quote).filter(b.Quote.lead_id == x.id).all()
    if body.project_name.strip():
        if not a.can("project.create"):
            raise HTTPException(403, "Your role does not allow creating projects.")
        if not body.start_date or not body.end_date or body.end_date < body.start_date:
            raise HTTPException(422, "Give the project a start date and a later finish date.")
        from backend.app.api.projects import ProjectFields, new_project
        fields = ProjectFields(name=body.project_name, project_type=x.project_type or "Residential", status="planning", start_date=body.start_date, expected_end_date=body.end_date)
        p = new_project(db, a.user, a.org.id, fields, db.get(b.Customer, x.customer_id), location=x.location)
        x.project_id = p.id
        for k in quotes:
            k.project_id = p.id
    for k in quotes:
        k.customer_id = x.customer_id
    if x.stage != "won":
        x.stage, x.closed_at = "won", utcnow()
    return {"converted": {"customer_id": x.customer_id, "project_id": x.project_id}}


def _invoice_step(db, a, x, action, body):
    if action == "issue":
        x.status = "issued"
        client = db.query(b.Customer.user_id).filter(b.Customer.id == x.customer_id).scalar()
        _tell(db, a, [client], f"New invoice {x.number}", f"{x.total:,.2f}, due {x.due_on:%d %b %Y}", x.project_id, f"finance/invoices/{x.id}", "money")
    else:
        if not body.note.strip():
            raise HTTPException(422, "Say why the invoice is void.")
        x.status = "void"


def _expense_step(db, a, x, action, body):
    if action == "reject" and not body.note.strip():
        raise HTTPException(422, "Say why the expense is rejected.")
    x.status, x.decided_by, x.decided_at, x.decision_note = "approved" if action == "approve" else "rejected", a.user.id, utcnow(), body.note.strip()[:400]
    _tell(db, a, [x.created_by], f"Expense {x.status}: {x.description}", x.decision_note, x.project_id, f"finance/expenses/{x.id}", "money")


def _payment_step(db, a, x, action, body):
    if not body.note.strip():
        raise HTTPException(422, "Say why the payment is void.")
    x.voided_at, x.void_reason = utcnow(), body.note.strip()[:300]


def _order_step(db, a, o, action, body):
    if action == "approve":
        o.status, o.approved_by = "approved", a.user.id
        _tell(db, a, [o.created_by], f"Purchase order approved: {o.number}", "", o.project_id, f"materials/orders/{o.id}")
    elif action == "order":
        o.status, o.ordered_at = "ordered", utcnow()
    elif action == "cancel":
        if any(x.get("received") for x in o.lines):
            raise HTTPException(409, "Goods were already received on this order.")
        o.status = "cancelled"
        db.query(b.MaterialRequest).filter(b.MaterialRequest.order_id == o.id).update({"status": "approved", "order_id": None})
    else:
        _receive(db, a, o, body)


def _receive(db, a, o, body):
    """Delivered quantities go into stock at the price on the order."""
    got = {}
    for x in body.lines:
        try:
            got[int(x["material_id"])] = Decimal(str(x["quantity"]))
        except (KeyError, ValueError, ArithmeticError):
            raise HTTPException(422, "Enter the delivered quantities.")
    got = {k: v for k, v in got.items() if v}
    if not got or any(not v.is_finite() or v < 0 for v in got.values()):
        raise HTTPException(422, "Enter at least one delivered quantity.")
    if set(got) - {x["material_id"] for x in o.lines}:
        raise HTTPException(422, "That material is not on this order.")
    lines = []
    for x in o.lines:
        n = got.get(x["material_id"], ZERO)
        open_ = Decimal(str(x["quantity"])) - Decimal(str(x["received"]))
        if n > open_:
            raise HTTPException(422, f"Only {open_.normalize():f} is still expected for one of the materials.")
        if n:
            db.add(b.StockMove(org_id=a.org.id, material_id=x["material_id"], project_id=o.project_id, kind="receipt", quantity=n, unit_cost=money(x["rate"]), order_id=o.id,
                               note=body.note.strip()[:300], created_by=a.user.id))
            db.query(b.Material).filter(b.Material.id == x["material_id"]).update({"unit_cost": money(x["rate"])})
        lines.append(x | {"received": float(Decimal(str(x["received"])) + n)})
    o.lines = lines
    o.status = "received" if all(x["received"] >= x["quantity"] for x in lines) else "part_received"
    if o.status == "received":
        db.query(b.MaterialRequest).filter(b.MaterialRequest.order_id == o.id, b.MaterialRequest.status == "ordered").update({"status": "fulfilled"})


def _request_step(db, a, q, action, body):
    if action in ("approve", "reject"):
        if action == "reject" and not body.note.strip():
            raise HTTPException(422, "Say why the request is rejected.")
        q.status, q.decided_by, q.decided_at = "approved" if action == "approve" else "rejected", a.user.id, utcnow()
        _tell(db, a, [q.created_by], f"Material request {q.status}", body.note, q.project_id, "materials?tab=requests")
    else:  # from the central store
        move_stock(db, a, q.material_id, None, q.project_id, q.quantity, "transfer", "Requested material", q.id)
        q.status = "fulfilled"


def _audit_step(db, a, x, action, body):
    if action == "complete":
        x.summary = body.note.strip() or x.summary
        if not x.summary:
            raise HTTPException(422, "Write a short conclusion.")
        x.completed_at = utcnow()
    x.status = {"start": "in_progress", "complete": "completed", "cancel": "cancelled"}[action]


def _finding_step(db, a, f, action, body):
    note = body.note.strip()
    if action == "fix":
        if not note:
            raise HTTPException(422, "Describe what was done.")
        f.status, f.fixed_note, f.fixed_by = "fixed", note, a.user.id
        _tell(db, a, org_people(db, a, "audits.verify", f.project_id), f"Ready to verify: {f.title}", note, f.project_id, f"audits/{f.audit_id}")
    elif action == "verify":
        f.status, f.verified_by = "verified", a.user.id
    else:
        f.status, f.fixed_by = "open", None
        _tell(db, a, [f.assigned_to], f"Not accepted: {f.title}", note, f.project_id, f"audits/{f.audit_id}")


def _task_step(db, a, t, action, body):
    before = t.status
    if action == "accept":
        t.status = "done"
    elif action == "return":
        if not body.note.strip():
            raise HTTPException(422, "Say what is missing.")
        t.status, t.progress = "in_progress", min(t.progress, 90)
    else:
        status = body.status or ("in_progress" if t.status == "todo" else t.status)
        if status not in ("todo", "in_progress", "blocked", "submitted"):
            raise HTTPException(422, "Choose in progress, blocked or finished.")
        if status == "blocked" and not body.note.strip():
            raise HTTPException(422, "Say what is in the way.")
        t.status = status
        if body.progress is not None:
            t.progress = body.progress
    _task_state(db, t)
    if body.note.strip():
        db.add(b.Comment(org_id=a.org.id, entity="tasks", entity_id=t.id, project_id=t.project_id, body=body.note.strip(), channel=t.status, author_id=a.user.id))
    rec.update_progress(db, t.project_id)
    if t.status != before:
        people = _task_people(db, t) if action != "progress" else {t.created_by, *(org_people(db, a, "tasks.approve", t.project_id) if t.status == "submitted" else ())}
        _tell(db, a, people, f"{t.title}: {t.status.replace('_', ' ')}", body.note, t.project_id, f"tasks/{t.id}")


def _note_step(db, a, n, action, body):
    n.status = "closed" if action == "close" else "open"
    if body.note.strip():
        db.add(b.Comment(org_id=a.org.id, entity="site-notes", entity_id=n.id, project_id=n.project_id, body=body.note.strip(), author_id=a.user.id))
    _tell(db, a, [n.created_by], f"{n.title}: {n.status}", body.note, n.project_id, "site")


STEPS = {"quotes": _quote_step, "leads": _lead_step, "invoices": _invoice_step, "expenses": _expense_step, "payments": _payment_step, "orders": _order_step, "material-requests": _request_step,
         "audits": _audit_step, "findings": _finding_step, "tasks": _task_step, "site-notes": _note_step}


# ------------------------------------------------------------------ stock
class StockIn(BaseModel):
    kind: Literal["transfer", "consumption", "adjustment"]
    material_id: int
    from_project: int | None = None   # empty: the central store
    to_project: int | None = None
    quantity: Decimal = Field(max_digits=14, decimal_places=3)
    note: str = Field("", max_length=300)


def move_stock(db: Session, a: OrgAccess, material_id: int, source: int | None, target: int | None, quantity: Decimal, kind: str, note: str, request_id: int | None = None) -> None:
    m = db.query(b.Material).filter(b.Material.id == material_id, b.Material.org_id == a.org.id).with_for_update().first()  # one move at a time, so stock cannot go below zero
    if not m:
        raise HTTPException(422, "Choose a material from the list.")
    held = rec.stock_at(db, material_id, source)
    if kind != "adjustment" and quantity <= 0 or not quantity:
        raise HTTPException(422, "Enter a quantity.")
    leaving = -quantity if kind == "adjustment" else quantity
    if held - leaving < 0:
        raise HTTPException(409, f"Only {float(held):g} {m.unit} of {m.name} is there.")
    row = dict(org_id=a.org.id, material_id=material_id, kind=kind, unit_cost=m.unit_cost, note=note.strip(), created_by=a.user.id, request_id=request_id)
    db.add(b.StockMove(**row, project_id=source, quantity=-leaving))
    if kind == "transfer":
        if source == target:
            raise HTTPException(422, "Choose two different places.")
        db.add(b.StockMove(**row, project_id=target, quantity=quantity))
    db.flush()
    left, total = rec.stock_at(db, material_id, source), db.query(func.sum(b.StockMove.quantity)).filter(b.StockMove.material_id == material_id).scalar() or ZERO
    if kind != "transfer" and m.reorder_level and total <= m.reorder_level < total + leaving:
        _tell(db, a, org_people(db, a, "procurement.create", source), f"Low stock: {m.name}", f"{float(total):g} {m.unit} left", source, f"materials?q={m.name}")
    audit(db, a.user, f"Stock {kind}", "Procurement", source, f"{m.name}: {float(quantity):g} {m.unit}, {float(left):g} left", "Material", m.id, org_id=a.org.id)


@router.post("/stock", status_code=201)
def stock(org_id: int, body: StockIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    perm = "procurement.create" if body.kind == "adjustment" else "procurement.stock"
    a.require(perm, body.from_project)
    if body.kind == "transfer":
        a.require(perm, body.to_project)
    move_stock(db, a, body.material_id, body.from_project, body.to_project, body.quantity, body.kind, body.note)
    db.commit()
    return {"saved": True}


class OrderRequestsIn(BaseModel):
    request_ids: list[int] = Field(min_length=1, max_length=100)


@router.post("/orders/{order_id}/requests")
def order_requests(org_id: int, order_id: int, body: OrderRequestsIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Marks approved requests as covered by a purchase order."""
    a = org_access(db, user, org_id)
    o = fetch(db, a, RESOURCES["orders"], order_id)
    allow(a, RESOURCES["orders"], "procurement.create", o.project_id)
    n = (db.query(b.MaterialRequest).filter(b.MaterialRequest.org_id == org_id, b.MaterialRequest.id.in_(body.request_ids), b.MaterialRequest.status == "approved",
                                            b.MaterialRequest.project_id == o.project_id, b.MaterialRequest.material_id.in_([x["material_id"] for x in o.lines]))
         .update({"status": "ordered", "order_id": o.id}, synchronize_session=False))
    db.commit()
    return {"linked": n}


# ------------------------------------------------------------------ units of a whole building
class UnitsIn(BaseModel):
    project_id: int
    building: str = Field("", max_length=60)
    first_floor: int = Field(1, ge=-20, le=300)
    last_floor: int = Field(1, ge=-20, le=300)
    per_floor: int = Field(4, ge=1, le=60)
    unit_type: str = Field("", max_length=60)
    area: Decimal = Field(ZERO, ge=0, le=9999999)
    price: Decimal = Field(ZERO, ge=0, le=Decimal("999999999999"))


@router.post("/units/generate", status_code=201)
def generate_units(org_id: int, body: UnitsIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Numbers units floor by floor (101, 102, 201, ...). Numbers that already exist are left alone."""
    a = org_access(db, user, org_id)
    a.require("sales.edit", body.project_id)
    floors = range(body.first_floor, body.last_floor + 1)
    if not floors or len(floors) * body.per_floor > 2000:
        raise HTTPException(422, "Choose a floor range that makes between 1 and 2,000 units.")
    building = body.building.strip()
    have = {n for n, in db.query(b.Unit.number).filter(b.Unit.project_id == body.project_id, b.Unit.building == building)}
    made = [b.Unit(org_id=org_id, project_id=body.project_id, building=building, floor=f, number=n, unit_type=body.unit_type.strip(), area=body.area, price=money(body.price))
            for f in floors for i in range(1, body.per_floor + 1) if (n := f"{'B' + str(-f) + '-' if f < 0 else f or 'G'}{i:02d}") not in have]
    db.add_all(made)
    audit(db, user, "Units added", "Sales", body.project_id, f"{len(made)} units{' in ' + building if building else ''}", org_id=org_id)
    db.commit()
    return {"created": len(made), "skipped": len(floors) * body.per_floor - len(made)}


# ------------------------------------------------------------------ attendance for a whole crew
class CrewRow(BaseModel):
    employee_id: int
    status: Literal["present", "half_day", "absent", "leave"]
    hours: float | None = Field(None, ge=0, le=24)
    note: str = Field("", max_length=200)


class CrewIn(BaseModel):
    project_id: int
    day: date
    rows: list[CrewRow] = Field(min_length=1, max_length=500)


@router.get("/crew")
def crew(org_id: int, project_id: int, day: date, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Everyone assigned to a project on a day, with the attendance recorded so far."""
    a = org_access(db, user, org_id)
    a.require("workforce.view", project_id)
    rows = (db.query(b.Employee, b.Assignment.duty, b.Attendance).join(b.Assignment, b.Assignment.employee_id == b.Employee.id)
            .outerjoin(b.Attendance, (b.Attendance.employee_id == b.Employee.id) & (b.Attendance.project_id == project_id) & (b.Attendance.day == day))
            .filter(b.Assignment.project_id == project_id, b.Assignment.start_on <= day, or_(b.Assignment.end_on.is_(None), b.Assignment.end_on >= day),
                    b.Employee.status != "inactive").order_by(b.Employee.name).all())
    seen = {}
    for e, duty, at in rows:
        seen.setdefault(e.id, {"employee_id": e.id, "name": e.name, "code": e.code, "duty": duty or e.designation, "on_leave": e.status == "on_leave", "status": at.status if at else None,
                               "hours": float(at.hours) if at and at.hours is not None else None, "note": at.note if at else ""})
    return {"rows": list(seen.values()), "can_edit": a.can("attendance.manage", project_id)}


@router.put("/crew")
def save_crew(org_id: int, body: CrewIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require("attendance.manage", body.project_id)
    if body.day > today():
        raise HTTPException(422, "Attendance cannot be recorded for a future day.")
    allowed = {i for i, in db.query(b.Employee.id).join(b.Assignment, b.Assignment.employee_id == b.Employee.id).filter(
        b.Employee.org_id == org_id, b.Assignment.project_id == body.project_id, b.Assignment.start_on <= body.day, or_(b.Assignment.end_on.is_(None), b.Assignment.end_on >= body.day))}
    if {x.employee_id for x in body.rows} - allowed:
        raise HTTPException(422, "Someone on this list is not assigned to the project on that day.")
    have = {x.employee_id: x for x in db.query(b.Attendance).filter(b.Attendance.project_id == body.project_id, b.Attendance.day == body.day)}
    for x in body.rows:
        data = values(RESOURCES["attendance"], rec.AttendanceIn(project_id=body.project_id, day=body.day, **x.model_dump()))
        row = have.get(x.employee_id)
        if row:
            row.status, row.hours, row.note, row.recorded_by = data["status"], data["hours"], data["note"], user.id
        else:
            db.add(b.Attendance(**data, org_id=org_id, recorded_by=user.id))
    audit(db, user, "Attendance recorded", "Workforce", body.project_id, f"{len(body.rows)} people on {body.day:%d %b %Y}", org_id=org_id)
    db.commit()
    return crew(org_id, body.project_id, body.day, db, user)


# ------------------------------------------------------------------ conversation and evidence
def _can_comment(a: OrgAccess, r: Resource, row) -> bool:
    return may(a, r, r.edit, row) or may(a, r, r.create, row) or r.key in ("tasks", "site-notes", "findings")


@router.get("/records/{kind}/{row_id}/comments")
def comments(org_id: int, kind: str, row_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a, r = org_access(db, user, org_id), resource(kind)
    row = fetch(db, a, r, row_id)
    rows = (db.query(b.Comment, User.full_name).outerjoin(User, User.id == b.Comment.author_id)
            .filter(b.Comment.entity == kind, b.Comment.entity_id == row_id, b.Comment.org_id == org_id).order_by(b.Comment.id.desc()).limit(200).all())
    return {"can_comment": _can_comment(a, r, row), "items": [{"id": c.id, "author": n or "Former member", "body": c.body, "channel": c.channel, "file_name": c.file_name or None,
                                                              "file_url": storage.signed_url(c.file_key, filename=c.file_name) if c.file_key else None, "at": c.created_at} for c, n in rows]}


LINKS = {"tasks": "tasks/{id}", "leads": "sales/{id}", "customers": "customers/{id}", "contractors": "contractors/{id}", "invoices": "finance/invoices/{id}", "expenses": "finance/expenses/{id}",
         "orders": "materials/orders/{id}", "audits": "audits/{id}", "site-notes": "site"}
