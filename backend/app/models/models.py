import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum, cast
)
from sqlalchemy.orm import relationship, foreign
from backend.app.core.database import Base

class UserRole(str, enum.Enum):
    BUILDER = "builder"
    PROJECT_MANAGER = "pm"
    SITE_ENGINEER = "site_engineer"
    CONTRACTOR = "contractor"
    WORKER = "worker"
    ADMIN = "admin"

class ProjectStatus(str, enum.Enum):
    PLANNING = "planning"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    DELAYED = "delayed"
    COMPLETED = "completed"

class TaskPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class TaskStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DELAYED = "delayed"

class WorkerStatus(str, enum.Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    INACTIVE = "inactive"

class CameraStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    ERROR = "error"

class IncidentSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class IncidentStatus(str, enum.Enum):
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"

class NotificationPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default=UserRole.BUILDER.value, nullable=False)
    avatar_url = Column(String(500), nullable=True)
    phone = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    supabase_uid = Column(String(100), nullable=True)
    email_confirmed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    projects_managed = relationship("Project", back_populates="manager")
    daily_reports = relationship("DailyReport", back_populates="author")
    notifications = relationship("Notification", back_populates="user")

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    project_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    client = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    project_type = Column(String(100), default="Commercial")
    status = Column(String(50), default=ProjectStatus.ACTIVE.value)
    start_date = Column(String(50), nullable=False)
    expected_end_date = Column(String(50), nullable=False)
    budget = Column(Float, default=0.0)
    spent = Column(Float, default=0.0)
    planned_progress = Column(Float, default=0.0)
    actual_progress = Column(Float, default=0.0)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    description = Column(Text, nullable=True)
    cover_image = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    manager = relationship("User", back_populates="projects_managed")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    milestones = relationship("Milestone", back_populates="project", cascade="all, delete-orphan")
    workers = relationship("Worker", back_populates="project")
    materials = relationship("Material", back_populates="project", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="project", cascade="all, delete-orphan")
    documents = relationship("Document", primaryjoin="foreign(Document.project_id) == cast(Project.id, String)", cascade="all, delete-orphan")
    daily_reports = relationship("DailyReport", back_populates="project", cascade="all, delete-orphan")
    cameras = relationship("Camera", back_populates="project", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="project", cascade="all, delete-orphan")
    progress_records = relationship("ProgressRecord", back_populates="project", cascade="all, delete-orphan")
    insights = relationship("AIInsight", back_populates="project", cascade="all, delete-orphan")

class Milestone(Base):
    __tablename__ = "milestones"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    target_date = Column(String(50), nullable=False)
    completed_date = Column(String(50), nullable=True)
    status = Column(String(50), default="pending")
    order_index = Column(Integer, default=0)
    completion_percentage = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="milestones")

class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    contractor_id = Column(Integer, ForeignKey("contractors.id"), nullable=True)
    start_date = Column(String(50), nullable=False)
    deadline = Column(String(50), nullable=False)
    priority = Column(String(50), default=TaskPriority.MEDIUM.value)
    status = Column(String(50), default=TaskStatus.NOT_STARTED.value)
    completion_percentage = Column(Float, default=0.0)
    dependencies = Column(Text, default="[]")  # JSON list of task IDs
    notes = Column(Text, nullable=True)
    attachments = Column(Text, default="[]")   # JSON list of attachment URLs
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="tasks")
    assigned_user = relationship("User")
    contractor = relationship("Contractor", back_populates="tasks")

class Contractor(Base):
    __tablename__ = "contractors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    contact_info = Column(String(255), nullable=False)
    trade = Column(String(100), default="General")
    contract_value = Column(Float, default=0.0)
    payment_status = Column(String(50), default="Up to Date")
    rating = Column(Float, default=4.5)
    assigned_projects = Column(Text, default="[]")  # JSON list
    created_at = Column(DateTime, default=datetime.utcnow)

    workers = relationship("Worker", back_populates="contractor")
    tasks = relationship("Task", back_populates="contractor")
    expenses = relationship("Expense", back_populates="contractor")

class Vendor(Base):
    __tablename__ = "vendors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    contact_person = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    address = Column(String(255), nullable=True)
    category = Column(String(100), default="Raw Materials")
    rating = Column(Float, default=4.8)
    payment_status = Column(String(50), default="Current")
    created_at = Column(DateTime, default=datetime.utcnow)

    materials = relationship("Material", back_populates="vendor")
    expenses = relationship("Expense", back_populates="vendor")

class Worker(Base):
    __tablename__ = "workers"
    id = Column(Integer, primary_key=True, index=True)
    worker_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    photo = Column(String(500), nullable=True)
    role = Column(String(100), nullable=False)  # Mason, Electrician, Carpenter, Welder, Helper
    contractor_id = Column(Integer, ForeignKey("contractors.id"), nullable=True)
    contact_info = Column(String(100), nullable=True)
    joining_date = Column(String(50), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    status = Column(String(50), default=WorkerStatus.ACTIVE.value)
    is_currently_on_site = Column(Boolean, default=False)
    safety_violations_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="workers")
    contractor = relationship("Contractor", back_populates="workers")
    attendance_records = relationship("Attendance", back_populates="worker", cascade="all, delete-orphan")

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    date = Column(String(50), nullable=False)
    check_in = Column(String(50), nullable=True)
    check_out = Column(String(50), nullable=True)
    working_hours = Column(Float, default=8.0)
    status = Column(String(50), default="present")  # present, absent, half_day, late
    verified_by_ai = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    worker = relationship("Worker", back_populates="attendance_records")

class Material(Base):
    __tablename__ = "materials"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100), default="Structural")  # Cement, Steel, Sand, Bricks, Electrical, Plumbing, Paint
    quantity = Column(Float, default=0.0)
    unit = Column(String(50), default="Units")  # Bags, Tonnes, Cu.m, Pieces, Liters
    min_stock_level = Column(Float, default=10.0)
    current_stock = Column(Float, default=0.0)
    unit_price = Column(Float, default=0.0)
    storage_location = Column(String(255), default="Central Warehouse")
    supplier_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    consumption_rate = Column(Float, default=0.0)  # Units / day
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="materials")
    vendor = relationship("Vendor", back_populates="materials")
    transactions = relationship("InventoryTransaction", back_populates="material", cascade="all, delete-orphan")

class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    type = Column(String(50), nullable=False)  # purchase, consumption, adjustment
    quantity = Column(Float, nullable=False)
    unit_cost = Column(Float, default=0.0)
    date = Column(String(50), nullable=False)
    notes = Column(Text, nullable=True)
    logged_by = Column(String(255), default="System")
    created_at = Column(DateTime, default=datetime.utcnow)

    material = relationship("Material", back_populates="transactions")

class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    category = Column(String(100), nullable=False)  # labor, material, equipment, subcontractor, permits, transport, misc
    amount = Column(Float, nullable=False)
    date = Column(String(50), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    contractor_id = Column(Integer, ForeignKey("contractors.id"), nullable=True)
    description = Column(Text, nullable=False)
    payment_status = Column(String(50), default="paid")  # paid, pending, overdue
    receipt_url = Column(String(500), nullable=True)
    is_anomalous = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="expenses")
    vendor = relationship("Vendor", back_populates="expenses")
    contractor = relationship("Contractor", back_populates="expenses")

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(String(100), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(100), default="plans")  # plans, contracts, invoices, bills, permits, certificates, inspection_reports, photos, site_reports
    shared = Column(Boolean, default=False)                    # visible to the client
    shared_with_contractors = Column(Boolean, default=False)
    file_url = Column(String(500), nullable=False)
    file_type = Column(String(50), default="pdf")
    file_size = Column(String(50), default="1.2 MB")
    uploaded_by = Column(String(255), default="Site Admin")
    created_at = Column(DateTime, default=datetime.utcnow)

class DailyReport(Base):
    __tablename__ = "daily_reports"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    date = Column(String(50), nullable=False)
    weather = Column(String(100), default="Sunny / 28°C")
    workers_count = Column(Integer, default=0)
    work_completed = Column(Text, nullable=False)      # Description or JSON items
    materials_used = Column(Text, nullable=True)      # JSON list of {material, quantity, unit}
    equipment_used = Column(Text, nullable=True)      # JSON list of equipment used
    problems_encountered = Column(Text, nullable=True)
    safety_notes = Column(Text, nullable=True)
    photos = Column(Text, default="[]")               # JSON list of photo URLs
    videos = Column(Text, default="[]")               # JSON list of video URLs
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="daily_reports")
    author = relationship("User", back_populates="daily_reports")

class Camera(Base):
    __tablename__ = "cameras"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    camera_code = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    stream_type = Column(String(50), default="mock_feed")  # mock_feed, uploaded_video, live_webcam, rtsp_stream
    stream_url = Column(String(500), nullable=True)
    status = Column(String(50), default=CameraStatus.ONLINE.value)
    fps = Column(Integer, default=24)
    resolution = Column(String(50), default="1080p Full HD")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="cameras")
    restricted_zones = relationship("RestrictedZone", back_populates="camera", cascade="all, delete-orphan")
    detections = relationship("AIDetection", back_populates="camera", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="camera")

class RestrictedZone(Base):
    __tablename__ = "restricted_zones"
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False)
    zone_name = Column(String(255), nullable=False)
    polygon_coords = Column(Text, nullable=False)  # JSON array of points [[x1, y1], [x2, y2], ...] (normalized 0.0 - 1.0)
    severity = Column(String(50), default=IncidentSeverity.HIGH.value)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    camera = relationship("Camera", back_populates="restricted_zones")

class AIDetection(Base):
    __tablename__ = "ai_detections"
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    frame_image_url = Column(String(500), nullable=True)
    worker_track_id = Column(String(50), nullable=False)
    bbox = Column(Text, nullable=False)  # JSON [x, y, w, h] normalized
    has_helmet = Column(Boolean, default=True)
    has_vest = Column(Boolean, default=True)
    has_gloves = Column(Boolean, default=True)
    has_boots = Column(Boolean, default=True)
    in_restricted_zone = Column(Boolean, default=False)
    confidence = Column(Float, default=0.92)
    created_at = Column(DateTime, default=datetime.utcnow)

    camera = relationship("Camera", back_populates="detections")

class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(50), unique=True, index=True, nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=True)
    type = Column(String(100), nullable=False)  # missing_helmet, missing_vest, restricted_zone, hazardous_proximity, potential_fall, fire_smoke
    severity = Column(String(50), default=IncidentSeverity.MEDIUM.value)
    timestamp = Column(String(50), nullable=False)
    snapshot_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=False)
    status = Column(String(50), default=IncidentStatus.NEW.value)  # new, acknowledged, resolved
    assigned_to = Column(String(255), default="Safety Supervisor")
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="incidents")
    camera = relationship("Camera", back_populates="incidents")

class ProgressRecord(Base):
    __tablename__ = "progress_records"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    date = Column(String(50), nullable=False)
    location = Column(String(255), default="Main Structure")
    image_url = Column(String(500), nullable=False)
    planned_progress_pct = Column(Float, default=0.0)
    actual_progress_pct = Column(Float, default=0.0)
    ai_estimated_progress_pct = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="progress_records")

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="system")  # safety_violation, low_stock, task_delay, payment_due, system
    priority = Column(String(50), default=NotificationPriority.MEDIUM.value)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

class AIInsight(Base):
    __tablename__ = "ai_insights"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    category = Column(String(100), nullable=False)  # schedule_risk, budget_variance, safety_trend, inventory_shortage, contractor_performance
    title = Column(String(255), nullable=False)
    insight_text = Column(Text, nullable=False)
    severity = Column(String(50), default="warning")  # info, warning, danger, success
    metric_impact = Column(String(100), nullable=True)
    data_source_meta = Column(Text, default="{}")  # JSON metadata explaining the ground truth calculation
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="insights")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_name = Column(String(255), default="System")
    action = Column(String(100), nullable=False)
    module = Column(String(100), default="General")  # Projects, Sales, Finance, Construction, Documents, Workforce, Safety, Admin
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100), nullable=True)
    description = Column(Text, nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    status = Column(String(50), default="success")  # success, warning, failed
    ip_address = Column(String(100), nullable=True)
    details = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", foreign_keys=[user_id])
    project = relationship("Project", foreign_keys=[project_id])
