from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Enrollment, Workshop
from ..services import (EnrollmentError, ReviewError, add_review,
                        set_attendance)
from ..templating import templates

router = APIRouter()

@router.get("/my")
def my_cabinet(request: Request, msg: str = "", user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    now = datetime.now()
    rows = sorted(user.enrollments, key=lambda e: e.workshop.starts_at)
    upcoming = [e for e in rows if e.status in ("confirmed", "waitlist")
                and e.workshop.starts_at >= now]
    history = [e for e in rows if e.status in ("confirmed", "attended")
               and e.workshop.starts_at < now]

    progress: dict[str, int] = {}
    for e in rows:
        if e.status == "attended":
            for s in e.workshop.skills:
                progress[s.name] = progress.get(s.name, 0) + 1

    return templates.TemplateResponse(request, "my.html", {
        "user": user, "upcoming": upcoming, "history": history,
        "my_reviews": {r.workshop_id: r for r in user.reviews},
        "progress": progress, "msg": msg})

@router.get("/mentor")
def mentor_cabinet(request: Request, msg: str = "", user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    mentor = user.mentor_profile
    if not mentor:
        return RedirectResponse("/profile", status_code=303)
    workshops = sorted(mentor.workshops, key=lambda w: w.starts_at, reverse=True)
    return templates.TemplateResponse(request, "mentor.html", {
        "user": user, "mentor": mentor, "workshops": workshops,
        "now": datetime.now(), "msg": msg})

@router.post("/mentor/attendance/{enrollment_id}")
def attendance(enrollment_id: int, present: str = Form(...),
               db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    enrollment = db.get(Enrollment, enrollment_id)
    if not enrollment or enrollment.workshop.mentor_id != user.id:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    try:
        set_attendance(db, enrollment, present == "1")
    except EnrollmentError as e:
        return RedirectResponse("/mentor?msg=" + quote(str(e)), status_code=303)
    return RedirectResponse("/mentor", status_code=303)

@router.post("/workshops/{workshop_id}/review")
def review(workshop_id: int, rating: int = Form(...), text: str = Form(""),
           db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    workshop = db.get(Workshop, workshop_id)
    if not workshop:
        raise HTTPException(status_code=404, detail="Воркшоп не найден")
    try:
        add_review(db, workshop, user, rating, text)
    except ReviewError as e:
        return RedirectResponse("/my?msg=" + quote(str(e)), status_code=303)
    return RedirectResponse("/my", status_code=303)

@router.get("/notifications")
def notifications(request: Request, db: Session = Depends(get_db),
                  user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    items = sorted(user.notifications, key=lambda n: n.created_at, reverse=True)
    unread = {n.id for n in items if not n.is_read}
    response = templates.TemplateResponse(request, "notifications.html", {
        "user": user, "items": items, "unread": unread})
    for n in items:
        n.is_read = True
    db.commit()
    return response