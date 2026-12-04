from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Workshop
from ..services import EnrollmentError, cancel, enroll, find_enrollment
from ..templating import templates

router = APIRouter()

def get_workshop(db: Session, workshop_id: int) -> Workshop:
    workshop = db.get(Workshop, workshop_id)
    if not workshop:
        raise HTTPException(status_code=404, detail="Воркшоп не найден")
    return workshop

@router.get("/workshops/{workshop_id}/enroll")
def confirm_page(request: Request, workshop_id: int,
                 db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    workshop = get_workshop(db, workshop_id)
    return templates.TemplateResponse(request, "enroll_confirm.html", {
        "user": user, "w": workshop, "error": None})

@router.post("/workshops/{workshop_id}/enroll")
def enroll_post(request: Request, workshop_id: int,
                db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    workshop = get_workshop(db, workshop_id)
    try:
        enroll(db, workshop, user)
    except EnrollmentError as e:
        return templates.TemplateResponse(request, "enroll_confirm.html", {
            "user": user, "w": workshop, "error": str(e)}, status_code=400)
    return RedirectResponse(f"/workshops/{workshop_id}", status_code=303)

@router.post("/workshops/{workshop_id}/cancel")
def cancel_post(workshop_id: int, db: Session = Depends(get_db),
                user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    enrollment = find_enrollment(db, workshop_id, user.id)
    if enrollment:
        try:
            cancel(db, enrollment)
        except EnrollmentError:
            pass
    return RedirectResponse(f"/workshops/{workshop_id}", status_code=303)