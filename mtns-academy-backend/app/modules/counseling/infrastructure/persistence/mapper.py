from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking, CounselingSlot, SlotStatus
from app.modules.counseling.infrastructure.persistence.models import CounselingBookingModel, CounselingSlotModel


def map_slot_to_domain(orm: CounselingSlotModel) -> CounselingSlot:
    return CounselingSlot(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        instructor_id=orm.instructor_id,
        start_time=orm.start_time,
        end_time=orm.end_time,
        status=SlotStatus(orm.status),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
        package_id=orm.package_id,
        package_name=orm.package_name,
        duration_minutes=orm.duration_minutes,
        price=orm.price,
        currency=orm.currency,
        session_mode=orm.session_mode,
        meeting_url=orm.meeting_url,
        venue_address=orm.venue_address,
        payment_flow=orm.payment_flow,
    )


def map_slot_to_persistence(entity: CounselingSlot) -> CounselingSlotModel:
    return CounselingSlotModel(
        id=entity.id,
        uuid=entity.uuid,
        instructor_id=entity.instructor_id,
        start_time=entity.start_time,
        end_time=entity.end_time,
        status=entity.status.value,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
        package_id=entity.package_id,
        package_name=entity.package_name,
        duration_minutes=entity.duration_minutes,
        price=entity.price,
        currency=entity.currency,
        session_mode=entity.session_mode,
        meeting_url=entity.meeting_url,
        venue_address=entity.venue_address,
        payment_flow=entity.payment_flow,
    )


def map_booking_to_domain(orm: CounselingBookingModel) -> CounselingBooking:
    return CounselingBooking(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        slot_id=orm.slot_id,
        student_id=orm.student_id,
        status=BookingStatus(orm.status),
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
        payment_flow=orm.payment_flow,
        payment_status=orm.payment_status,
    )


def map_booking_to_persistence(entity: CounselingBooking) -> CounselingBookingModel:
    return CounselingBookingModel(
        id=entity.id,
        uuid=entity.uuid,
        slot_id=entity.slot_id,
        student_id=entity.student_id,
        status=entity.status.value,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
        payment_flow=entity.payment_flow,
        payment_status=entity.payment_status,
    )
