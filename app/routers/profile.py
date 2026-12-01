from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import MentorProfile, Skill
from ..templating import templates

router = APIRouter()

@router.get("/profile")
def profile(request: Request, db: Session = Depends(get_db),
            user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    skills = db.scalars(select(Skill).order_by(Skill.name)).all()
    return templates.TemplateResponse(request, "profile.html", {
        "user": user, "skills": skills,
        "saved": request.query_params.get("saved")})

@router.post("/profile/mentor")
def save_mentor(experience: str = Form(""), format: str = Form("both"),
                price: int = Form(0), skill_ids: list[int] = Form([]),
                db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    mentor = user.mentor_profile or MentorProfile(user_id=user.id)
    mentor.experience = experience.strip()
    mentor.format = format if format in ("online", "offline", "both") else "both"
    mentor.price = max(0, price)
    mentor.skills = list(db.scalars(
        select(Skill).where(Skill.id.in_(skill_ids))).all())
    db.add(mentor)
    db.commit()
    return RedirectResponse("/profile?saved=1", status_code=303)