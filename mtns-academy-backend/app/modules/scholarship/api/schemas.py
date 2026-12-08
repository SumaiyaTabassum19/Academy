from datetime import date
from pydantic import BaseModel


class ScholarshipFaq(BaseModel):
    question: str
    answer: str


class PublicScholarshipResponse(BaseModel):
    uuid: str
    slug: str
    title: str
    provider: str
    country: str
    summary: str
    description: str | None = None
    funding_type: str
    degree_levels: list[str]
    eligible_nationalities: list[str]
    fields_of_study: list[str]
    deadline: date | None = None
    start_date: date | None = None
    benefits: list[str]
    eligibility: list[str]
    required_documents: list[str]
    application_steps: list[str]
    faqs: list[ScholarshipFaq]
    application_url: str | None = None
    official_url: str | None = None
    is_featured: bool


class PublicScholarshipListResponse(BaseModel):
    items: list[PublicScholarshipResponse]
    total: int
    offset: int
    limit: int
