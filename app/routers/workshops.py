from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Skill, Workshop
from ..templating import templates
from ..services import find_enrollment

router = APIRouter()

@router.get("/")
def catalog(request: Request, skill: str = "", fmt: str = "", free: str = "",
            db: Session = Depends(get_db), user=Depends(current_user)):
    stmt = (select(Workshop)
            .where(Workshop.starts_at >= datetime.now())
            .order_by(Workshop.starts_at))
    skill_id = int(skill) if skill.isdigit() else None
    if skill_id:
        stmt = stmt.where(Workshop.skills.any(Skill.id == skill_id))
    if fmt in ("online", "offline"):
        stmt = stmt.where(Workshop.format == fmt)
    if free:
        stmt = stmt.where(Workshop.price == 0)
    return templates.TemplateResponse(request, "index.html", {
        "user": user,
        "workshops": db.scalars(stmt).all(),
        "skills": db.scalars(select(Skill).order_by(Skill.name)).all(),
        "skill_id": skill_id, "fmt": fmt, "free": bool(free)})

@router.get("/workshops/new")
def new_form(request: Request, db: Session = Depends(get_db),
             user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    if not user.mentor_profile:
        return RedirectResponse("/profile", status_code=303)
    skills = db.scalars(select(Skill).order_by(Skill.name)).all()
    return templates.TemplateResponse(request, "workshop_form.html", {
        "user": user, "skills": skills, "error": None})

@router.post("/workshops")
def create(request: Request, title: str = Form(...),
           description: str = Form(""), program: str = Form(""),
           requirements: str = Form(""), starts_at: str = Form(...),
           duration_min: int = Form(60), max_participants: int = Form(10),
           format: str = Form("online"), price: int = Form(0),
           skill_ids: list[int] = Form([]),
           db: Session = Depends(get_db), user=Depends(current_user)):
    if not user:
        return RedirectResponse("/login", status_code=303)
    if not user.mentor_profile:
        return RedirectResponse("/profile", status_code=303)

    try:
        start = datetime.fromisoformat(starts_at)
    except ValueError:
        start = None
    error = None
    if start is None:
        error = "Укажите дату и время"
    elif start < datetime.now():
        error = "Дата воркшопа должна быть в будущем"
    elif max_participants < 1 or duration_min < 15:
        error = "Мест должно быть не меньше 1, длительность не меньше 15 минут"
    if error:
        skills = db.scalars(select(Skill).order_by(Skill.name)).all()
        return templates.TemplateResponse(request, "workshop_form.html", {
            "user": user, "skills": skills, "error": error}, status_code=400)

    workshop = Workshop(
        mentor_id=user.id, title=title.strip(), description=description.strip(),
        program=program.strip(), requirements=requirements.strip(),
        starts_at=start, duration_min=duration_min,
        max_participants=max_participants,
        format=format if format in ("online", "offline") else "online",
        price=max(0, price))
    workshop.skills = list(db.scalars(
        select(Skill).where(Skill.id.in_(skill_ids))).all())
    db.add(workshop)
    db.commit()
    return RedirectResponse(f"/workshops/{workshop.id}", status_code=303)

@router.get("/workshops/{workshop_id}")
def detail(request: Request, workshop_id: int, db: Session = Depends(get_db),
           user=Depends(current_user)):
    workshop = db.get(Workshop, workshop_id)
    if not workshop:
        raise HTTPException(status_code=404, detail="Воркшоп не найден")
    my = None
    position = None
    if user:
        my = find_enrollment(db, workshop.id, user.id)
        if my and my.status == "cancelled":
            my = None
        if my and my.status == "waitlist":
            position = 1 + sum(
                1 for e in workshop.enrollments
                if e.status == "waitlist" and e.created_at < my.created_at)

    skill_ids = [s.id for s in workshop.skills]
    similar = db.scalars(
        select(Workshop)
        .where(Workshop.id != workshop.id,
               Workshop.starts_at >= datetime.now(),
               Workshop.skills.any(Skill.id.in_(skill_ids)))
        .order_by(Workshop.starts_at).limit(3)).all()

    return templates.TemplateResponse(request, "workshop_detail.html", {
        "user": user, "w": workshop, "my": my, "position": position,
        "similar": similar})