from typing import Iterable

from fastapi import HTTPException, status

from app.models.enums import RoleEnum
from app.models.report import Report
from app.models.user import User


ACTION_ROLES: dict[str, set[RoleEnum]] = {
    "report:create": {RoleEnum.DECLARANT, RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL},
    "report:view": {
        RoleEnum.DECLARANT,
        RoleEnum.PSYCHOLOGUE,
        RoleEnum.RESPONSABLE_SOCIAL,
        RoleEnum.SAFEGUARDING,
        RoleEnum.DIRECTEUR_VILLAGE,
        RoleEnum.NATIONAL,
    },
    "report:triage": {RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    "report:assign": {RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    "report:update_status": {
        RoleEnum.PSYCHOLOGUE,
        RoleEnum.RESPONSABLE_SOCIAL,
        RoleEnum.SAFEGUARDING,
        RoleEnum.DIRECTEUR_VILLAGE,
        RoleEnum.NATIONAL,
    },
    "form:create": {RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    "action_plan:create": {RoleEnum.DIRECTEUR_VILLAGE},
    "final_report:create": {RoleEnum.NATIONAL},
    "attachment:upload": {
        RoleEnum.DECLARANT,
        RoleEnum.PSYCHOLOGUE,
        RoleEnum.RESPONSABLE_SOCIAL,
        RoleEnum.SAFEGUARDING,
    },
    "attachment:download": {
        RoleEnum.PSYCHOLOGUE,
        RoleEnum.RESPONSABLE_SOCIAL,
        RoleEnum.SAFEGUARDING,
        RoleEnum.DIRECTEUR_VILLAGE,
        RoleEnum.NATIONAL,
    },
    "ai:anonymize": {RoleEnum.SAFEGUARDING},
    "ai:generate": {RoleEnum.SAFEGUARDING},
    "admin:users": {RoleEnum.ADMIN_IT},
}


def require_action(user: User, action: str) -> None:
    allowed = ACTION_ROLES.get(action, set())
    if user.role not in allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action non autorisee")


def require_any_role(user: User, roles: Iterable[RoleEnum]) -> None:
    if user.role not in set(roles):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role insuffisant")


def enforce_report_scope(user: User, report: Report) -> None:
    if user.role == RoleEnum.NATIONAL:
        return
    if user.role == RoleEnum.ADMIN_IT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin IT ne peut pas lire le contenu metier")
    if user.role == RoleEnum.DECLARANT and report.created_by != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acces limite aux signalements crees")
    if user.village_id is not None and report.village_id != user.village_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Scope village interdit")
