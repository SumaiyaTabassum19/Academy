from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType


class CreateCourseCategoryRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200, description="Category name. Must be unique.")
    description: str | None = Field(default=None, max_length=1000, description="Optional description.")
    type: CourseCategoryType = Field(
        default=CourseCategoryType.ACADEMIC, description="Which service line this category belongs to."
    )
    parent_uuid: str | None = Field(default=None, description="Parent category, for a subcategory.")


class UpdateCourseCategoryRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200, description="New category name.")
    description: str | None = Field(
        default=None, max_length=1000, description="New description. Send empty string to clear."
    )
    type: CourseCategoryType | None = Field(default=None, description="Move to the other service line.")
    parent_uuid: str | None | object = Field(
        default="UNSET", description="New parent. Send null to make this a root; omit to leave the parent alone."
    )


class CourseCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None
    uuid: str
    name: str
    slug: str
    type: str
    description: str | None
    parent_id: int | None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, category: CourseCategory) -> CourseCategoryResponse:
        return cls(
            id=category.id,
            uuid=category.uuid or "",
            name=category.name,
            slug=category.slug,
            type=category.type.value,
            description=category.description,
            parent_id=category.parent_id,
            created_at=category.created_at,
            updated_at=category.updated_at,
        )


CourseCategoryListResponse = PaginatedResponse[CourseCategoryResponse]
