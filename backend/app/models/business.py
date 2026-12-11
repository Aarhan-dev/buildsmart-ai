"""
Construction management records. All of them belong to an organisation, most of them to a project.

Balances, stock and progress are never stored as typed-in figures: they are worked out from payments,
stock movements and tasks, so they cannot drift apart.
"""
from datetime import datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint

from sqlalchemy.orm import declarative_base

from backend.app.core.database import Base as AppBase

# Same database, separate class names: earlier versions left unused classes called Task, Vendor and so on.
Base = declarative_base(metadata=AppBase.metadata)

Money = Numeric(14, 2)
Quantity = Numeric(14, 3)


def ref(table, **kw):
    return Column(Integer, ForeignKey(f"{table}.id"), nullable=True, index=True, **kw)


def text(n=200):
    return Column(String(n), nullable=False, default="")


class Record:
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


def org():
    return Column(Integer, ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True)


# ------------------------------------------------------------------ customers and sales
class Customer(Record, Base):
    __tablename__ = "biz_customers"
    org_id = org()
    name = Column(String(200), nullable=False)
    company = text()
    email = text(255)
    phone = text(40)
    address = text(400)
    tax_id = text(60)
    notes = Column(Text, nullable=False, default="")
    user_id = ref("users")             # the client's own sign-in, if invited
    archived_at = Column(DateTime, nullable=True)


class Lead(Record, Base):
    __tablename__ = "biz_leads"
    org_id = org()
    title = Column(String(200), nullable=False)
    customer_id = ref("biz_customers")
    contact_name = text()
    contact_email = text(255)
    contact_phone = text(40)
    source = text(60)
    stage = Column(String(20), nullable=False, default="new")  # new, contacted, qualified, proposal, negotiation, won, lost
    value = Column(Money, nullable=False, default=0)
    project_type = text(100)
    location = text()
    assigned_to = ref("users")
    follow_up_on = Column(Date, nullable=True)
    lost_reason = text(300)
    closed_at = Column(DateTime, nullable=True)
    project_id = ref("projects")       # set when the won lead becomes a project
    notes = Column(Text, nullable=False, default="")
    created_by = ref("users")


class Quote(Record, Base):
    __tablename__ = "biz_quotes"
    __table_args__ = (UniqueConstraint("org_id", "number"),)
    org_id = org()
    number = Column(String(40), nullable=False)
    kind = Column(String(20), nullable=False, default="quotation")  # estimate, quotation, proposal
    title = Column(String(200), nullable=False)
    lead_id = ref("biz_leads")
    customer_id = ref("biz_customers")
    project_id = ref("projects")
    status = Column(String(20), nullable=False, default="draft")    # draft, sent, accepted, rejected
    lines = Column(JSON, nullable=False, default=list)              # [{description, quantity, unit, rate}]
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    subtotal = Column(Money, nullable=False, default=0)
    tax = Column(Money, nullable=False, default=0)
    total = Column(Money, nullable=False, default=0)
    issued_on = Column(Date, nullable=True)
    valid_until = Column(Date, nullable=True)
    terms = Column(Text, nullable=False, default="")
    created_by = ref("users")


class Unit(Record, Base):
    """A flat, shop or house in a project that is sold to a customer."""
    __tablename__ = "biz_units"
    __table_args__ = (UniqueConstraint("project_id", "building", "number"),)
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    building = text(80)
    floor = Column(Integer, nullable=False, default=0)
    number = Column(String(40), nullable=False)
    unit_type = text(60)
    area = Column(Numeric(10, 2), nullable=False, default=0)
    facing = text(40)
    parking = text(80)
    price = Column(Money, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="available")  # available, held, booked, sold
    customer_id = ref("biz_customers")
    agreed_price = Column(Money, nullable=True)
    booked_on = Column(Date, nullable=True)
    notes = Column(Text, nullable=False, default="")


# ------------------------------------------------------------------ contractors, vendors, people
class Contractor(Record, Base):
    __tablename__ = "biz_contractors"
    org_id = org()
    name = Column(String(200), nullable=False)
    contact_name = text()
    email = text(255)
    phone = text(40)
    service = text(100)
    tax_id = text(60)
    address = text(400)
    status = Column(String(20), nullable=False, default="active")   # active, inactive
    rating = Column(Integer, nullable=True)                         # 1 to 5, given by a manager
    notes = Column(Text, nullable=False, default="")
    user_id = ref("users")


class Contract(Record, Base):
    __tablename__ = "biz_contracts"
    org_id = org()
    contractor_id = Column(Integer, ForeignKey("biz_contractors.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    scope = Column(Text, nullable=False, default="")
    responsibilities = Column(Text, nullable=False, default="")
    value = Column(Money, nullable=False, default=0)
    start_on = Column(Date, nullable=True)
    end_on = Column(Date, nullable=True)
    payment_terms = text(400)
    status = Column(String(20), nullable=False, default="active")   # draft, active, completed, terminated


class Vendor(Record, Base):
    __tablename__ = "biz_vendors"
    org_id = org()
    name = Column(String(200), nullable=False)
    contact_name = text()
    email = text(255)
    phone = text(40)
    category = text(100)
    tax_id = text(60)
    address = text(400)
    payment_terms = text(400)
    status = Column(String(20), nullable=False, default="active")
    notes = Column(Text, nullable=False, default="")


class Employee(Record, Base):
    __tablename__ = "biz_employees"
    org_id = org()
    name = Column(String(200), nullable=False)
    code = text(40)
    email = text(255)
    phone = text(40)
    designation = text(120)
    department = text(120)
    contractor_id = ref("biz_contractors")                          # empty: directly employed
    daily_rate = Column(Money, nullable=True)
    joined_on = Column(Date, nullable=True)
    status = Column(String(20), nullable=False, default="active")   # active, on_leave, inactive
    certifications = Column(JSON, nullable=False, default=list)     # [{name, number, expires_on}]
    notes = Column(Text, nullable=False, default="")
    user_id = ref("users")


class Assignment(Record, Base):
    """Who works on which project, and when."""
    __tablename__ = "biz_assignments"
    org_id = org()
    employee_id = Column(Integer, ForeignKey("biz_employees.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    duty = text(120)
    start_on = Column(Date, nullable=False)
    end_on = Column(Date, nullable=True)


class Attendance(Record, Base):
    __tablename__ = "biz_attendance"
    __table_args__ = (UniqueConstraint("employee_id", "project_id", "day"),)
    org_id = org()
    employee_id = Column(Integer, ForeignKey("biz_employees.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    day = Column(Date, nullable=False, index=True)
    status = Column(String(20), nullable=False)                     # present, half_day, absent, leave
    hours = Column(Numeric(4, 1), nullable=True)
    note = text(300)
    recorded_by = ref("users")


# ------------------------------------------------------------------ planning
class Milestone(Record, Base):
    __tablename__ = "biz_milestones"
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    due_on = Column(Date, nullable=False)
    done_on = Column(Date, nullable=True)
    shared = Column(Boolean, nullable=False, default=False)         # visible to the client
    notes = Column(Text, nullable=False, default="")


class Task(Record, Base):
    __tablename__ = "biz_tasks"
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False, default="")
    milestone_id = ref("biz_milestones")
    assignee_id = ref("users")
    contractor_id = ref("biz_contractors")
    employee_id = ref("biz_employees")
    work_zone = text(120)
    priority = Column(String(10), nullable=False, default="medium")
    status = Column(String(20), nullable=False, default="todo")     # todo, in_progress, blocked, submitted, done
    progress = Column(Integer, nullable=False, default=0)
    weight = Column(Integer, nullable=False, default=1)             # share of the project's progress
    start_on = Column(Date, nullable=True)
    due_on = Column(Date, nullable=True)
    done_at = Column(DateTime, nullable=True)
    depends_on = Column(JSON, nullable=False, default=list)         # task ids that must be done first
    created_by = ref("users")


class SiteReport(Record, Base):
    __tablename__ = "biz_site_reports"
    __table_args__ = (UniqueConstraint("project_id", "day", "created_by"),)
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    day = Column(Date, nullable=False)
    weather = text(80)
    workers = Column(Integer, nullable=False, default=0)
    work_done = Column(Text, nullable=False)
    issues = Column(Text, nullable=False, default="")
    equipment = Column(Text, nullable=False, default="")
    plan = Column(Text, nullable=False, default="")                 # next day
    created_by = ref("users")


class SiteNote(Record, Base):
    """Observations, issues, inspection requests, instructions and requests from contractors or clients."""
    __tablename__ = "biz_site_notes"
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    kind = Column(String(20), nullable=False)                       # observation, issue, inspection, instruction, request
    title = Column(String(200), nullable=False)
    detail = Column(Text, nullable=False, default="")
    work_zone = text(120)
    severity = Column(String(10), nullable=False, default="medium")
    status = Column(String(20), nullable=False, default="open")     # open, in_progress, closed
    assigned_to = ref("users")
    due_on = Column(Date, nullable=True)
    created_by = ref("users")


# ------------------------------------------------------------------ money
class Budget(Record, Base):
    __tablename__ = "biz_budgets"
    __table_args__ = (UniqueConstraint("project_id", "category"),)
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    category = Column(String(60), nullable=False)
    amount = Column(Money, nullable=False)
    notes = text(400)


class Expense(Record, Base):
    __tablename__ = "biz_expenses"
    __table_args__ = (Index("ix_biz_expense_project_status", "project_id", "status"),)
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)  # empty: company overhead
    category = Column(String(60), nullable=False)
    description = Column(String(400), nullable=False)
    amount = Column(Money, nullable=False)                          # including tax
    tax = Column(Money, nullable=False, default=0)
    spent_on = Column(Date, nullable=False)
    due_on = Column(Date, nullable=True)
    bill_number = text(60)
    vendor_id = ref("biz_vendors")
    contractor_id = ref("biz_contractors")
    contract_id = ref("biz_contracts")
    order_id = ref("biz_orders")
    status = Column(String(20), nullable=False, default="submitted")  # submitted, approved, rejected
    decided_by = ref("users")
    decided_at = Column(DateTime, nullable=True)
    decision_note = text(400)
    created_by = ref("users")


class Invoice(Record, Base):
    __tablename__ = "biz_invoices"
    __table_args__ = (UniqueConstraint("org_id", "number"),)
    org_id = org()
    number = Column(String(40), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("biz_customers.id"), nullable=False, index=True)
    milestone_id = ref("biz_milestones")
    quote_id = ref("biz_quotes")
    issued_on = Column(Date, nullable=False)
    due_on = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="draft")    # draft, issued, void
    lines = Column(JSON, nullable=False, default=list)
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    subtotal = Column(Money, nullable=False, default=0)
    tax = Column(Money, nullable=False, default=0)
    total = Column(Money, nullable=False, default=0)
    notes = Column(Text, nullable=False, default="")
    created_by = ref("users")


class Payment(Record, Base):
    """A record that money moved outside this app. Nothing here transfers money."""
    __tablename__ = "biz_payments"
    org_id = org()
    direction = Column(String(3), nullable=False)                   # in: from a customer, out: for an expense
    invoice_id = ref("biz_invoices")
    expense_id = ref("biz_expenses")
    project_id = ref("projects")
    amount = Column(Money, nullable=False)
    paid_on = Column(Date, nullable=False)
    method = Column(String(40), nullable=False, default="Bank transfer")
    reference = text(120)
    notes = text(400)
    receipt_number = text(40)
    voided_at = Column(DateTime, nullable=True)
    void_reason = text(300)
    created_by = ref("users")


# ------------------------------------------------------------------ materials
class Material(Record, Base):
    __tablename__ = "biz_materials"
    org_id = org()
    name = Column(String(200), nullable=False)
    code = text(40)
    category = text(80)
    unit = Column(String(20), nullable=False, default="unit")
    reorder_level = Column(Quantity, nullable=False, default=0)
    unit_cost = Column(Money, nullable=False, default=0)            # last purchase price
    archived_at = Column(DateTime, nullable=True)


class StockMove(Record, Base):
    """Quantities are signed. project_id empty means the central store."""
    __tablename__ = "biz_stock_moves"
    org_id = org()
    material_id = Column(Integer, ForeignKey("biz_materials.id"), nullable=False, index=True)
    project_id = ref("projects")
    kind = Column(String(20), nullable=False)                       # opening, receipt, transfer, consumption, adjustment
    quantity = Column(Quantity, nullable=False)
    unit_cost = Column(Money, nullable=False, default=0)
    order_id = ref("biz_orders")
    request_id = ref("biz_material_requests")
    note = text(300)
    created_by = ref("users")


class MaterialRequest(Record, Base):
    __tablename__ = "biz_material_requests"
    org_id = org()
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    material_id = Column(Integer, ForeignKey("biz_materials.id"), nullable=False, index=True)
    quantity = Column(Quantity, nullable=False)
    needed_on = Column(Date, nullable=True)
    reason = text(400)
    status = Column(String(20), nullable=False, default="requested")  # requested, approved, rejected, ordered, fulfilled
    decided_by = ref("users")
    decided_at = Column(DateTime, nullable=True)
    order_id = ref("biz_orders")
    created_by = ref("users")


class Order(Record, Base):
    """Purchase order."""
    __tablename__ = "biz_orders"
    __table_args__ = (UniqueConstraint("org_id", "number"),)
    org_id = org()
    number = Column(String(40), nullable=False)
    vendor_id = Column(Integer, ForeignKey("biz_vendors.id"), nullable=False, index=True)
    project_id = ref("projects")                                    # empty: for the central store
    status = Column(String(20), nullable=False, default="draft")    # draft, approved, ordered, part_received, received, cancelled
    lines = Column(JSON, nullable=False, default=list)              # [{material_id, quantity, rate, received}]
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    subtotal = Column(Money, nullable=False, default=0)
    tax = Column(Money, nullable=False, default=0)
    total = Column(Money, nullable=False, default=0)
    expected_on = Column(Date, nullable=True)
    ordered_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=False, default="")
    approved_by = ref("users")
    created_by = ref("users")


# ------------------------------------------------------------------ audits
class Audit(Record, Base):
    __tablename__ = "biz_audits"
    org_id = org()
    project_id = ref("projects")
    contractor_id = ref("biz_contractors")
    kind = Column(String(20), nullable=False)                       # quality, safety, financial, operational, contractor, documentation
    title = Column(String(200), nullable=False)
    scope = Column(Text, nullable=False, default="")
    scheduled_on = Column(Date, nullable=False)
    auditor_id = ref("users")
    status = Column(String(20), nullable=False, default="scheduled")  # scheduled, in_progress, completed, cancelled
    summary = Column(Text, nullable=False, default="")
    completed_at = Column(DateTime, nullable=True)
    created_by = ref("users")


class Finding(Record, Base):
    __tablename__ = "biz_findings"
    org_id = org()
    audit_id = Column(Integer, ForeignKey("biz_audits.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = ref("projects")
    title = Column(String(200), nullable=False)
    detail = Column(Text, nullable=False, default="")
    severity = Column(String(10), nullable=False, default="medium")
    corrective_action = Column(Text, nullable=False, default="")
    assigned_to = ref("users")
    due_on = Column(Date, nullable=True)
    status = Column(String(20), nullable=False, default="open")     # open, fixed, verified
    fixed_note = Column(Text, nullable=False, default="")
    fixed_by = ref("users")
    verified_by = ref("users")
    created_by = ref("users")


# ------------------------------------------------------------------ shared by all records
class Comment(Record, Base):
    """Conversation and evidence on any record. A customer's comments are their communication history."""
    __tablename__ = "biz_comments"
    __table_args__ = (Index("ix_biz_comment_entity", "entity", "entity_id"),)
    org_id = org()
    entity = Column(String(30), nullable=False)
    entity_id = Column(Integer, nullable=False)
    project_id = ref("projects")
    body = Column(Text, nullable=False, default="")
    channel = text(20)                                              # note, call, email, meeting, visit
    file_key = text(300)
    file_name = text(255)
    author_id = ref("users")
