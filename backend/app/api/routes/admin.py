from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_meta
from app.core.security import get_password_hash
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.enums import RoleEnum
from app.models.user import User
from app.models.village import Village
from app.schemas.user import UserOut
from app.services.audit import log_event
from app.services.rbac import require_action, require_any_role


router = APIRouter()


class VillageCreateRequest(BaseModel):
    name: str
    zone: str


class UserCreateRequest(BaseModel):
    full_name: str
    email: str
    password: str
    role: RoleEnum
    village_id: int | None = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email:
            raise ValueError("email invalide: format attendu local@domaine")
        local, domain = email.split("@", 1)
        if not local or not domain:
            raise ValueError("email invalide: partie locale ou domaine vide")
        return email


@router.post("/villages")
def create_village(
    payload: VillageCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "admin:users")
    village = Village(name=payload.name, zone=payload.zone)
    db.add(village)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="VILLAGE_CREATED",
        entity_type="Village",
        entity_id=payload.name,
        after_state={"zone": payload.zone},
        **meta,
    )
    db.commit()
    db.refresh(village)
    return {"id": village.id, "name": village.name, "zone": village.zone}


@router.post("/users", response_model=UserOut)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "admin:users")

    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email deja utilise")

    if payload.role != RoleEnum.NATIONAL and payload.role != RoleEnum.ADMIN_IT and payload.village_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="village_id requis pour ce role")

    user = User(
        full_name=payload.full_name,
        email=payload.email.lower(),
        password_hash=get_password_hash(payload.password),
        role=payload.role,
        village_id=payload.village_id,
        is_active=True,
    )
    db.add(user)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="USER_CREATED",
        entity_type="User",
        entity_id=payload.email.lower(),
        after_state={"role": payload.role.value, "village_id": payload.village_id},
        **meta,
    )

    db.commit()
    db.refresh(user)
    return user


@router.get("/audit-logs")
def audit_logs(
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_any_role(current_user, [RoleEnum.ADMIN_IT, RoleEnum.NATIONAL])
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 500)).all()
    return [
        {
            "id": row.id,
            "actor_user_id": row.actor_user_id,
            "action": row.action,
            "entity_type": row.entity_type,
            "entity_id": row.entity_id,
            "before_state": row.before_state,
            "after_state": row.after_state,
            "ip_address": row.ip_address,
            "created_at": row.created_at,
        }
        for row in rows
    ]
