from datetime import datetime
from typing import Optional

from sqlalchemy import (Column, DateTime, ForeignKey, String, Table, Text,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

mentor_skills = Table(
    "mentor_skills", Base.metadata,
    Column("mentor_id", ForeignKey("mentor_profiles.user_id"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id"), primary_key=True),
)

workshop_skills = Table(
    "workshop_skills", Base.metadata,
    Column("workshop_id", ForeignKey("workshops.id"), primary_key=True),
    Column("skill_id", ForeignKey("skills.id"), primary_key=True),
)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    mentor_profile: Mapped[Optional["MentorProfile"]] = relationship(back_populates="user")
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="user")
    reviews: Mapped[list["Review"]] = relationship(back_populates="user")
    notifications: Mapped[list["Notification"]] = relationship()

    @property
    def unread_count(self) -> int:
        return sum(1 for n in self.notifications if not n.is_read)

class MentorProfile(Base):
    __tablename__ = "mentor_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    experience: Mapped[str] = mapped_column(Text, default="")
    format: Mapped[str] = mapped_column(String(20), default="both")  # online/offline/both
    price: Mapped[int] = mapped_column(default=0)  # 0 = бесплатно
    user: Mapped[User] = relationship(back_populates="mentor_profile")
    workshops: Mapped[list["Workshop"]] = relationship(back_populates="mentor")
    skills: Mapped[list["Skill"]] = relationship(secondary=mentor_skills)

    @property
    def reviews_count(self) -> int:
        return sum(len(w.reviews) for w in self.workshops)

    @property
    def rating(self) -> float | None:
        ratings = [r.rating for w in self.workshops for r in w.reviews]
        return round(sum(ratings) / len(ratings), 1) if ratings else None

class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)

class Workshop(Base):
    __tablename__ = "workshops"
    id: Mapped[int] = mapped_column(primary_key=True)
    mentor_id: Mapped[int] = mapped_column(ForeignKey("mentor_profiles.user_id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    program: Mapped[str] = mapped_column(Text, default="")
    requirements: Mapped[str] = mapped_column(Text, default="")
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    duration_min: Mapped[int] = mapped_column(default=60)
    max_participants: Mapped[int] = mapped_column(default=10)
    format: Mapped[str] = mapped_column(String(20), default="online")
    price: Mapped[int] = mapped_column(default=0)
    mentor: Mapped[MentorProfile] = relationship(back_populates="workshops")
    skills: Mapped[list[Skill]] = relationship(secondary=workshop_skills)
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="workshop")
    reviews: Mapped[list["Review"]] = relationship(back_populates="workshop")
    
    @property
    def confirmed_count(self) -> int:
        return sum(1 for e in self.enrollments
                   if e.status in ("confirmed", "attended"))

    @property
    def free_spots(self) -> int:
        return self.max_participants - self.confirmed_count

    @property
    def avg_rating(self) -> float | None:
        if not self.reviews:
            return None
        return round(sum(r.rating for r in self.reviews) / len(self.reviews), 1)

class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("workshop_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    workshop_id: Mapped[int] = mapped_column(ForeignKey("workshops.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="confirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    workshop: Mapped[Workshop] = relationship(back_populates="enrollments")
    user: Mapped[User] = relationship(back_populates="enrollments")

class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("workshop_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    workshop_id: Mapped[int] = mapped_column(ForeignKey("workshops.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    rating: Mapped[int]
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    workshop: Mapped[Workshop] = relationship(back_populates="reviews")
    user: Mapped[User] = relationship(back_populates="reviews")

class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("user_id", "workshop_id", "kind"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    workshop_id: Mapped[int] = mapped_column(ForeignKey("workshops.id"))
    kind: Mapped[str] = mapped_column(String(20))  # reminder / promoted
    text: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_read: Mapped[bool] = mapped_column(default=False)