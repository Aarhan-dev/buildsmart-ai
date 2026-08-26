import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# models/models.py
write("backend/app/models/models.py", '''
import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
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
    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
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
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(100), default="plans")  # plans, contracts, invoices, bills, permits, certificates, inspection_reports, photos, site_reports
    file_url = Column(String(500), nullable=False)
    file_type = Column(String(50), default="pdf")
    file_size = Column(String(50), default="1.2 MB")
    uploaded_by = Column(String(255), default="Site Admin")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="documents")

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
    action = Column(String(100), nullable=False)
    entity = Column(String(100), nullable=False)
    entity_id = Column(Integer, nullable=True)
    details = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)
''')

# schemas/schemas.py
write("backend/app/schemas/schemas.py", '''
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr
from datetime import datetime

# --- Auth & User ---
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "builder"
    phone: Optional[str] = None
    avatar_url: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    token: str
    new_password: str

# --- Projects ---
class ProjectBase(BaseModel):
    project_code: str
    name: str
    client: str
    location: str
    project_type: str = "Commercial"
    status: str = "active"
    start_date: str
    expected_end_date: str
    budget: float = 0.0
    spent: float = 0.0
    planned_progress: float = 0.0
    actual_progress: float = 0.0
    manager_id: Optional[int] = None
    description: Optional[str] = None
    cover_image: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    client: Optional[str] = None
    location: Optional[str] = None
    project_type: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[str] = None
    expected_end_date: Optional[str] = None
    budget: Optional[float] = None
    spent: Optional[float] = None
    planned_progress: Optional[float] = None
    actual_progress: Optional[float] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None
    cover_image: Optional[str] = None

class ProjectResponse(ProjectBase):
    id: int
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

# --- Tasks & Milestones ---
class TaskBase(BaseModel):
    project_id: int
    name: str
    description: Optional[str] = None
    assigned_user_id: Optional[int] = None
    contractor_id: Optional[int] = None
    start_date: str
    deadline: str
    priority: str = "medium"
    status: str = "not_started"
    completion_percentage: float = 0.0
    dependencies: Optional[str] = "[]"
    notes: Optional[str] = None
    attachments: Optional[str] = "[]"

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    assigned_user_id: Optional[int] = None
    contractor_id: Optional[int] = None
    start_date: Optional[str] = None
    deadline: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    completion_percentage: Optional[float] = None
    dependencies: Optional[str] = None
    notes: Optional[str] = None

class TaskResponse(TaskBase):
    id: int
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class MilestoneBase(BaseModel):
    project_id: int
    title: str
    description: Optional[str] = None
    target_date: str
    completed_date: Optional[str] = None
    status: str = "pending"
    order_index: int = 0
    completion_percentage: float = 0.0

class MilestoneCreate(MilestoneBase):
    pass

class MilestoneResponse(MilestoneBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Materials & Inventory ---
class MaterialBase(BaseModel):
    project_id: int
    name: str
    category: str = "Structural"
    quantity: float = 0.0
    unit: str = "Units"
    min_stock_level: float = 10.0
    current_stock: float = 0.0
    unit_price: float = 0.0
    storage_location: str = "Central Warehouse"
    supplier_id: Optional[int] = None
    consumption_rate: float = 0.0

class MaterialCreate(MaterialBase):
    pass

class MaterialUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    min_stock_level: Optional[float] = None
    current_stock: Optional[float] = None
    unit_price: Optional[float] = None
    storage_location: Optional[str] = None
    supplier_id: Optional[int] = None
    consumption_rate: Optional[float] = None

class MaterialResponse(MaterialBase):
    id: int
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class InventoryTransactionBase(BaseModel):
    material_id: int
    project_id: int
    type: str  # purchase, consumption, adjustment
    quantity: float
    unit_cost: float = 0.0
    date: str
    notes: Optional[str] = None
    logged_by: str = "System"

class InventoryTransactionCreate(InventoryTransactionBase):
    pass

class InventoryTransactionResponse(InventoryTransactionBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Workers & Attendance ---
class WorkerBase(BaseModel):
    worker_code: str
    name: str
    photo: Optional[str] = None
    role: str
    contractor_id: Optional[int] = None
    contact_info: Optional[str] = None
    joining_date: Optional[str] = None
    project_id: Optional[int] = None
    status: str = "active"
    is_currently_on_site: bool = False
    safety_violations_count: int = 0

class WorkerCreate(WorkerBase):
    pass

class WorkerUpdate(BaseModel):
    name: Optional[str] = None
    photo: Optional[str] = None
    role: Optional[str] = None
    contractor_id: Optional[int] = None
    contact_info: Optional[str] = None
    joining_date: Optional[str] = None
    project_id: Optional[int] = None
    status: Optional[str] = None
    is_currently_on_site: Optional[bool] = None
    safety_violations_count: Optional[int] = None

class WorkerResponse(WorkerBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class AttendanceBase(BaseModel):
    worker_id: int
    project_id: int
    date: str
    check_in: Optional[str] = None
    check_out: Optional[str] = None
    working_hours: float = 8.0
    status: str = "present"
    verified_by_ai: bool = False

class AttendanceCreate(AttendanceBase):
    pass

class AttendanceResponse(AttendanceBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Contractors & Vendors ---
class ContractorBase(BaseModel):
    name: str
    company: str
    contact_info: str
    trade: str = "General"
    contract_value: float = 0.0
    payment_status: str = "Up to Date"
    rating: float = 4.5
    assigned_projects: Optional[str] = "[]"

class ContractorCreate(ContractorBase):
    pass

class ContractorResponse(ContractorBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class VendorBase(BaseModel):
    name: str
    company: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    category: str = "Raw Materials"
    rating: float = 4.8
    payment_status: str = "Current"

class VendorCreate(VendorBase):
    pass

class VendorResponse(VendorBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Finance & Expenses ---
class ExpenseBase(BaseModel):
    project_id: int
    category: str
    amount: float
    date: str
    vendor_id: Optional[int] = None
    contractor_id: Optional[int] = None
    description: str
    payment_status: str = "paid"
    receipt_url: Optional[str] = None
    is_anomalous: bool = False

class ExpenseCreate(ExpenseBase):
    pass

class ExpenseResponse(ExpenseBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Documents ---
class DocumentBase(BaseModel):
    project_id: int
    title: str
    category: str = "plans"
    file_url: str
    file_type: str = "pdf"
    file_size: str = "1.2 MB"
    uploaded_by: str = "Site Admin"

class DocumentCreate(DocumentBase):
    pass

class DocumentResponse(DocumentBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Daily Reports ---
class DailyReportBase(BaseModel):
    project_id: int
    date: str
    weather: str = "Sunny / 28°C"
    workers_count: int = 0
    work_completed: str
    materials_used: Optional[str] = "[]"
    equipment_used: Optional[str] = "[]"
    problems_encountered: Optional[str] = None
    safety_notes: Optional[str] = None
    photos: Optional[str] = "[]"
    videos: Optional[str] = "[]"
    created_by_id: Optional[int] = None

class DailyReportCreate(DailyReportBase):
    pass

class DailyReportResponse(DailyReportBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Cameras & Restricted Zones ---
class CameraBase(BaseModel):
    project_id: int
    camera_code: str
    name: str
    location: str
    stream_type: str = "mock_feed"
    stream_url: Optional[str] = None
    status: str = "online"
    fps: int = 24
    resolution: str = "1080p Full HD"

class CameraCreate(CameraBase):
    pass

class CameraResponse(CameraBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class RestrictedZoneBase(BaseModel):
    camera_id: int
    zone_name: str
    polygon_coords: str  # JSON [[x,y],...]
    severity: str = "high"
    is_active: bool = True

class RestrictedZoneCreate(RestrictedZoneBase):
    pass

class RestrictedZoneResponse(RestrictedZoneBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- AI Vision & Incidents ---
class AIDetectionBase(BaseModel):
    camera_id: int
    worker_track_id: str
    bbox: str
    has_helmet: bool = True
    has_vest: bool = True
    has_gloves: bool = True
    has_boots: bool = True
    in_restricted_zone: bool = False
    confidence: float = 0.92
    frame_image_url: Optional[str] = None

class AIDetectionResponse(AIDetectionBase):
    id: int
    timestamp: datetime
    created_at: datetime
    class Config:
        from_attributes = True

class IncidentBase(BaseModel):
    incident_code: str
    project_id: int
    camera_id: Optional[int] = None
    type: str
    severity: str = "medium"
    timestamp: str
    snapshot_url: Optional[str] = None
    description: str
    status: str = "new"
    assigned_to: str = "Safety Supervisor"
    resolution_notes: Optional[str] = None

class IncidentCreate(IncidentBase):
    pass

class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None

class IncidentResponse(IncidentBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Progress Records ---
class ProgressRecordBase(BaseModel):
    project_id: int
    date: str
    location: str = "Main Structure"
    image_url: str
    planned_progress_pct: float = 0.0
    actual_progress_pct: float = 0.0
    ai_estimated_progress_pct: float = 0.0
    notes: Optional[str] = None

class ProgressRecordCreate(ProgressRecordBase):
    pass

class ProgressRecordResponse(ProgressRecordBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- Notifications ---
class NotificationBase(BaseModel):
    user_id: Optional[int] = None
    project_id: Optional[int] = None
    title: str
    message: str
    type: str = "system"
    priority: str = "medium"
    is_read: bool = False

class NotificationCreate(NotificationBase):
    pass

class NotificationResponse(NotificationBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# --- AI Insights ---
class AIInsightResponse(BaseModel):
    id: int
    project_id: int
    category: str
    title: str
    insight_text: str
    severity: str
    metric_impact: Optional[str] = None
    data_source_meta: Optional[str] = "{}"
    created_at: datetime
    class Config:
        from_attributes = True

# --- AI Chat Query ---
class AssistantQueryRequest(BaseModel):
    query: str
    project_id: Optional[int] = None

class AssistantQueryResponse(BaseModel):
    query: str
    answer: str
    category: str
    grounded_data: Dict[str, Any]
    suggested_actions: List[str]
''')

print("Models & Schemas written.")
