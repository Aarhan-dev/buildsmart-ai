"""
Safety domain tables.

These are additive: `projects` and `users` keep their existing columns and everything new
hangs off them, so databases created by earlier versions stay compatible (create_all only
creates missing tables, it never alters existing ones).
"""
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.app.core.database import Base


class ProjectProfile(Base):
    """1:1 extension of `projects`: ownership, contacts, location and safety configuration."""
    __tablename__ = "project_profiles"
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    org_id = Column(Integer, ForeignKey("organisations.id"), nullable=True, index=True)  # filled for older projects at start
    customer_id = Column(Integer, ForeignKey("biz_customers.id"), nullable=True, index=True)
    # Id used by the owner's commercial workspace (towers, units, finance) for the same project.
    client_ref = Column(String(100), nullable=True, index=True)
    organisation = Column(JSON, nullable=False, default=dict)    # contractor, manager, engineer, contact...
    address = Column(JSON, nullable=False, default=dict)         # line, city, state, postal_code, country, lat, lng
    work_zones = Column(JSON, nullable=False, default=list)      # ["Tower A", "Batching plant"]
    construction = Column(JSON, nullable=False, default=dict)    # phase, buildings, floors, hours...
    safety = Column(JSON, nullable=False, default=dict)          # required_ppe, hazards, emergency contacts...
    monitoring = Column(JSON, nullable=False, default=dict)      # confirm_frames, sample_seconds, retention...
    archived_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    project = relationship("Project")


class ProjectDraft(Base):
    """Autosaved, unfinished project registration (one per user)."""
    __tablename__ = "project_drafts"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    data = Column(JSON, nullable=False, default=dict)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id"),)
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(40), nullable=False)
    work_zones = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    user = relationship("User")


class ProjectInvite(Base):
    """Matched to the invitee by their OTP-verified email address, so no secret link is needed."""
    __tablename__ = "project_invites"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    role = Column(String(40), nullable=False)
    work_zones = Column(JSON, nullable=False, default=list)
    status = Column(String(20), nullable=False, default="pending")  # pending, accepted, declined, revoked
    email_sent = Column(Boolean, nullable=False, default=False)
    email_problem = None  # why the email just attempted did not go out; not stored
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class SiteCamera(Base):
    __tablename__ = "site_cameras"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=False, default="")
    location = Column(String(200), nullable=False, default="")
    work_zone = Column(String(120), nullable=True)
    source_type = Column(String(20), nullable=False)  # webcam | rtsp | http
    stream_url_enc = Column(Text, nullable=True)      # encrypted; includes credentials
    stream_host = Column(String(255), nullable=True)  # safe to display
    zones = Column(JSON, nullable=False, default=list)  # [{name, severity, polygon:[[x,y]..]}]
    # untested | online | offline | error. Only real connection attempts or frames change it.
    status = Column(String(20), nullable=False, default="untested")
    status_detail = Column(String(300), nullable=True)
    last_seen_at = Column(DateTime, nullable=True)
    last_tested_at = Column(DateTime, nullable=True)
    monitoring = Column(Boolean, nullable=False, default=False)
    removed_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class MediaJob(Base):
    """One uploaded photo or video and its analysis."""
    __tablename__ = "media_jobs"
    id = Column(String(32), primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    camera_id = Column(Integer, ForeignKey("site_cameras.id"), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    kind = Column(String(10), nullable=False)  # image | video
    filename = Column(String(255), nullable=False)
    size_bytes = Column(Integer, nullable=False, default=0)
    media_key = Column(String(300), nullable=True)
    content_type = Column(String(80), nullable=False)
    status = Column(String(20), nullable=False, default="queued", index=True)  # queued, processing, done, failed
    progress = Column(Float, nullable=False, default=0.0)
    error = Column(String(300), nullable=True)
    result = Column(JSON, nullable=True)
    work_zone = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)


class Violation(Base):
    """A possible safety violation, from first detection to verified closure."""
    __tablename__ = "safety_violations"
    __table_args__ = (Index("ix_violation_project_status", "project_id", "status"),)
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    camera_id = Column(Integer, ForeignKey("site_cameras.id"), nullable=True, index=True)
    job_id = Column(String(32), ForeignKey("media_jobs.id"), nullable=True, index=True)
    source = Column(String(20), nullable=False)  # live | cctv | video | photo | manual
    category = Column(String(60), nullable=False, index=True)
    severity = Column(String(20), nullable=False, default="medium")
    status = Column(String(30), nullable=False, default="needs_review")
    description = Column(Text, nullable=False, default="")
    work_zone = Column(String(120), nullable=True)
    # AI provenance. Null for manual reports.
    confidence = Column(Float, nullable=True)
    people_count = Column(Integer, nullable=True)
    occurrences = Column(Integer, nullable=False, default=1)  # frames in which it was observed
    verified_frames = Column(Integer, nullable=True)          # frames that agreed before it was raised
    model_version = Column(String(60), nullable=True)
    boxes = Column(JSON, nullable=False, default=list)        # [{bbox:[x,y,w,h], label, score}]
    video_offset_s = Column(Float, nullable=True)
    evidence_key = Column(String(300), nullable=True)
    evidence_purged_at = Column(DateTime, nullable=True)
    first_seen_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_seen_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    # Lifecycle
    reported_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    corrective_action = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    closed_at = Column(DateTime, nullable=True)
    escalated_at = Column(DateTime, nullable=True)
    overdue_notified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    events = relationship("ViolationEvent", order_by="ViolationEvent.id", cascade="all, delete-orphan")


class ViolationEvent(Base):
    """Append-only activity history."""
    __tablename__ = "safety_violation_events"
    id = Column(Integer, primary_key=True)
    violation_id = Column(Integer, ForeignKey("safety_violations.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_name = Column(String(255), nullable=False)
    action = Column(String(40), nullable=False)
    from_status = Column(String(30), nullable=True)
    to_status = Column(String(30), nullable=True)
    note = Column(Text, nullable=True)
    attachment_key = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Inspection(Base):
    __tablename__ = "safety_inspections"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    work_zone = Column(String(120), nullable=True)
    scheduled_for = Column(DateTime, nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(20), nullable=False, default="scheduled")  # scheduled | completed | cancelled
    checklist = Column(JSON, nullable=False, default=list)  # [{text, result: pass|fail|na|null, note}]
    summary = Column(Text, nullable=True)
    completed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class UserNotification(Base):
    __tablename__ = "user_notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    violation_id = Column(Integer, ForeignKey("safety_violations.id", ondelete="CASCADE"), nullable=True)
    org_id = Column(Integer, ForeignKey("organisations.id", ondelete="CASCADE"), nullable=True)
    link = Column(String(200), nullable=True)                 # screen in the web app, e.g. tasks?open=12
    kind = Column(String(40), nullable=False)
    severity = Column(String(20), nullable=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False, default="")
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class PasswordReset(Base):
    __tablename__ = "password_resets"
    email = Column(String(255), primary_key=True)
    otp_hash = Column(String(128), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    attempts_left = Column(Integer, nullable=False, default=0)
    last_sent_at = Column(DateTime, nullable=True)
    send_window_start = Column(DateTime, nullable=True)
    send_count = Column(Integer, nullable=False, default=0)


class UserSecurity(Base):
    """Tokens issued before `tokens_valid_from` are rejected (password change, sign out everywhere)."""
    __tablename__ = "user_security"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    tokens_valid_from = Column(DateTime, nullable=False)
