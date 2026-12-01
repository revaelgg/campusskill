from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Skill

DEFAULT_SKILLS = ["Программирование", "Дизайн", "Языки", "Музыка",
                  "Кулинария", "Спорт", "Математика"]

def seed_skills(db: Session) -> None:
    if db.scalar(select(Skill).limit(1)):
        return
    db.add_all(Skill(name=n) for n in DEFAULT_SKILLS)
    db.commit()