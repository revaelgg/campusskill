from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import User
from ..security import hash_password, verify_password
from ..templating import templates

router = APIRouter()

@router.get("/")
def index(request: Request, user=Depends(current_user)):
    return templates.TemplateResponse(request, "index.html", {"user": user})

@router.get("/register")
def register_form(request: Request, user=Depends(current_user)):
    return templates.TemplateResponse(
        request, "register.html", {"user": user, "error": None})

@router.post("/register")
def register(request: Request, name: str = Form(...), email: str = Form(...),
             password: str = Form(...), db: Session = Depends(get_db)):
    email = email.strip().lower()
    error = None
    if len(password) < 6:
        error = "Пароль должен быть не короче 6 символов"
    elif db.scalar(select(User).where(User.email == email)):
        error = "Пользователь с такой почтой уже есть"
    if error:
        return templates.TemplateResponse(
            request, "register.html", {"user": None, "error": error},
            status_code=400)
    user = User(name=name.strip(), email=email,
                password_hash=hash_password(password))
    db.add(user)
    db.commit()
    request.session["user_id"] = user.id
    return RedirectResponse("/profile", status_code=303)

@router.get("/login")
def login_form(request: Request, user=Depends(current_user)):
    return templates.TemplateResponse(
        request, "login.html", {"user": user, "error": None})

@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...),
          db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request, "login.html",
            {"user": None, "error": "Неверная почта или пароль"},
            status_code=400)
    request.session["user_id"] = user.id
    return RedirectResponse("/profile", status_code=303)

@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)