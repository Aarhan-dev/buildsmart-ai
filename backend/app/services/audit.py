from sqlalchemy.orm import Session

from backend.app.models.models import AuditLog, User


def audit(db: Session, user: User, action: str, module: str, project_id: int | None, description: str,
          entity_type: str = "", entity_id=None, *, org_id: int | None = None, old: str | None = None, new: str | None = None) -> None:
    """Server-side audit entry; committed with the change it describes."""
    db.add(AuditLog(user_id=user.id, user_name=user.full_name, action=action, module=module, project_id=project_id, org_id=org_id,
                    entity_type=entity_type or module, entity_id=str(entity_id) if entity_id is not None else None,
                    description=description[:4000], old_value=old, new_value=new))
