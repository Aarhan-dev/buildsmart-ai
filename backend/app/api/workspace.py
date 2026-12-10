import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import User
from backend.app.models.workspace import UserWorkspace


MAX_WORKSPACE_BYTES = 20 * 1024 * 1024

router = APIRouter(
    prefix="/workspace",
    tags=["Workspace"],
)


@router.get("")
def get_workspace(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    workspace = (
        db.query(UserWorkspace)
        .filter(UserWorkspace.user_id == current_user.id)
        .first()
    )

    if not workspace:
        return {
            "data": {},
            "updated_at": None,
        }

    try:
        data = json.loads(workspace.data or "{}")
    except Exception:
        data = {}

    return {
        "data": data,
        "updated_at": workspace.updated_at.isoformat()
        if workspace.updated_at
        else None,
    }


@router.put("")
def save_workspace(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    workspace = (
        db.query(UserWorkspace)
        .filter(UserWorkspace.user_id == current_user.id)
        .first()
    )

    data = payload.get("data", payload)
    encoded = json.dumps(data)
    if len(encoded) > MAX_WORKSPACE_BYTES:
        raise HTTPException(413, "This workspace is too large to save.")

    if workspace:
        workspace.data = encoded
        workspace.updated_at = datetime.utcnow()
    else:
        workspace = UserWorkspace(
            user_id=current_user.id,
            data=encoded,
            updated_at=datetime.utcnow(),
        )
        db.add(workspace)

    db.commit()
    db.refresh(workspace)

    return {
        "success": True,
        "updated_at": workspace.updated_at.isoformat()
        if workspace.updated_at
        else None,
    }
