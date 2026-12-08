from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    LessonProgress,
    LessonProgressStatus,
    PaymentStatus,
    PaymentType,
)
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel, LessonProgressModel


def map_to_domain(orm: CourseEnrollmentModel) -> CourseEnrollment:
    return CourseEnrollment(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        course_id=orm.course_id,
        student_id=orm.student_id,
        enrollment_status=EnrollmentStatus(orm.enrollment_status),
        payment_status=PaymentStatus(orm.payment_status),
        payment_type=PaymentType(orm.payment_type),
        promo_used=orm.promo_used,
        price_id=orm.price_id,
        currency=orm.currency,
        unit_price=orm.unit_price,
        discount_amount=orm.discount_amount,
        vat_amount=orm.vat_amount,
        tax_amount=orm.tax_amount,
        service_charge_amount=orm.service_charge_amount,
        total_amount=orm.total_amount,
        expires_at=orm.expires_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_to_persistence(entity: CourseEnrollment) -> CourseEnrollmentModel:
    return CourseEnrollmentModel(
        id=entity.id,
        uuid=entity.uuid,
        course_id=entity.course_id,
        student_id=entity.student_id,
        enrollment_status=entity.enrollment_status.value,
        payment_status=entity.payment_status.value,
        payment_type=entity.payment_type.value,
        promo_used=entity.promo_used,
        price_id=entity.price_id,
        currency=entity.currency,
        unit_price=entity.unit_price,
        discount_amount=entity.discount_amount,
        vat_amount=entity.vat_amount,
        tax_amount=entity.tax_amount,
        service_charge_amount=entity.service_charge_amount,
        total_amount=entity.total_amount,
        expires_at=entity.expires_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
    )


def map_progress_to_domain(orm: LessonProgressModel) -> LessonProgress:
    return LessonProgress(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        enrollment_id=orm.enrollment_id,
        lesson_key=orm.lesson_key,
        status=LessonProgressStatus(orm.status),
        completed_at=orm.completed_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )
