from typing import Optional, List, Any, Dict, Union
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

# --- Auth & User ---
class UserBase(BaseModel):
    email: str
    full_name: str
    role: str = "builder"
    phone: Optional[str] = None
    avatar_url: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_verified: bool = True
    email_confirmed_at: Optional[datetime] = None
    created_at: datetime
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PasswordResetRequest(BaseModel):
    email: str

class PasswordReset(BaseModel):
    token: str
    new_password: str

class SignupOtpRequest(BaseModel):
    email: str
    full_name: Optional[str] = None

class SignupOtpVerify(BaseModel):
    email: str
    otp: str
    password: str
    full_name: str
    phone: Optional[str] = None
    title: str = Field("", max_length=120)
    focus: str = Field("", max_length=40)
    organisation: Optional[dict] = None  # checked against OrgFields; left out by people who will join one

class ResendOtpRequest(BaseModel):
    email: str
    full_name: Optional[str] = None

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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Optional[Union[int, str]] = None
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
    project_id: Optional[Union[int, str]] = None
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
    title: str
    category: str = "plans"
    file_url: str
    file_type: str = "pdf"
    file_size: str = "1.2 MB"
    uploaded_by: str = "Site Admin"
    user_id: Optional[int] = None

class DocumentCreate(DocumentBase):
    pass

class DocumentResponse(DocumentBase):
    id: Union[int, str]
    created_at: datetime
    class Config:
        from_attributes = True

# --- Daily Reports ---
class DailyReportBase(BaseModel):
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Union[int, str]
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
    project_id: Optional[Union[int, str]] = None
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
    project_id: Union[int, str]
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
    project_id: Optional[Union[int, str]] = None

class AssistantQueryResponse(BaseModel):
    query: str
    answer: str
    category: str
    grounded_data: Dict[str, Any]
    suggested_actions: List[str]

# --- Audit Logs ---
class AuditLogBase(BaseModel):
    action: str
    module: str = "General"
    project_id: Optional[Union[int, str]] = None
    entity_type: str
    entity_id: Optional[str] = None
    description: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    status: str = "success"
    details: Optional[str] = "{}"

class AuditLogCreate(AuditLogBase):
    user_name: Optional[str] = None

class AuditLogResponse(AuditLogBase):
    id: int
    user_id: Optional[int] = None
    user_name: str
    ip_address: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

class AuditLogStats(BaseModel):
    total_activities: int
    today_activities: int
    critical_actions: int
    failed_actions: int
