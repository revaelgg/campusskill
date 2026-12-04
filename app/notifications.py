from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Notification, Workshop

def notify(db: Session, user_id: int, workshop: Workshop,
           kind: str, text: str) -> bool:
    exists = db.scalar(select(Notification).where(
        Notification.user_id == user_id,
        Notification.workshop_id == workshop.id,
        Notification.kind == kind))
    if exists:
        return False
    db.add(Notification(user_id=user_id, workshop_id=workshop.id,
                        kind=kind, text=text))
    return True

def send_due_reminders(db: Session) -> int:
    now = datetime.now()
    workshops = db.scalars(select(Workshop).where(
        Workshop.starts_at > now,
        Workshop.starts_at <= now + timedelta(hours=24))).all()
    created = 0
    for w in workshops:
        for e in w.enrollments:
            if e.status == "confirmed":
                text = (f"Напоминание: «{w.title}» начнётся "
                        f"{w.starts_at:%d.%m в %H:%M}")
                if notify(db, e.user_id, w, "reminder", text):
                    created += 1
    db.commit()
    return created