from fastapi import HTTPException, status

from app.models.enums import ReportStatusEnum, RoleEnum
from app.models.user import User


ALLOWED_TRANSITIONS: dict[ReportStatusEnum, set[ReportStatusEnum]] = {
    ReportStatusEnum.SUBMITTED: {ReportStatusEnum.TRIAGED},
    ReportStatusEnum.TRIAGED: {ReportStatusEnum.ASSIGNED},
    ReportStatusEnum.ASSIGNED: {ReportStatusEnum.IN_ASSESSMENT},
    ReportStatusEnum.IN_ASSESSMENT: {ReportStatusEnum.AWAITING_VILLAGE_DECISION},
    ReportStatusEnum.AWAITING_VILLAGE_DECISION: {ReportStatusEnum.FOLLOW_UP},
    ReportStatusEnum.FOLLOW_UP: {ReportStatusEnum.AWAITING_NATIONAL_REVIEW},
    ReportStatusEnum.AWAITING_NATIONAL_REVIEW: {ReportStatusEnum.CLOSED},
    ReportStatusEnum.CLOSED: set(),
}


ROLE_STATUS_GUARD: dict[ReportStatusEnum, set[RoleEnum]] = {
    ReportStatusEnum.TRIAGED: {RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    ReportStatusEnum.ASSIGNED: {RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    ReportStatusEnum.IN_ASSESSMENT: {RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    ReportStatusEnum.AWAITING_VILLAGE_DECISION: {RoleEnum.PSYCHOLOGUE, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.SAFEGUARDING},
    ReportStatusEnum.FOLLOW_UP: {RoleEnum.DIRECTEUR_VILLAGE},
    ReportStatusEnum.AWAITING_NATIONAL_REVIEW: {RoleEnum.DIRECTEUR_VILLAGE},
    ReportStatusEnum.CLOSED: {RoleEnum.NATIONAL},
}


def ensure_transition(current: ReportStatusEnum, target: ReportStatusEnum, actor: User) -> None:
    allowed_next = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed_next:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transition interdite: {current} -> {target}",
        )
    allowed_roles = ROLE_STATUS_GUARD.get(target, set())
    if actor.role not in allowed_roles and actor.role != RoleEnum.NATIONAL:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role non autorise pour cette transition")
