from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Enrollment, Review, User, Workshop
from .notifications import notify 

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
            notify(db, next_in_line.user_id, workshop, "promoted",
                   f"Освободилось место на «{workshop.title}»: вы записаны")
    db.commit()

class ReviewError(Exception):
    pass

def set_attendance(db: Session, enrollment: Enrollment, present: bool) -> None:
    workshop = enrollment.workshop
    if workshop.starts_at > datetime.now():
        raise EnrollmentError("Воркшоп ещё не начался")
    if enrollment.status not in ("confirmed", "attended"):
        raise EnrollmentError("Отметить можно только подтверждённых участников")
    has_review = db.scalar(select(Review).where(
        Review.workshop_id == workshop.id,
        Review.user_id == enrollment.user_id))
    if not present and has_review:
        raise EnrollmentError("Участник уже оставил отзыв, отметку снять нельзя")
    enrollment.status = "attended" if present else "confirmed"
    db.commit()

def add_review(db: Session, workshop: Workshop, user: User,
               rating: int, text: str) -> None:
    enrollment = find_enrollment(db, workshop.id, user.id)
    if not enrollment or enrollment.status != "attended":
        raise ReviewError("Отзыв можно оставить только после посещения воркшопа")
    if not 1 <= rating <= 5:
        raise ReviewError("Оценка должна быть от 1 до 5")
    exists = db.scalar(select(Review).where(
        Review.workshop_id == workshop.id, Review.user_id == user.id))
    if exists:
        raise ReviewError("Вы уже оставили отзыв")
    db.add(Review(workshop_id=workshop.id, user_id=user.id,
                  rating=rating, text=text.strip()))
    db.commit()