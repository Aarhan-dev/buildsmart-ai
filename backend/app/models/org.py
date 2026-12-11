"""Organisations, their people, roles and invitations. Every project belongs to one organisation."""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from backend.app.core.database import Base


class Organisation(Base):
    __tablename__ = "organisations"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    kind = Column(String(60), nullable=False, default="")            # general contractor, developer, ...
    specialisation = Column(String(120), nullable=False, default="")
    size = Column(String(30), nullable=False, default="")
    country = Column(String(80), nullable=False, default="")
    location = Column(String(200), nullable=False, default="")
    website = Column(String(300), nullable=False, default="")
    contact_email = Column(String(255), nullable=False, default="")
    contact_phone = Column(String(40), nullable=False, default="")
    tax_id = Column(String(60), nullable=False, default="")
    # currency, time_zone, date_format, units, modules [..], focus
    preferences = Column(JSON, nullable=False, default=dict)
    needs = Column(JSON, nullable=False, default=dict)               # answers given at registration
    onboarding = Column(JSON, nullable=False, default=dict)          # {dismissed, skipped: [..], imported_at}
    counters = Column(JSON, nullable=False, default=dict)            # next invoice / order numbers
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class OrgMember(Base):
    """Being a member is what opens the organisation; a suspended member sees nothing of it, projects included."""
    __tablename__ = "org_members"
    __table_args__ = (UniqueConstraint("org_id", "user_id"),)
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(40), nullable=False)                        # a system role, or custom:<id>
    title = Column(String(120), nullable=False, default="")
    department = Column(String(120), nullable=False, default="")
    grants = Column(JSON, nullable=False, default=list)              # permissions on top of the role
    revokes = Column(JSON, nullable=False, default=list)             # permissions taken away
    status = Column(String(20), nullable=False, default="active")    # active | suspended
    focus = Column(String(40), nullable=False, default="")           # dashboard the person prefers
    last_active_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    user = relationship("User")
    org = relationship("Organisation")


class OrgRole(Base):
    """A role made by the organisation."""
    __tablename__ = "org_roles"
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(80), nullable=False)
    description = Column(Text, nullable=False, default="")
    all_projects = Column(Boolean, nullable=False, default=False)
    permissions = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class OrgInvite(Base):
    """Opened with a single-use link; only its hash is stored. The invitee must prove they own the address."""
    __tablename__ = "org_invites"
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    role = Column(String(40), nullable=False)
    title = Column(String(120), nullable=False, default="")
    department = Column(String(120), nullable=False, default="")
    projects = Column(JSON, nullable=False, default=list)            # [{project_id, role}]
    grants = Column(JSON, nullable=False, default=list)
    link = Column(JSON, nullable=False, default=dict)                # {contractor_id | employee_id | customer_id}
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    status = Column(String(20), nullable=False, default="pending")   # pending, accepted, declined, revoked
    email_sent = Column(Boolean, nullable=False, default=False)
    email_problem = None  # why the email just attempted did not go out; not stored
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    accepted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    accepted_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
