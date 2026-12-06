from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


def now_utc():
    return datetime.now(timezone.utc)


class JobSearchPreference(Base):
    __tablename__ = "job_search_preferences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    work_arrangements: Mapped[list] = mapped_column(JSON, default=lambda: ["remote"])
    locations: Mapped[list] = mapped_column(JSON, default=lambda: ["Worldwide"])
    employment_types: Mapped[list] = mapped_column(JSON, default=lambda: ["full-time", "contract"])
    seniority_levels: Mapped[list] = mapped_column(JSON, default=lambda: ["senior", "lead", "staff", "principal", "architect"])
    minimum_salary: Mapped[str | None] = mapped_column(String(80), nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(8), default="USD")
    visa_sponsorship: Mapped[str] = mapped_column(String(30), default="preferred")
    allow_unknown_eligibility: Mapped[bool] = mapped_column(Boolean, default=True)
    search_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    frequency: Mapped[str] = mapped_column(String(20), default="daily")
    schedule_time: Mapped[str] = mapped_column(String(5), default="09:00")
    schedule_weekday: Mapped[int] = mapped_column(Integer, default=0)  # Monday=0
    schedule_monthday: Mapped[int] = mapped_column(Integer, default=1)
    timezone: Mapped[str] = mapped_column(String(80), default="Asia/Kolkata")
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)


class SearchRun(Base):
    __tablename__ = "search_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    trigger: Mapped[str] = mapped_column(String(20), default="manual")
    status: Mapped[str] = mapped_column(String(20), default="running")
    inserted: Mapped[int] = mapped_column(Integer, default=0)
    updated: Mapped[int] = mapped_column(Integer, default=0)
    unchanged: Mapped[int] = mapped_column(Integer, default=0)
    matched: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
