from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User


def create_notification(db: Session, *, user_id: int, notif_type: str, payload: dict) -> Notification:
    notif = Notification(user_id=user_id, notif_type=notif_type, payload=payload)
    db.add(notif)
    return notif


def notify_users(db: Session, *, users: list[User], notif_type: str, payload: dict) -> None:
    for user in users:
        create_notification(db, user_id=user.id, notif_type=notif_type, payload=payload)
