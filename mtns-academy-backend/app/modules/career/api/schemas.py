from datetime import date, datetime
from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator


class CareerJobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    slug: str | None = Field(default=None, max_length=250)
    department: str = Field(min_length=2, max_length=200)
    employment_type: str = Field(min_length=2, max_length=80)
    location: str = Field(min_length=2, max_length=200)
    workplace_type: str = Field(default="onsite", max_length=50)
    salary_range: str | None = Field(default=None, max_length=150)
    summary: str = Field(min_length=10, max_length=1000)
    description: str = Field(min_length=10)
    responsibilities: str = Field(min_length=10)
    requirements: str = Field(min_length=10)
    benefits: str | None = None
    application_deadline: date | None = None
    status: str = "draft"


class CareerJobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=300)
    slug: str | None = Field(default=None, max_length=250)
    department: str | None = Field(default=None, max_length=200)
    employment_type: str | None = Field(default=None, max_length=80)
    location: str | None = Field(default=None, max_length=200)
    workplace_type: str | None = Field(default=None, max_length=50)
    salary_range: str | None = Field(default=None, max_length=150)
    summary: str | None = Field(default=None, max_length=1000)
    description: str | None = None
    responsibilities: str | None = None
    requirements: str | None = None
    benefits: str | None = None
    application_deadline: date | None = None
    status: str | None = None


class CareerApplicationReview(BaseModel):
    status: str
    admin_notes: str | None = Field(default=None, max_length=10000)


class PublicCareerJob(BaseModel):
    uuid: str
    slug: str
    title: str
    department: str
    employment_type: str
    location: str
    workplace_type: str
    salary_range: str | None
    summary: str
    description: str
    responsibilities: str
    requirements: str
    benefits: str | None
    application_deadline: date | None
    status: str
    created_at: datetime


class PublicCareerJobList(BaseModel):
    items: list[PublicCareerJob]
    total: int
    offset: int
    limit: int


class CareerApplicationInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str = Field(min_length=5, max_length=40)
    portfolio_url: str | None = Field(default=None, max_length=1000)
    cover_letter: str = Field(min_length=10, max_length=5000)

    @field_validator("full_name", "phone", "cover_letter")
    @classmethod
    def strip_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()