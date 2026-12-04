import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from . import models
from .database import Base, SessionLocal, engine
from .notifications import send_due_reminders
from .routers import auth, cabinet, enrollments, profile, workshops
from .seed import seed_skills
from pathlib import Path
from fastapi.staticfiles import StaticFiles

Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    seed_skills(db)

def run_reminders() -> None:
    with SessionLocal() as db:
        send_due_reminders(db)

async def reminder_loop() -> None:
    while True:
        try:
            await asyncio.to_thread(run_reminders)
        except Exception as e:
            print("Reminder error:", e)
        await asyncio.sleep(60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(reminder_loop())
    yield
    task.cancel()

app = FastAPI(title="CampusSkill", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key="change-me-in-production")

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(workshops.router)
app.include_router(enrollments.router)
app.include_router(cabinet.router)

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"),
          name="static")

@app.get("/health")
def health():
    return {"status": "ok"}