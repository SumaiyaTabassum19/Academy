import uuid as uuid_lib

from app.core.money import Currency
from app.modules.course.domain.entities import Course, CoursePrice, CourseStatus
from app.modules.course.infrastructure.persistence.models import CourseModel, CoursePriceModel


def map_to_domain(orm: CourseModel) -> Course:
    return Course(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        name=orm.name,
        slug=orm.slug,
        description=orm.description,
        category_ids=[c.id for c in orm.categories],
        category_names=[c.name for c in orm.categories],
        instructor=orm.instructor,
        created_by=orm.created_by,
        teaching_assistant=orm.teaching_assistant,
        content=orm.content,
        duration=orm.duration,
        demo_video_url=orm.demo_video_url,
        published_at=orm.published_at,
        is_published=orm.is_published,
        status=CourseStatus(orm.status),
        instructor_revenue_share=orm.instructor_revenue_share,
        meta=orm.meta,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def map_to_persistence(entity: Course) -> CourseModel:
    return CourseModel(
        id=entity.id,
        uuid=entity.uuid,
        name=entity.name,
        slug=entity.slug,
        description=entity.description,
        instructor=entity.instructor,
        created_by=entity.created_by,
        teaching_assistant=entity.teaching_assistant,
        content=entity.content,
        duration=entity.duration,
        demo_video_url=entity.demo_video_url,
        published_at=entity.published_at,
        is_published=entity.is_published,
        status=entity.status.value if entity.status else "draft",
        instructor_revenue_share=entity.instructor_revenue_share,
        meta=entity.meta,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def map_price_to_domain(orm: CoursePriceModel) -> CoursePrice:
    return CoursePrice(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        course_id=orm.course_id,
        currency=Currency(orm.currency),
        actual_price=orm.actual_price,
        discount_price=orm.discount_price,
        vat_percent=orm.vat_percent,
        tax_percent=orm.tax_percent,
        service_charge=orm.service_charge,
        is_active=orm.is_active,
        effective_from=orm.effective_from,
        effective_to=orm.effective_to,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_price_to_persistence(entity: CoursePrice) -> CoursePriceModel:
    orm = CoursePriceModel(
        course_id=entity.course_id,
        currency=entity.currency.value,
        actual_price=entity.actual_price,
        discount_price=entity.discount_price,
        vat_percent=entity.vat_percent,
        tax_percent=entity.tax_percent,
        service_charge=entity.service_charge,
        is_active=entity.is_active,
        effective_to=entity.effective_to,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        orm.uuid = uuid_lib.UUID(entity.uuid)
    if entity.effective_from is not None:
        orm.effective_from = entity.effective_from
    return orm
