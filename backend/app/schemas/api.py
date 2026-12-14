from pydantic import BaseModel, EmailStr, Field, HttpUrl
from typing import Any

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class JobCreate(BaseModel):
    source: str = "manual"
    source_job_id: str | None = None
    title: str
    company: str
    location: str = "Unspecified"
    remote_type: str = "unknown"
    description: str
    url: str
    salary_text: str | None = None
    employment_type: str | None = None

class JobOut(BaseModel):
    id: int
    title: str
    company: str
    location: str
    remote_type: str
    description: str
    url: str
    salary_text: str | None
    employment_type: str | None
    class Config: from_attributes = True

class JobDiscoveryRequest(BaseModel):
    sources: list[str] = Field(default_factory=lambda: ["remoteok", "arbeitnow"])
    max_results: int = Field(default=300, ge=1, le=500)

class MatchRequest(BaseModel):
    resume_id: int
    job_ids: list[int] | None = None

class MatchOut(BaseModel):
    job_id: int
    score: float
    breakdown: dict[str, float]
    explanation: str

class DraftRequest(BaseModel):
    resume_id: int
    job_id: int


class PreferencesUpdate(BaseModel):
    work_arrangements: list[str] = Field(default_factory=lambda: ["remote"])
    locations: list[str] = Field(default_factory=lambda: ["Worldwide"])
    employment_types: list[str] = Field(default_factory=lambda: ["full-time", "contract"])
    seniority_levels: list[str] = Field(default_factory=lambda: ["senior", "lead", "staff", "principal", "architect"])
    minimum_salary: str | None = None
    salary_currency: str = "USD"
    visa_sponsorship: str = "preferred"
    allow_unknown_eligibility: bool = True
    search_enabled: bool = True
    frequency: str = "daily"
    schedule_time: str = "09:00"
    schedule_weekday: int = Field(default=0, ge=0, le=6)
    schedule_monthday: int = Field(default=1, ge=1, le=28)
    timezone: str = "Asia/Kolkata"


class DraftUpdate(BaseModel):
    tailored_summary: str = Field(min_length=1)
    cover_letter: str = Field(min_length=1)
    tailored_resume: str = Field(default="")
    application_checklist: dict[str, bool] = Field(default_factory=dict)


class ProfileUpdate(BaseModel):
    headline: str = Field(default="", max_length=200)
    seniority: str | None = Field(default=None, max_length=60)
    years_experience: int | None = Field(default=None, ge=0, le=60)
    summary: str = Field(default="", max_length=4000)
    skills: list[str] = Field(default_factory=list, max_length=100)
    domains: list[str] = Field(default_factory=list, max_length=50)
    roles: list[str] = Field(default_factory=list, max_length=20)
    locations: list[str] = Field(default_factory=list, max_length=50)
    achievements: list[str] = Field(default_factory=list, max_length=50)
