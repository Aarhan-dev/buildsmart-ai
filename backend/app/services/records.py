"""
What each kind of business record looks like and who may touch it.

Every record type is described once, as a `Resource`. The routes in `api/business.py` are the same for
all of them, so organisation isolation, project scope, paging and the activity log cannot be forgotten
for one type.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any, Callable, Literal

from fastapi import HTTPException
from pydantic import BaseModel, BeforeValidator, Field, StringConstraints, model_validator
from sqlalchemy import and_, case, func, literal, or_, select, union_all
from sqlalchemy.orm import Session

from backend.app.core.clock import today
from backend.app.core.permissions import OrgAccess, custom_roles, member_permissions, project_people
from backend.app.models import business as b
from backend.app.models.models import Project, User
from backend.app.models.org import OrgMember, Organisation
from backend.app.models.safety import ProjectProfile

ZERO, CENT = Decimal(0), Decimal("0.01")


def money(v) -> Decimal:
    return Decimal(str(v or 0)).quantize(CENT, ROUND_HALF_UP)


# ------------------------------------------------------------------ input
def _blank(v):
    return None if v == "" else v


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Medium = Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=40, pattern=r"^[0-9+()\-. /x]*$")]
Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255, pattern=r"^$|^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Id = Annotated[int | None, BeforeValidator(_blank)]
Day = Annotated[date | None, BeforeValidator(_blank)]
Amount = Annotated[Decimal, Field(ge=0, le=Decimal("999999999999"), decimal_places=2)]
Positive = Annotated[Decimal, Field(gt=0, le=Decimal("999999999999"), decimal_places=2)]
Count = Annotated[Decimal, Field(gt=0, le=Decimal("99999999999"), decimal_places=3)]
Percent = Annotated[Decimal, Field(ge=0, le=100, decimal_places=2)]
Level = Literal["low", "medium", "high", "critical"]


class CustomerIn(BaseModel):
    name: Name
    company: Line = ""
    email: Email = ""
    phone: Phone = ""
    address: Medium = ""
    tax_id: Short = ""
    notes: Long = ""


class LeadIn(BaseModel):
    title: Name
    customer_id: Id = None
    contact_name: Line = ""
    contact_email: Email = ""
    contact_phone: Phone = ""
    source: Short = ""
    stage: Literal["new", "contacted", "qualified", "proposal", "negotiation", "won", "lost"] = "new"
    value: Amount = ZERO
    project_type: Line = ""
    location: Line = ""
    assigned_to: Id = None
    follow_up_on: Day = None
    lost_reason: Line = ""
    notes: Long = ""

    @model_validator(mode="after")
    def reason(self):
        if self.stage == "lost" and not self.lost_reason:
            raise ValueError("Say why the lead was lost.")
        return self


class PriceLine(BaseModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
    quantity: Count = Decimal(1)
    unit: Annotated[str, StringConstraints(max_length=20)] = ""
    rate: Amount = ZERO


class QuoteIn(BaseModel):
    title: Name
    kind: Literal["estimate", "quotation", "proposal"] = "quotation"
    lead_id: Id = None
    customer_id: Id = None
    project_id: Id = None
    lines: list[PriceLine] = Field(min_length=1, max_length=200)
    tax_rate: Percent = ZERO
    valid_until: Day = None
    terms: Long = ""


class ContractorIn(BaseModel):
    name: Name
    contact_name: Line = ""
    email: Email = ""
    phone: Phone = ""
    service: Short = ""
    tax_id: Short = ""
    address: Medium = ""
    status: Literal["active", "inactive"] = "active"
    rating: Annotated[Annotated[int, Field(ge=1, le=5)] | None, BeforeValidator(_blank)] = None
    notes: Long = ""


class UnitIn(BaseModel):
    project_id: int
    building: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""
    floor: int = Field(0, ge=-20, le=300)
    number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    unit_type: Short = ""
    area: Annotated[Decimal, Field(ge=0, le=9999999, decimal_places=2)] = ZERO
    facing: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    parking: Short = ""
    price: Amount = ZERO
    status: Literal["available", "held", "booked", "sold"] = "available"
    customer_id: Id = None
    agreed_price: Annotated[Amount | None, BeforeValidator(_blank)] = None
    booked_on: Day = None
    notes: Long = ""

    @model_validator(mode="after")
    def buyer(self):
        if self.status in ("booked", "sold") and not self.customer_id:
            raise ValueError("Choose the customer who is buying this unit.")
        if self.status == "available":
            self.customer_id = self.agreed_price = self.booked_on = None
        return self


class _Period(BaseModel):
    start_on: Day = None
    end_on: Day = None

    @model_validator(mode="after")
    def order(self):
        if self.start_on and self.end_on and self.end_on < self.start_on:
            raise ValueError("The end date must be after the start date.")
        return self


class ContractIn(_Period):
    contractor_id: int
    project_id: int
    title: Name
    scope: Long = ""
    responsibilities: Long = ""
    value: Amount = ZERO
    payment_terms: Medium = ""
    status: Literal["draft", "active", "completed", "terminated"] = "active"


class VendorIn(BaseModel):
    name: Name
    contact_name: Line = ""
    email: Email = ""
    phone: Phone = ""
    category: Short = ""
    tax_id: Short = ""
    address: Medium = ""
    payment_terms: Medium = ""
    status: Literal["active", "inactive"] = "active"
    notes: Long = ""


class Certification(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    number: Annotated[str, StringConstraints(max_length=60)] = ""
    expires_on: Day = None


class EmployeeIn(BaseModel):
    name: Name
    code: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    email: Email = ""
    phone: Phone = ""
    designation: Short = ""
    department: Short = ""
    contractor_id: Id = None
    daily_rate: Annotated[Amount | None, BeforeValidator(_blank)] = None
    joined_on: Day = None
    status: Literal["active", "on_leave", "inactive"] = "active"
    certifications: list[Certification] = Field([], max_length=40)
    notes: Long = ""


class AssignmentIn(_Period):
    employee_id: int
    project_id: int
    duty: Short = ""
    start_on: date


class AttendanceIn(BaseModel):
    employee_id: int
    project_id: int
    day: date
    status: Literal["present", "half_day", "absent", "leave"]
    hours: Annotated[Annotated[Decimal, Field(ge=0, le=24, decimal_places=1)] | None, BeforeValidator(_blank)] = None
    note: Line = ""

    @model_validator(mode="after")
    def sensible(self):
        if self.day > today():
            raise ValueError("Attendance cannot be recorded for a future day.")
        if self.status in ("absent", "leave"):
            self.hours = None
        elif self.hours is None:
            self.hours = Decimal(8 if self.status == "present" else 4)
        return self


class MilestoneIn(BaseModel):
    project_id: int
    name: Name
    due_on: date
    done_on: Day = None
    shared: bool = False
    notes: Long = ""


class TaskIn(BaseModel):
    project_id: int
    title: Name
    description: Long = ""
    milestone_id: Id = None
    assignee_id: Id = None
    contractor_id: Id = None
    employee_id: Id = None
    work_zone: Line = ""
    priority: Level = "medium"
    status: Literal["todo", "in_progress", "blocked", "submitted", "done"] = "todo"
    progress: int = Field(0, ge=0, le=100)
    weight: int = Field(1, ge=1, le=100)
    start_on: Day = None
    due_on: Day = None
    depends_on: list[int] = Field([], max_length=50)

    @model_validator(mode="after")
    def dates(self):
        if self.start_on and self.due_on and self.due_on < self.start_on:
            raise ValueError("The due date must be after the start date.")
        return self


class SiteReportIn(BaseModel):
    project_id: int
    day: date
    weather: Short = ""
    workers: int = Field(0, ge=0, le=100000)
    work_done: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=8000)]
    issues: Long = ""
    equipment: Long = ""
    plan: Long = ""

    @model_validator(mode="after")
    def past(self):
        if self.day > today():
            raise ValueError("A daily report cannot be written for a future day.")
        return self


class SiteNoteIn(BaseModel):
    project_id: int
    kind: Literal["observation", "issue", "inspection", "instruction", "request"]
    title: Name
    detail: Long = ""
    work_zone: Line = ""
    severity: Level = "medium"
    status: Literal["open", "in_progress", "closed"] = "open"
    assigned_to: Id = None
    due_on: Day = None


class BudgetIn(BaseModel):
    project_id: int
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
    amount: Amount
    notes: Medium = ""


class ExpenseIn(BaseModel):
    project_id: Id = None
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=400)]
    amount: Positive
    tax: Amount = ZERO
    spent_on: date
    due_on: Day = None
    bill_number: Short = ""
    vendor_id: Id = None
    contractor_id: Id = None
    contract_id: Id = None
    order_id: Id = None

    @model_validator(mode="after")
    def tax_part(self):
        if self.tax >= self.amount:
            raise ValueError("The tax must be less than the amount, which includes it.")
        return self


class InvoiceIn(BaseModel):
    project_id: int
    customer_id: int
    milestone_id: Id = None
    quote_id: Id = None
    issued_on: date
    due_on: date
    lines: list[PriceLine] = Field(min_length=1, max_length=200)
    tax_rate: Percent = ZERO
    notes: Long = ""

    @model_validator(mode="after")
    def order(self):
        if self.due_on < self.issued_on:
            raise ValueError("The due date must be on or after the invoice date.")
        return self


class PaymentIn(BaseModel):
    invoice_id: Id = None
    expense_id: Id = None
    amount: Positive
    paid_on: date
    method: Literal["Bank transfer", "UPI", "Card", "Cheque", "Cash", "Other"] = "Bank transfer"
    reference: Line = ""
    notes: Medium = ""

    @model_validator(mode="after")
    def target(self):
        if bool(self.invoice_id) == bool(self.expense_id):
            raise ValueError("A payment belongs to one invoice or one expense.")
        if self.paid_on > today():
            raise ValueError("Record a payment once it has been made.")
        return self


class MaterialIn(BaseModel):
    name: Name
    code: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    category: Short = ""
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)] = "unit"
    reorder_level: Annotated[Decimal, Field(ge=0, decimal_places=3)] = ZERO
    unit_cost: Amount = ZERO


class RequestIn(BaseModel):
    project_id: int
    material_id: int
    quantity: Count
    needed_on: Day = None
    reason: Medium = ""


class OrderLine(BaseModel):
    material_id: int
    quantity: Count
    rate: Amount = ZERO


class OrderIn(BaseModel):
    vendor_id: int
    project_id: Id = None
    lines: list[OrderLine] = Field(min_length=1, max_length=200)
    tax_rate: Percent = ZERO
    expected_on: Day = None
    notes: Long = ""

    @model_validator(mode="after")
    def once(self):
        if len({x.material_id for x in self.lines}) < len(self.lines):
            raise ValueError("Each material can appear once in an order.")
        return self


class AuditIn(BaseModel):
    project_id: Id = None
    contractor_id: Id = None
    kind: Literal["quality", "safety", "financial", "operational", "contractor", "documentation"]
    title: Name
    scope: Long = ""
    scheduled_on: date
    auditor_id: Id = None
    summary: Long = ""


class FindingIn(BaseModel):
    audit_id: int
    title: Name
    detail: Long = ""
    severity: Level = "medium"
    corrective_action: Long = ""
    assigned_to: Id = None
    due_on: Day = None


# ------------------------------------------------------------------ the records
@dataclass
class Resource:
    key: str
    model: Any
    schema: type[BaseModel] | None
    one: str                                     # "customer", for messages and the activity log
    module: str                                  # heading in the activity log
    view: str
    create: str
    edit: str
    delete: str
    search: tuple[str, ...] = ()
    title: str = "name"
    sort: str = "-id"
    directory: bool = False                      # shared by the organisation, not tied to a project
    own: Callable[[OrgAccess], Any] | None = None    # rows a person sees without `view`
    filters: dict[str, Callable] = field(default_factory=dict)
    users: tuple[str, ...] = ()                  # columns holding a user id
    refs: dict[str, str] = field(default_factory=dict)  # column -> record type it points to
    secret: dict[str, str] = field(default_factory=dict)  # column -> permission needed to see it
    export: str | None = None

    @property
    def has_project(self) -> bool:
        return hasattr(self.model, "project_id")


def _ids(a: OrgAccess, model):
    return select(model.id).where(model.org_id == a.org.id, model.user_id == a.user.id).scalar_subquery()


def _mine(a, perm, clause):
    """`clause` for people who hold `perm` somewhere, nothing for the rest."""
    return clause if perm in a.everything() or perm in a.role_perms else None


def paid_on(column, record):
    return (select(func.coalesce(func.sum(b.Payment.amount), 0)).where(column == record.id, b.Payment.voided_at.is_(None)).correlate(record).scalar_subquery())


def _invoice_state(_, __, state):
    i, paid = b.Invoice, paid_on(b.Payment.invoice_id, b.Invoice)
    return {"draft": i.status == "draft", "void": i.status == "void", "paid": and_(i.status == "issued", paid >= i.total),
            "unpaid": and_(i.status == "issued", paid < i.total), "partial": and_(i.status == "issued", paid > 0, paid < i.total),
            "overdue": and_(i.status == "issued", paid < i.total, i.due_on < today())}.get(state, i.id < 0)


def _expense_state(_, __, state):
    e, paid = b.Expense, paid_on(b.Payment.expense_id, b.Expense)
    return {"submitted": e.status == "submitted", "rejected": e.status == "rejected", "approved": e.status == "approved",
            "paid": and_(e.status == "approved", paid >= e.amount), "unpaid": and_(e.status == "approved", paid < e.amount),
            "overdue": and_(e.status == "approved", paid < e.amount, e.due_on < today())}.get(state, e.id < 0)


def _task_state(_, a, state):
    t = b.Task
    return {"open": t.status != "done", "overdue": and_(t.status != "done", t.due_on < today()), "unassigned": and_(
        t.status != "done", t.assignee_id.is_(None), t.contractor_id.is_(None), t.employee_id.is_(None)),
        "mine": own_tasks(a), "week": and_(t.status != "done", t.due_on >= today(), t.due_on < today() + timedelta(days=7))}.get(state, t.id < 0)


def own_tasks(a: OrgAccess):
    return or_(b.Task.assignee_id == a.user.id, b.Task.contractor_id.in_(_ids(a, b.Contractor)), b.Task.employee_id.in_(_ids(a, b.Employee)))


def _own_notes(a: OrgAccess):
    n = b.SiteNote
    addressed = or_(n.created_by == a.user.id, n.assigned_to == a.user.id)
    if a.role == "customer":
        return addressed
    return or_(addressed, and_(n.kind == "instruction", n.assigned_to.is_(None), n.project_id.in_(a.project_ids("site.own"))))


def _own_invoices(a: OrgAccess):
    return and_(b.Invoice.customer_id.in_(_ids(a, b.Customer)), b.Invoice.status == "issued")


def _own_expenses(a: OrgAccess):
    return b.Expense.contractor_id.in_(_ids(a, b.Contractor))


def _own_payments(a: OrgAccess):
    live = b.Payment.voided_at.is_(None)
    return and_(live, or_(b.Payment.invoice_id.in_(select(b.Invoice.id).where(b.Invoice.org_id == a.org.id, _own_invoices(a))),
                          b.Payment.expense_id.in_(select(b.Expense.id).where(b.Expense.org_id == a.org.id, _own_expenses(a)))))


CONTACT = ("name", "email", "phone", "tax_id")
RESOURCES: dict[str, Resource] = {r.key: r for r in [
    Resource("customers", b.Customer, CustomerIn, "customer", "Customers", "customers.view", "customers.create", "customers.edit", "customers.delete",
             search=("company", *CONTACT), sort="name", directory=True, filters={"archived": lambda q, a, v: b.Customer.archived_at.isnot(None) if v == "1" else b.Customer.archived_at.is_(None)}),
    Resource("leads", b.Lead, LeadIn, "lead", "Sales", "sales.view", "sales.create", "sales.edit", "sales.delete", search=("title", "contact_name", "contact_email", "contact_phone", "location"),
             title="title", directory=True, users=("assigned_to", "created_by"), refs={"customer_id": "customers", "project_id": "projects"}, export="sales.export",
             filters={"state": lambda q, a, v: {"open": b.Lead.stage.notin_(["won", "lost"]), "follow_up": and_(b.Lead.stage.notin_(["won", "lost"]), b.Lead.follow_up_on <= today()),
                                                "mine": b.Lead.assigned_to == a.user.id}.get(v, b.Lead.id < 0)}),
    Resource("quotes", b.Quote, QuoteIn, "quotation", "Sales", "sales.view", "sales.create", "sales.edit", "sales.delete", search=("number", "title"), title="number", directory=True,
             users=("created_by",), refs={"lead_id": "leads", "customer_id": "customers", "project_id": "projects"}, export="sales.export"),
    Resource("units", b.Unit, UnitIn, "unit", "Sales", "sales.view", "sales.edit", "sales.edit", "sales.delete", search=("number", "building", "unit_type"), title="number", sort="building,floor,number",
             refs={"project_id": "projects", "customer_id": "customers"}, export="sales.export", own=lambda a: _mine(a, "portal.view", b.Unit.customer_id.in_(_ids(a, b.Customer)))),
    Resource("contractors", b.Contractor, ContractorIn, "contractor", "Contractors", "contractors.view", "contractors.create", "contractors.edit", "contractors.delete",
             search=("contact_name", "service", *CONTACT), sort="name", directory=True, own=lambda a: _mine(a, "finance.own", b.Contractor.user_id == a.user.id),
             secret={"rating": "contractors.view", "notes": "contractors.view"}),
    Resource("contracts", b.Contract, ContractIn, "contract", "Contractors", "contractors.view", "contractors.create", "contractors.edit", "contractors.delete",
             search=("title", "scope"), title="title", refs={"contractor_id": "contractors", "project_id": "projects"},
             own=lambda a: _mine(a, "finance.own", and_(b.Contract.contractor_id.in_(_ids(a, b.Contractor)), b.Contract.status != "draft"))),
    Resource("vendors", b.Vendor, VendorIn, "vendor", "Procurement", "procurement.view", "procurement.create", "procurement.create", "procurement.delete",
             search=("contact_name", "category", *CONTACT), sort="name", directory=True),
    Resource("employees", b.Employee, EmployeeIn, "employee", "Workforce", "workforce.view", "workforce.create", "workforce.edit", "workforce.delete",
             search=("name", "code", "email", "phone", "designation", "department"), sort="name", directory=True, refs={"contractor_id": "contractors"},
             own=lambda a: _mine(a, "workforce.own", b.Employee.user_id == a.user.id), secret={"daily_rate": "workforce.edit", "notes": "workforce.view"}),
    Resource("assignments", b.Assignment, AssignmentIn, "assignment", "Workforce", "workforce.view", "workforce.edit", "workforce.edit", "workforce.edit", title="duty", sort="-start_on",
             refs={"employee_id": "employees", "project_id": "projects"}, own=lambda a: _mine(a, "workforce.own", b.Assignment.employee_id.in_(_ids(a, b.Employee))),
             filters={"state": lambda q, a, v: and_(b.Assignment.start_on <= today(), or_(b.Assignment.end_on.is_(None), b.Assignment.end_on >= today()))}),
    Resource("attendance", b.Attendance, AttendanceIn, "attendance", "Workforce", "workforce.view", "attendance.manage", "attendance.manage", "attendance.manage", title="status", sort="-day",
             users=("recorded_by",), refs={"employee_id": "employees", "project_id": "projects"},
             own=lambda a: _mine(a, "workforce.own", b.Attendance.employee_id.in_(_ids(a, b.Employee)))),
    Resource("milestones", b.Milestone, MilestoneIn, "milestone", "Tasks", "tasks.view", "tasks.edit", "tasks.edit", "tasks.delete", search=("name",), sort="due_on",
             refs={"project_id": "projects"}, own=lambda a: and_(b.Milestone.shared.is_(True), b.Milestone.project_id.in_(a.project_ids("portal.view")))),
    Resource("tasks", b.Task, TaskIn, "task", "Tasks", "tasks.view", "tasks.create", "tasks.edit", "tasks.delete", search=("title", "description", "work_zone"), title="title", sort="due_on",
             users=("assignee_id", "created_by"), refs={"project_id": "projects", "milestone_id": "milestones", "contractor_id": "contractors", "employee_id": "employees"},
             own=lambda a: _mine(a, "tasks.own", own_tasks(a)), filters={"state": _task_state}),
    Resource("site-reports", b.SiteReport, SiteReportIn, "daily report", "Site", "site.view", "site.create", "site.edit", "site.edit", search=("work_done", "issues", "plan"), title="day",
             sort="-day", users=("created_by",), refs={"project_id": "projects"}),
    Resource("site-notes", b.SiteNote, SiteNoteIn, "site note", "Site", "site.view", "site.create", "site.edit", "site.edit", search=("title", "detail", "work_zone"), title="title",
             users=("assigned_to", "created_by"), refs={"project_id": "projects"}, own=lambda a: _mine(a, "site.own", _own_notes(a))),
    Resource("budgets", b.Budget, BudgetIn, "budget", "Finance", "finance.view", "budget.manage", "budget.manage", "budget.manage", search=("category",), title="category", sort="category",
             refs={"project_id": "projects"}, export="finance.export"),
    Resource("expenses", b.Expense, ExpenseIn, "expense", "Finance", "finance.view", "finance.create", "finance.edit", "finance.delete", search=("description", "bill_number", "category"),
             title="description", sort="-spent_on", users=("decided_by", "created_by"), export="finance.export", filters={"state": _expense_state},
             refs={"project_id": "projects", "vendor_id": "vendors", "contractor_id": "contractors", "contract_id": "contracts", "order_id": "orders"},
             own=lambda a: _mine(a, "finance.own", and_(_own_expenses(a), b.Expense.status != "rejected"))),
    Resource("invoices", b.Invoice, InvoiceIn, "invoice", "Finance", "finance.view", "finance.create", "finance.edit", "finance.delete", search=("number", "notes"), title="number",
             sort="-issued_on", users=("created_by",), export="finance.export", filters={"state": _invoice_state},
             refs={"project_id": "projects", "customer_id": "customers", "milestone_id": "milestones", "quote_id": "quotes"}, own=lambda a: _mine(a, "portal.view", _own_invoices(a))),
    Resource("payments", b.Payment, PaymentIn, "payment", "Finance", "finance.view", "payments.manage", "payments.manage", "payments.manage", search=("receipt_number", "reference", "notes"),
             title="receipt_number", sort="-paid_on", users=("created_by",), export="finance.export", refs={"project_id": "projects", "invoice_id": "invoices", "expense_id": "expenses"},
             own=lambda a: _own_payments(a) if {"finance.own", "portal.view"} & (a.everything() | a.role_perms) else None),
    Resource("materials", b.Material, MaterialIn, "material", "Procurement", "procurement.view", "procurement.create", "procurement.create", "procurement.delete",
             search=("name", "code", "category"), sort="name", directory=True,
             filters={"archived": lambda q, a, v: b.Material.archived_at.isnot(None) if v == "1" else b.Material.archived_at.is_(None),
                      "state": lambda q, a, v: and_(b.Material.reorder_level > 0, select(func.coalesce(func.sum(b.StockMove.quantity), 0)).where(
                          b.StockMove.material_id == b.Material.id).correlate(b.Material).scalar_subquery() <= b.Material.reorder_level)}),
    Resource("stock-moves", b.StockMove, None, "stock movement", "Procurement", "procurement.view", "procurement.stock", "procurement.stock", "procurement.stock", search=("note",), title="kind",
             users=("created_by",), refs={"material_id": "materials", "project_id": "projects", "order_id": "orders"}),
    Resource("material-requests", b.MaterialRequest, RequestIn, "material request", "Procurement", "procurement.view", "procurement.request", "procurement.request", "procurement.delete",
             search=("reason",), title="reason", users=("decided_by", "created_by"), refs={"project_id": "projects", "material_id": "materials", "order_id": "orders"}),
    Resource("orders", b.Order, OrderIn, "purchase order", "Procurement", "procurement.view", "procurement.create", "procurement.create", "procurement.delete", search=("number", "notes"),
             title="number", users=("approved_by", "created_by"), refs={"vendor_id": "vendors", "project_id": "projects"}),
    Resource("audits", b.Audit, AuditIn, "audit", "Audits", "audits.view", "audits.create", "audits.perform", "audits.delete", search=("title", "scope", "summary"), title="title",
             sort="-scheduled_on", users=("auditor_id", "created_by"), refs={"project_id": "projects", "contractor_id": "contractors"}),
    Resource("findings", b.Finding, FindingIn, "finding", "Audits", "audits.view", "audits.perform", "audits.perform", "audits.delete", search=("title", "detail", "corrective_action"),
             title="title", users=("assigned_to", "fixed_by", "verified_by", "created_by"), refs={"audit_id": "audits", "project_id": "projects"}, own=lambda a: b.Finding.assigned_to == a.user.id),
]}

PROTECTED = {"org_id", "created_by", "recorded_by", "user_id"}


# ------------------------------------------------------------------ scope
def scope(a: OrgAccess, r: Resource):
    """The rows of one type this person may read. Empty for people without any right to it."""
    allowed = []
    if r.directory:
        if a.can_somewhere(r.view):
            allowed.append(literal(True))
    elif r.has_project:
        ids = a.project_ids(r.view)
        if ids:
            allowed.append(r.model.project_id.in_(ids))
        if a.can(r.view):
            allowed.append(r.model.project_id.is_(None))
    if r.own:
        clause = r.own(a)
        if clause is not None:
            allowed.append(clause)
    return and_(r.model.org_id == a.org.id, or_(*allowed)) if allowed else None


def may(a: OrgAccess, r: Resource, perm: str, row=None, project_id: int | None = None) -> bool:
    if r.directory:
        return a.can_somewhere(perm)
    return a.can(perm, row.project_id if row is not None else project_id)


def fetch(db: Session, a: OrgAccess, r: Resource, row_id: int, *, lock: bool = False):
    where = scope(a, r)
    q = db.query(r.model).filter(r.model.id == row_id, where) if where is not None else None
    row = (q.with_for_update(of=r.model).populate_existing() if lock else q).first() if q is not None else None
    if not row:
        raise HTTPException(404, f"This {r.one} was not found.")
    return row


def check_refs(db: Session, a: OrgAccess, r: Resource, data: dict) -> None:
    """Everything a record points to must belong to the same organisation, and to a project the person can use."""
    for column, kind in r.refs.items():
        value = data.get(column)
        if value is None:
            continue
        if kind == "projects":
            if value not in a.projects:
                raise HTTPException(422, "Choose one of your projects.")
            continue
        target = RESOURCES[kind]
        found = db.query(target.model).filter(target.model.id == value, target.model.org_id == a.org.id).first()
        if not found:
            raise HTTPException(422, f"Choose a {target.one} from the list.")
        theirs = getattr(found, "project_id", None)
        if theirs and data.get("project_id") and theirs != data["project_id"] and kind != "leads":
            raise HTTPException(422, f"That {target.one} belongs to another project.")
    for column in r.users:
        value = data.get(column)
        if value is not None and not db.query(OrgMember.id).filter(OrgMember.org_id == a.org.id, OrgMember.user_id == value, OrgMember.status == "active").first():
            raise HTTPException(422, "Choose an active member of this organisation.")
        if value is not None and (r.key, column) in RESPONSIBLE and not (RESPONSIBLE[r.key, column] & _may_do(db, a, value, data.get("project_id"))):
            raise HTTPException(422, f"This person's role cannot open {r.key.replace('-', ' ')}{' on this project' if data.get('project_id') else ''}. Choose someone else or change their role.")


# Who can be made responsible: one of these permissions is needed, or the person could not open the record.
RESPONSIBLE = {("tasks", "assignee_id"): {"tasks.own", "tasks.view"}, ("site-notes", "assigned_to"): {"site.own", "site.view"}, ("findings", "assigned_to"): {"audits.view"},
               ("audits", "auditor_id"): {"audits.perform"}, ("leads", "assigned_to"): {"sales.view"}}


def _may_do(db: Session, a: OrgAccess, user_id: int, project_id: int | None) -> set[str]:
    if project_id:
        return project_people(db, project_id).get(user_id, ("", set()))[1]
    m = db.query(OrgMember).filter(OrgMember.org_id == a.org.id, OrgMember.user_id == user_id).one()
    return member_permissions(m, custom_roles(db, [a.org.id]))


# ------------------------------------------------------------------ output
def plain(v):
    return float(v) if isinstance(v, Decimal) else v


def price(lines: list[PriceLine], rate: Decimal) -> dict:
    out = [{"description": x.description, "quantity": float(x.quantity), "unit": x.unit, "rate": float(x.rate), "amount": float(money(x.quantity * x.rate))} for x in lines]
    subtotal = sum((money(x["amount"]) for x in out), ZERO)
    tax = money(subtotal * rate / 100)
    return {"lines": out, "subtotal": subtotal, "tax": tax, "total": subtotal + tax}


def next_number(db: Session, a: OrgAccess, prefix: str) -> str:
    """Numbers run on without gaps or repeats: the organisation's row is locked while one is taken."""
    org = db.query(Organisation).filter(Organisation.id == a.org.id).with_for_update().populate_existing().one()
    counters = dict(org.counters or {})
    counters[prefix] = counters.get(prefix, 0) + 1
    org.counters = counters
    return f"{prefix}-{counters[prefix]:04d}"


def label_of(r: Resource):
    return getattr(r.model, r.title)


def names(db: Session, wanted: dict[str, set[int]]) -> dict[tuple[str, int], str]:
    """(type, id) -> name, all types in one query."""
    parts = []
    for kind, ids in wanted.items():
        ids = {i for i in ids if i}
        if not ids:
            continue
        if kind == "users":
            parts.append(select(literal(kind), User.id, User.full_name).where(User.id.in_(ids)))
        elif kind == "projects":
            parts.append(select(literal(kind), Project.id, Project.name).where(Project.id.in_(ids)))
        elif kind == "material units":
            parts.append(select(literal(kind), b.Material.id, b.Material.unit).where(b.Material.id.in_(ids)))
        else:
            r = RESOURCES[kind]
            parts.append(select(literal(kind), r.model.id, label_of(r)).where(r.model.id.in_(ids)))
    if not parts:
        return {}
    rows = db.execute(union_all(*parts) if len(parts) > 1 else parts[0]).all()
    return {(k, i): n for k, i, n in rows}


def _sums(db: Session, column, ids) -> dict[int, Decimal]:
    return dict(db.query(column, func.sum(b.Payment.amount)).filter(column.in_(ids), b.Payment.voided_at.is_(None)).group_by(column).all()) if ids else {}


def invoice_state(i: b.Invoice, paid: Decimal) -> str:
    if i.status != "issued":
        return i.status
    if paid >= i.total:
        return "paid"
    return "overdue" if i.due_on < today() else "partial" if paid else "unpaid"


def serialize(db: Session, a: OrgAccess, r: Resource, rows: list) -> list[dict]:
    wanted = defaultdict(set)
    for column, kind in [*r.refs.items(), *((c, "users") for c in r.users)]:
        wanted[kind].update(getattr(row, column) for row in rows)
    if r.key == "orders":
        wanted["materials"].update(x["material_id"] for row in rows for x in row.lines or [])
    if "material_id" in r.refs or r.key == "orders":
        wanted["material units"] = wanted["materials"]
    label = names(db, wanted)
    everything = a.everything() | a.role_perms
    hidden = {c for c, perm in r.secret.items() if perm not in everything}
    columns = [c.key for c in r.model.__table__.columns if c.key != "org_id" and c.key not in hidden]
    out = []
    for row in rows:
        d = {c: plain(getattr(row, c)) for c in columns}
        for column, kind in r.refs.items():
            d[column.removesuffix("_id") + "_name"] = label.get((kind, getattr(row, column)))
        for column in r.users:
            d[column.removesuffix("_id") + "_name"] = label.get(("users", getattr(row, column)))
        d["can_edit"] = may(a, r, r.edit, row)
        d["can_delete"] = may(a, r, r.delete, row)
        out.append(d)
    ids = [row.id for row in rows]
    if r.key == "invoices":
        paid = _sums(db, b.Payment.invoice_id, ids)
        for d, row in zip(out, rows):
            got = money(paid.get(row.id))
            d |= {"paid": float(got), "balance": float(row.total - got) if row.status == "issued" else 0, "state": invoice_state(row, got)}
    elif r.key == "expenses":
        paid = _sums(db, b.Payment.expense_id, ids)
        for d, row in zip(out, rows):
            got = money(paid.get(row.id))
            due = row.status == "approved" and got < row.amount
            d |= {"paid": float(got), "balance": float(row.amount - got) if row.status == "approved" else 0,
                  "state": ("overdue" if row.due_on and row.due_on < today() else "partial" if got else "approved") if due else "paid" if row.status == "approved" else row.status}
    elif r.key == "materials":
        places = defaultdict(dict)
        if ids:
            visible = a.project_ids("procurement.view")
            for m, p, n in db.query(b.StockMove.material_id, b.StockMove.project_id, func.sum(b.StockMove.quantity)).filter(
                    b.StockMove.material_id.in_(ids)).group_by(b.StockMove.material_id, b.StockMove.project_id):
                places[m][p] = float(n)
            for d in out:
                here = places[d["id"]]
                d["stock"] = round(sum(here.values()), 3)
                d["places"] = [{"project_id": p, "name": a.projects[p].project.name if p else "Central store", "quantity": n} for p, n in here.items() if n and (p is None or p in visible)]
                d["low"] = bool(d["reorder_level"] and d["stock"] <= d["reorder_level"])
                d["value"] = round(d["stock"] * d["unit_cost"], 2)
    elif r.key == "orders":
        for d in out:
            d["lines"] = [x | {"material_name": label.get(("materials", x["material_id"]), ""), "unit": label.get(("material units", x["material_id"]), "")} for x in d["lines"] or []]
            d["late"] = d["status"] in ("approved", "ordered", "part_received") and bool(d["expected_on"]) and d["expected_on"] < today()
    elif "material_id" in r.refs:
        for d in out:
            d["unit"] = label.get(("material units", d["material_id"]), "")
    elif r.key == "tasks":
        needed = {i for row in rows for i in row.depends_on or []}
        before = {t.id: t for t in db.query(b.Task).filter(b.Task.id.in_(needed))} if needed else {}
        mine = mine_of(db, a) if rows else (set(), set())
        for d, row in zip(out, rows):
            d["overdue"] = row.status != "done" and bool(row.due_on) and row.due_on < today()
            d["waiting_for"] = [{"id": i, "title": before[i].title} for i in row.depends_on or [] if i in before and before[i].status != "done"]
            d["mine"] = row.assignee_id == a.user.id or row.contractor_id in mine[0] or row.employee_id in mine[1]
    elif r.key == "milestones":
        counts = dict((m, (n, done)) for m, n, done in db.query(b.Task.milestone_id, func.count(), func.sum(case((b.Task.status == "done", 1), else_=0))).filter(
            b.Task.milestone_id.in_(ids)).group_by(b.Task.milestone_id)) if ids else {}
        for d, row in zip(out, rows):
            n, done = counts.get(row.id, (0, 0))
            d |= {"tasks": n, "tasks_done": int(done or 0), "state": "done" if row.done_on else "overdue" if row.due_on < today() else "upcoming"}
    elif r.key == "employees":
        where = {}
        if ids:
            for e, p in db.query(b.Assignment.employee_id, b.Assignment.project_id).filter(b.Assignment.employee_id.in_(ids), b.Assignment.start_on <= today(),
                                                                                          or_(b.Assignment.end_on.is_(None), b.Assignment.end_on >= today())):
                if p in a.projects:
                    where.setdefault(e, []).append({"project_id": p, "name": a.projects[p].project.name})
        soon = today() + timedelta(days=30)
        for d in out:
            d["projects"] = where.get(d["id"], [])
            days = [date.fromisoformat(c["expires_on"]) for c in d["certifications"] or [] if c.get("expires_on")]
            d["certificates"] = "expired" if any(x < today() for x in days) else "expiring" if any(x <= soon for x in days) else "valid" if d["certifications"] else "none"
    elif r.key == "audits":
        counts = defaultdict(lambda: [0, 0])
        if ids:
            for i, s, n in db.query(b.Finding.audit_id, b.Finding.status, func.count()).filter(b.Finding.audit_id.in_(ids)).group_by(b.Finding.audit_id, b.Finding.status):
                counts[i][0] += n
                counts[i][1] += n if s != "verified" else 0
        for d in out:
            d["findings"], d["open_findings"] = counts[d["id"]]
            d["overdue"] = d["status"] == "scheduled" and d["scheduled_on"] < today()
    elif r.key == "findings":
        for d in out:
            d["overdue"] = d["status"] == "open" and bool(d["due_on"]) and d["due_on"] < today()
    return out


def mine_of(db: Session, a: OrgAccess) -> tuple[set[int], set[int]]:
    """The contractor and employee records connected to this sign-in."""
    if not {"tasks.own", "finance.own", "workforce.own"} & (a.everything() | a.role_perms):
        return set(), set()
    rows = db.execute(union_all(select(literal("c"), b.Contractor.id).where(b.Contractor.org_id == a.org.id, b.Contractor.user_id == a.user.id),
                                select(literal("e"), b.Employee.id).where(b.Employee.org_id == a.org.id, b.Employee.user_id == a.user.id))).all()
    return {i for k, i in rows if k == "c"}, {i for k, i in rows if k == "e"}


# ------------------------------------------------------------------ progress
def update_progress(db: Session, project_id: int) -> None:
    """A project's progress is its tasks' progress, weighted. Without tasks it stays as it was."""
    db.flush()
    weight, done = db.query(func.sum(b.Task.weight), func.sum(b.Task.weight * b.Task.progress)).filter(b.Task.project_id == project_id).one()
    if weight:
        db.query(Project).filter(Project.id == project_id).update({"actual_progress": float(done) / float(weight)})


def check_dependencies(db: Session, project_id: int, task_id: int | None, wanted: list[int]) -> list[int]:
    wanted = sorted(set(wanted))
    if not wanted:
        return []
    graph = {i: set(d or []) for i, d in db.query(b.Task.id, b.Task.depends_on).filter(b.Task.project_id == project_id)}
    if set(wanted) - set(graph):
        raise HTTPException(422, "A task can only wait for tasks of the same project.")
    stack, seen = list(wanted), set()
    while stack:
        i = stack.pop()
        if i == task_id:
            raise HTTPException(422, "These tasks would wait for each other. Remove one of the dependencies.")
        if i not in seen:
            seen.add(i)
            stack += graph.get(i, ())
    return wanted


def unfinished(db: Session, t: b.Task) -> list[str]:
    return [n for n, in db.query(b.Task.title).filter(b.Task.id.in_(t.depends_on), b.Task.status != "done")] if t.depends_on else []


def stock_at(db: Session, material_id: int, project_id: int | None) -> Decimal:
    here = b.StockMove.project_id.is_(None) if project_id is None else b.StockMove.project_id == project_id
    return db.query(func.coalesce(func.sum(b.StockMove.quantity), 0)).filter(b.StockMove.material_id == material_id, here).scalar() or ZERO
