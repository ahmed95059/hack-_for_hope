from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def _jsonify(payload: Any) -> Any:
    if payload is None:
        return None
    if isinstance(payload, dict):
        out = {}
        for key, value in payload.items():
            out[key] = _jsonify(value)
        return out
    if isinstance(payload, list):
        return [_jsonify(x) for x in payload]
    if hasattr(payload, "value"):
        return payload.value
    return payload


def log_event(
    db: Session,
    *,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str,
    before_state: Any = None,
    after_state: Any = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    event = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_state=_jsonify(before_state),
        after_state=_jsonify(after_state),
        ip_address=ip_address,
        user_agent=user_agent,
        created_at=datetime.now(timezone.utc),
    )
    db.add(event)
    return event
