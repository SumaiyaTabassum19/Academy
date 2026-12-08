from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType
from app.modules.course_category.infrastructure.persistence.models import CourseCategoryModel


def map_to_domain(orm_model: CourseCategoryModel) -> CourseCategory:
    return CourseCategory(
        id=orm_model.id,
        uuid=str(orm_model.uuid) if orm_model.uuid else None,
        name=orm_model.name,
        slug=orm_model.slug,
        type=CourseCategoryType(orm_model.type),
        description=orm_model.description,
        parent_id=orm_model.parent_id,
        created_at=orm_model.created_at,
        updated_at=orm_model.updated_at,
    )


def map_to_persistence(entity: CourseCategory) -> CourseCategoryModel:
    return CourseCategoryModel(
        id=entity.id,
        uuid=entity.uuid,
        name=entity.name,
        slug=entity.slug,
        type=entity.type.value,
        description=entity.description,
        parent_id=entity.parent_id,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
