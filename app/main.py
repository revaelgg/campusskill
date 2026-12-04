from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from . import models
from .database import Base, SessionLocal, engine
from .routers import auth, profile, workshops, enrollments, cabinet
from .seed import seed_skills

Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    seed_skills(db)

app = FastAPI(title="CampusSkill")
app.add_middleware(SessionMiddleware, secret_key="change-me-in-production")
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(workshops.router)
app.include_router(enrollments.router)
app.include_router(cabinet.router)

@app.get("/health")
def health():
    return {"status": "ok"}