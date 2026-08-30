from datetime import datetime

from sqlalchemy import Column, Integer, ForeignKey, Text, DateTime, UniqueConstraint
from backend.app.core.database import Base


class UserWorkspace(Base):
    __tablename__ = "user_workspaces"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    data = Column(Text, nullable=False, default="{}")
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
