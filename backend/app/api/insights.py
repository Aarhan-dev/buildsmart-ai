"""
Figures for dashboards, the finance pages, the calendar and search.

Every number is counted from the records when asked for, and only over what the person may see. Counts
are gathered into one statement where possible because the database can be far from the server.
"""
from collections import defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import String, and_, case, cast, func, literal, or_, select, union_all
from sqlalchemy.orm import Session

from backend.app.core.clock import today
from backend.app.core.database import get_db
from backend.app.core.permissions import OrgAccess, org_access, place
from backend.app.core.security import get_current_user
from backend.app.models import business as b
from backend.app.models.models import Project, User
from backend.app.models.safety import Inspection
from backend.app.services.records import RESOURCES, own_tasks, paid_on, scope

router = APIRouter(prefix="/orgs/{org_id}", tags=["Insights"])


def _f(v) -> float:
    return round(float(v or 0), 2)


def _in(a: OrgAccess, model, perm: str, project_id: int | None):
    """Rows of a project record the person may count: the project asked for, or all theirs plus company-wide ones."""
    ids = [i for i in a.project_ids(perm) if project_id in (None, i)]
    within = model.project_id.in_(ids)
    if project_id is None and a.can(perm):
        within = or_(within, model.project_id.is_(None))
    return and_(model.org_id == a.org.id, within)


def _holds(a: OrgAccess, perm: str, project_id: int | None) -> bool:
    return a.can(perm, project_id) if project_id is not None else a.can_somewhere(perm)


@router.get("/overview")
def overview(org_id: int, project_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """What needs attention now. A count is present only when the person may act on or see what it counts."""
    a = org_access(db, user, org_id)
    if project_id is not None and project_id not in a.projects:
        raise HTTPException(404, "Project not found.")
    now, soon = today(), today() + timedelta(days=30)
    T, E, I, O, Q, F, A, L, M = b.Task, b.Expense, b.Invoice, b.Order, b.MaterialRequest, b.Finding, b.Audit, b.Lead, b.Milestone
    paid_i, paid_e = paid_on(b.Payment.invoice_id, I), paid_on(b.Payment.expense_id, E)
    n = {}

    def count(key, perm, model, *where):
        if _holds(a, perm, project_id):
            n[key] = select(func.count(model.id)).where(_in(a, model, perm, project_id), *where).scalar_subquery()

    count("tasks_open", "tasks.view", T, T.status != "done")
    count("tasks_overdue", "tasks.view", T, T.status != "done", T.due_on < now)
    count("tasks_blocked", "tasks.view", T, T.status == "blocked")
    count("tasks_submitted", "tasks.approve", T, T.status == "submitted")
    count("expenses_to_approve", "finance.approve", E, E.status == "submitted")
    count("bills_overdue", "finance.view", E, E.status == "approved", E.due_on < now, paid_e < E.amount)
    count("invoices_draft", "finance.edit", I, I.status == "draft")
    count("invoices_overdue", "finance.view", I, I.status == "issued", I.due_on < now, paid_i < I.total)
    count("orders_to_approve", "procurement.approve", O, O.status == "draft")
    count("orders_late", "procurement.view", O, O.status.in_(["approved", "ordered", "part_received"]), O.expected_on < now)
    count("requests_to_approve", "procurement.approve", Q, Q.status == "requested")
    count("findings_open", "audits.view", F, F.status == "open")
    count("findings_to_verify", "audits.verify", F, F.status == "fixed")
    count("audits_due", "audits.view", A, A.status == "scheduled", A.scheduled_on <= now + timedelta(days=7))
    count("milestones_overdue", "tasks.view", M, M.done_on.is_(None), M.due_on < now)
    count("site_issues", "site.view", b.SiteNote, b.SiteNote.status != "closed", b.SiteNote.kind.in_(["issue", "request"]))
    n["my_tasks"] = select(func.count(T.id)).where(T.org_id == org_id, T.status != "done", own_tasks(a), *([T.project_id == project_id] if project_id else [])).scalar_subquery()
    if _holds(a, "workforce.view", project_id):
        day = [b.Attendance.org_id == org_id, b.Attendance.day == now, b.Attendance.project_id.in_([project_id] if project_id else a.project_ids("workforce.view"))]
        n["present_today"] = select(func.count(b.Attendance.id)).where(*day, b.Attendance.status.in_(["present", "half_day"])).scalar_subquery()
        n["recorded_today"] = select(func.count(b.Attendance.id)).where(*day).scalar_subquery()
        if project_id is None:
            n["employees"] = select(func.count(b.Employee.id)).where(b.Employee.org_id == org_id, b.Employee.status == "active").scalar_subquery()
        else:
            n["employees"] = select(func.count(func.distinct(b.Assignment.employee_id))).where(b.Assignment.project_id == project_id, b.Assignment.start_on <= now, or_(
                b.Assignment.end_on.is_(None), b.Assignment.end_on >= now)).scalar_subquery()
    if project_id is None and a.can_somewhere("sales.view"):
        is_open = L.stage.notin_(["won", "lost"])
        n["leads_open"] = select(func.count(L.id)).where(L.org_id == org_id, is_open).scalar_subquery()
        n["follow_ups"] = select(func.count(L.id)).where(L.org_id == org_id, is_open, L.follow_up_on <= now).scalar_subquery()
    if project_id is None and a.can_somewhere("procurement.view"):
        held = select(func.coalesce(func.sum(b.StockMove.quantity), 0)).where(b.StockMove.material_id == b.Material.id).correlate(b.Material).scalar_subquery()
        n["low_stock"] = select(func.count(b.Material.id)).where(b.Material.org_id == org_id, b.Material.archived_at.is_(None), b.Material.reorder_level > 0,
                                                                held <= b.Material.reorder_level).scalar_subquery()
    keys = list(n)
    row = db.execute(select(*(n[k].label(k) for k in keys))).one()
    counts = {k: int(v or 0) for k, v in zip(keys, row)}

    # Projects with the plan beside the work done.
    ids = [project_id] if project_id else list(a.projects)
    money = {}
    if ids and a.project_ids("finance.view"):
        money = {i: x for i, *x in _project_money(db, [i for i in ids if a.can("finance.view", i)])}
    next_up = {}
    if ids:
        clause = [M.project_id.in_(ids), M.done_on.is_(None)]
        for m in db.query(M).filter(*clause).order_by(M.due_on.desc()):
            if a.can("tasks.view", m.project_id) or (m.shared and a.can("portal.view", m.project_id)):
                next_up[m.project_id] = {"name": m.name, "due_on": m.due_on}
    projects = []
    for i in ids:
        p = a.projects[i]
        out = {"id": i, "name": p.project.name, "code": p.project.project_code, "location": place(p.project.location), "status": p.project.status, "start_date": p.project.start_date,
               "expected_end_date": p.project.expected_end_date, "progress": round(p.project.actual_progress or 0), "planned": planned(p.project), "role_label": p.label,
               "next_milestone": next_up.get(i)}
        if i in money:
            budget, spent, invoiced, received = money[i]
            out |= {"budget": _f(budget or p.project.budget), "spent": _f(spent), "invoiced": _f(invoiced), "received": _f(received)}
        projects.append(out)
    expiring = []
    if project_id is None and a.can_somewhere("workforce.view"):
        for e in db.query(b.Employee.id, b.Employee.name, b.Employee.certifications).filter(b.Employee.org_id == org_id, b.Employee.status != "inactive"):
            for c in e.certifications or []:
                if c.get("expires_on") and date.fromisoformat(c["expires_on"]) <= soon:
                    expiring.append({"employee_id": e.id, "name": e.name, "certificate": c["name"], "expires_on": c["expires_on"]})
        expiring.sort(key=lambda x: x["expires_on"])
    return {"counts": counts, "projects": projects, "certificates": expiring[:12]}


def planned(p: Project) -> int | None:
    """How far the calendar is, for comparison with the work done."""
    try:
        start, end = date.fromisoformat(p.start_date[:10]), date.fromisoformat(p.expected_end_date[:10])
    except (TypeError, ValueError):
        return None
    return round(100 * min(1, max(0, (today() - start).days / max(1, (end - start).days))))


def _project_money(db: Session, ids: list[int]):
    """(project, budget, approved cost, invoiced, received)"""
    if not ids:
        return []
    P, total = b.Payment, func.coalesce
    sub = lambda column, *where: total(select(func.sum(column)).where(*where).correlate(Project).scalar_subquery(), 0)  # noqa: E731
    return db.query(Project.id, sub(b.Budget.amount, b.Budget.project_id == Project.id), sub(b.Expense.amount, b.Expense.project_id == Project.id, b.Expense.status == "approved"),
                    sub(b.Invoice.total, b.Invoice.project_id == Project.id, b.Invoice.status == "issued"),
                    sub(P.amount, P.project_id == Project.id, P.direction == "in", P.voided_at.is_(None))).filter(Project.id.in_(ids)).all()


# ------------------------------------------------------------------ finance
def _month(column, db: Session):
    return func.to_char(column, "YYYY-MM") if db.get_bind().dialect.name == "postgresql" else func.strftime("%Y-%m", column)


@router.get("/finance")
def finance(org_id: int, project_id: int | None = None, months: int = Query(12, ge=3, le=36), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """
    Costs are approved expenses. Invoiced is issued invoices. Received and paid are payment records.
    Margin compares invoices and costs before tax, whether or not they were paid yet.
    """
    a = org_access(db, user, org_id)
    if project_id is None:
        a.require_somewhere("finance.view")
    else:
        a.require("finance.view", project_id)
    E, I, P, B, O, C = b.Expense, b.Invoice, b.Payment, b.Budget, b.Order, b.Contract
    now = today()
    cost, sold, pay = and_(_in(a, E, "finance.view", project_id), E.status == "approved"), and_(_in(a, I, "finance.view", project_id), I.status == "issued"), and_(
        _in(a, P, "finance.view", project_id), P.voided_at.is_(None))
    paid_i, paid_e = paid_on(P.invoice_id, I), paid_on(P.expense_id, E)
    s = lambda column, *where: func.coalesce(select(func.sum(column)).where(*where).scalar_subquery(), 0)  # noqa: E731
    billed = func.coalesce(select(func.sum(E.amount)).where(E.contract_id == C.id, E.status == "approved").correlate(C).scalar_subquery(), 0)
    ordered = func.coalesce(select(func.sum(E.amount)).where(E.order_id == O.id, E.status == "approved").correlate(O).scalar_subquery(), 0)
    row = db.execute(select(
        s(B.amount, _in(a, B, "finance.view", project_id)), s(E.amount, cost), s(E.tax, cost), s(E.amount, _in(a, E, "finance.view", project_id), E.status == "submitted"),
        s(I.total, sold), s(I.tax, sold), s(P.amount, pay, P.direction == "in"), s(P.amount, pay, P.direction == "out"),
        s(I.total - paid_i, sold, I.due_on < now, paid_i < I.total), s(E.amount - paid_e, cost, E.due_on < now, paid_e < E.amount),
        s(case((C.value > billed, C.value - billed), else_=0), _in(a, C, "finance.view", project_id), C.status == "active"),
        s(case((O.total > ordered, O.total - ordered), else_=0), _in(a, O, "finance.view", project_id), O.status.in_(["approved", "ordered", "part_received", "received"])))).one()
    budget, spent, spent_tax, waiting, invoiced, invoiced_tax, received, paid, overdue_in, overdue_out, contracts, orders = map(_f, row)
    if not budget:
        budget = _f(sum(m.project.budget or 0 for i, m in a.projects.items() if project_id in (None, i) and "finance.view" in m.perms))
    first = (now.replace(day=1) - timedelta(days=31 * (months - 1))).replace(day=1)
    flow = defaultdict(lambda: {"in": 0.0, "out": 0.0})
    for m, d, v in db.query(_month(P.paid_on, db), P.direction, func.sum(P.amount)).filter(pay, P.paid_on >= first).group_by(_month(P.paid_on, db), P.direction):
        flow[m][d] = _f(v)
    calendar, d = [], first
    while d <= now:
        calendar.append(f"{d:%Y-%m}")
        d = (d + timedelta(days=32)).replace(day=1)
    plan, actual = defaultdict(float), defaultdict(float)
    for c, v in db.query(B.category, func.sum(B.amount)).filter(_in(a, B, "finance.view", project_id)).group_by(B.category):
        plan[c] = _f(v)
    for c, v in db.query(E.category, func.sum(E.amount)).filter(cost).group_by(E.category):
        actual[c] = _f(v)
    by_project = []
    if project_id is None:
        names = a.projects
        for i, bud, sp, inv, rec in _project_money(db, a.project_ids("finance.view")):
            bud = _f(bud or names[i].project.budget)
            by_project.append({"id": i, "name": names[i].project.name, "budget": bud, "spent": _f(sp), "invoiced": _f(inv), "received": _f(rec)})
    aging = {"current": 0.0, "1-30": 0.0, "31-60": 0.0, "60+": 0.0}
    for due, left in db.query(I.due_on, I.total - paid_i).filter(sold, paid_i < I.total):
        late = (now - due).days
        aging["current" if late <= 0 else "1-30" if late <= 30 else "31-60" if late <= 60 else "60+"] += _f(left)
    return {"currency": (a.org.preferences or {}).get("currency", "INR"), "budget": budget, "spent": spent, "waiting_approval": waiting, "committed": _f(contracts + orders),
            "invoiced": invoiced, "received": received, "receivable": _f(invoiced - received), "overdue_in": overdue_in, "paid": paid, "payable": _f(spent - paid), "overdue_out": overdue_out,
            "margin": _f((invoiced - invoiced_tax) - (spent - spent_tax)), "net_cash": _f(received - paid), "remaining": _f(budget - spent),
            "cash_flow": [{"month": m, **flow[m]} for m in calendar], "aging": aging,
            "categories": [{"category": c, "budget": plan[c], "spent": actual[c]} for c in sorted({*plan, *actual}, key=lambda c: -max(plan[c], actual[c]))],
            "projects": sorted(by_project, key=lambda p: -p["spent"])}


# ------------------------------------------------------------------ sales
@router.get("/sales")
def sales(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    a.require_somewhere("sales.view")
    L, year = b.Lead, today() - timedelta(days=365)
    stages = {s: {"count": n, "value": _f(v)} for s, n, v in db.query(L.stage, func.count(), func.sum(L.value)).filter(L.org_id == org_id, or_(L.closed_at.is_(None), L.closed_at >= year)).group_by(L.stage)}
    sources = [{"source": s or "Not recorded", "leads": n, "won": int(w or 0)} for s, n, w in db.query(L.source, func.count(), func.sum(case((L.stage == "won", 1), else_=0))).filter(
        L.org_id == org_id, L.created_at >= year).group_by(L.source).order_by(func.count().desc()).limit(8)]
    won, lost = stages.get("won", {}).get("count", 0), stages.get("lost", {}).get("count", 0)
    U = b.Unit
    units = {s: {"count": n, "value": _f(v)} for s, n, v in db.query(U.status, func.count(), func.sum(func.coalesce(U.agreed_price, U.price))).filter(U.org_id == org_id).group_by(U.status)}
    return {"units": units, "stages": [{"stage": s, **stages.get(s, {"count": 0, "value": 0})} for s in ("new", "contacted", "qualified", "proposal", "negotiation", "won", "lost")],
            "win_rate": round(100 * won / (won + lost)) if won + lost else None, "sources": sources}


# ------------------------------------------------------------------ calendar
@router.get("/calendar")
def calendar(org_id: int, date_from: date, date_to: date, project_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Dated work of all kinds in one list."""
    a = org_access(db, user, org_id)
    if not timedelta(0) <= date_to - date_from <= timedelta(days=400):
        raise HTTPException(422, "Choose a range of up to a year.")
    parts = []

    def add(kind, key, column, title, done):
        r = RESOURCES[key]
        where = scope(a, r)
        if where is None:
            return
        project = r.model.project_id if r.has_project else literal(None)
        parts.append(select(literal(kind), r.model.id, column, cast(title, String), project, done).where(
            where, column >= date_from, column <= date_to, *([r.model.project_id == project_id] if project_id and r.has_project else [literal(False)] if project_id else [])))

    no = literal(False)
    add("task", "tasks", b.Task.due_on, b.Task.title, b.Task.status == "done")
    add("milestone", "milestones", b.Milestone.due_on, b.Milestone.name, b.Milestone.done_on.isnot(None))
    add("audit", "audits", b.Audit.scheduled_on, b.Audit.title, b.Audit.status == "completed")
    add("invoice", "invoices", b.Invoice.due_on, b.Invoice.number, b.Invoice.status != "issued")
    add("delivery", "orders", b.Order.expected_on, b.Order.number, b.Order.status.in_(["received", "cancelled"]))
    add("follow_up", "leads", b.Lead.follow_up_on, b.Lead.title, b.Lead.stage.in_(["won", "lost"]))
    ids = [i for i in a.project_ids("violations.view") if project_id in (None, i)]
    if ids:
        day = func.date(Inspection.scheduled_for) if db.get_bind().dialect.name == "sqlite" else cast(Inspection.scheduled_for, b.Task.due_on.type)
        rows = db.query(Inspection.id, Inspection.scheduled_for, Inspection.title, Inspection.project_id, Inspection.status).filter(
            Inspection.project_id.in_(ids), func.date(Inspection.scheduled_for) >= str(date_from) if db.get_bind().dialect.name == "sqlite" else day >= date_from,
            func.date(Inspection.scheduled_for) <= str(date_to) if db.get_bind().dialect.name == "sqlite" else day <= date_to).limit(500).all()
        extra = [("inspection", i, s.date(), t, p, st != "scheduled") for i, s, t, p, st in rows]
    else:
        extra = []
    rows = list(db.execute(union_all(*parts)).all()) if len(parts) > 1 else list(db.execute(parts[0]).all()) if parts else []
    return [{"kind": k, "id": i, "day": d, "title": t, "project_id": p, "project_name": a.projects[p].project.name if p in a.projects else None, "done": bool(x)}
            for k, i, d, t, p, x in sorted([*rows, *extra], key=lambda r: str(r[2]))][:1500]


# ------------------------------------------------------------------ search
@router.get("/search")
def search(org_id: int, q: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = org_access(db, user, org_id)
    like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    parts = []
    for key in ("customers", "leads", "quotes", "contractors", "vendors", "employees", "tasks", "invoices", "expenses", "orders", "materials", "audits"):
        r = RESOURCES[key]
        where = scope(a, r)
        if where is not None:
            title = getattr(r.model, r.title)
            parts.append(select(literal(key).label("k"), r.model.id.label("i"), cast(title, String).label("t")).where(
                where, or_(*(getattr(r.model, c).ilike(like, escape="\\") for c in r.search))).limit(5).subquery())
    found = [{"kind": "projects", "id": i, "title": m.project.name, "sub": place(m.project.location)} for i, m in a.projects.items()
             if q.lower().strip() in f"{m.project.name} {m.project.project_code} {m.project.location}".lower()][:6]
    if parts:
        rows = db.execute(union_all(*(select(p.c.k, p.c.i, p.c.t) for p in parts))).all()
        found += [{"kind": k, "id": i, "title": t, "sub": RESOURCES[k].one.capitalize()} for k, i, t in rows]
    return found
