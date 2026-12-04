from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Enrollment, User, Workshop

ACTIVE = ("confirmed", "waitlist")

class EnrollmentError(Exception):
    pass

def find_enrollment(db: Session, workshop_id: int, user_id: int):
    return db.scalar(select(Enrollment).where(
        Enrollment.workshop_id == workshop_id,
        Enrollment.user_id == user_id))

def enroll(db: Session, workshop: Workshop, user: User) -> Enrollment:
    if workshop.starts_at < datetime.now():
        raise EnrollmentError("Воркшоп уже начался")
    if workshop.mentor_id == user.id:
        raise EnrollmentError("Нельзя записаться на свой воркшоп")
    enrollment = find_enrollment(db, workshop.id, user.id)
    if enrollment and enrollment.status in ACTIVE:
        raise EnrollmentError("Вы уже записаны")

    status = "confirmed" if workshop.free_spots > 0 else "waitlist"
    if enrollment:
        # запись была отменена: возвращаем в конец очереди
        enrollment.status = status
        enrollment.created_at = datetime.now()
    else:
        enrollment = Enrollment(
            workshop_id=workshop.id, user_id=user.id, status=status)
        db.add(enrollment)
    db.commit()
    return enrollment

def cancel(db: Session, enrollment: Enrollment) -> None:
    if enrollment.status not in ACTIVE:
        raise EnrollmentError("Запись уже отменена")
    workshop = enrollment.workshop
    if workshop.starts_at < datetime.now():
        raise EnrollmentError("Воркшоп уже начался")

    was_confirmed = enrollment.status == "confirmed"
    enrollment.status = "cancelled"
    db.flush()
    if was_confirmed:
        next_in_line = db.scalar(
            select(Enrollment)
            .where(Enrollment.workshop_id == workshop.id,
                   Enrollment.status == "waitlist")
            .order_by(Enrollment.created_at))
        if next_in_line and workshop.free_spots > 0:
            next_in_line.status = "confirmed"
    db.commit()