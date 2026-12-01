from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

def current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    user_id = request.session.get("user_id")
    return db.get(User, user_id) if user_id else None