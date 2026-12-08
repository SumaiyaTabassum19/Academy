"""Turning domain events into notifications.

Handlers open their own session and commit separately, following the pattern in
``app/modules/otp/infrastructure/event_handlers.py``. That is acceptable here
precisely because it is *not* acceptable for money: losing a receipt is
recoverable, granting free course access is not â€” which is why payment
activation stays inline and only the messaging hangs off the event.

Every handler carries a ``dedupe_key`` so a replayed event cannot send a second
copy of the same message.
"""

import logging
from collections.abc import Awaitable, Callable

from app.core.database import AsyncSessionLocal
from app.modules.counseling.domain.events import (
    CounselingBookingApprovedEvent,
    CounselingBookingRejectedEvent,
    CounselingBookingRequestedEvent,
)
from app.modules.notification.domain.entities import NotificationChannel
from app.modules.notification.infrastructure.persistence.repository import SQLAlchemyNotificationRepository
from app.modules.notification.use_cases.dispatch import NotificationDispatcher
from app.modules.payment.domain.events import PaymentFailedEvent, PaymentSucceededEvent, RefundProcessedEvent
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository

logger = logging.getLogger(__name__)


async def _queue_and_send(
    recipient_id: int,
    channels: tuple[NotificationChannel, ...],
    type: str,
    title: str,
    body: str,
    payload: dict[str, object],
    dedupe_key: str,
) -> None:
    """Write one notification per channel, then attempt delivery.

    Wrapped so a messaging failure can never surface in the request that
    published the event.
    """
    try:
        async with AsyncSessionLocal() as session:
            dispatcher = NotificationDispatcher(
                repo=SQLAlchemyNotificationRepository(session), user_repo=SQLAlchemyUserRepository(session)
            )
            queued = []
            for channel in channels:
                result = await dispatcher.queue(
                    recipient_id=recipient_id,
                    channel=channel,
                    type=type,
                    title=title,
                    body=body,
                    payload=payload,
                    dedupe_key=f"{dedupe_key}:{channel.value}",
                )
                if result is not None:
                    queued.append(result.notification)
            await session.commit()

            for notification in queued:
                await dispatcher.deliver(notification)
            await session.commit()
    except Exception:
        logger.exception("Could not queue %s notifications for user %s", type, recipient_id)


def create_payment_succeeded_handler() -> Callable[[PaymentSucceededEvent], Awaitable[None]]:
    async def handler(event: PaymentSucceededEvent) -> None:
        is_counseling = event.counseling_booking_id is not None

        await _queue_and_send(
            recipient_id=event.user_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL, NotificationChannel.SMS),
            type="counseling.payment.succeeded" if is_counseling else "payment.succeeded",
            title="Counselling payment received" if is_counseling else "Payment received",
            body=(
                f"We have received your counselling payment of {event.amount} {event.currency}. "
                "Your booking payment is complete. Check your dashboard for booking status."
                if is_counseling
                else f"We have received your payment of {event.amount} {event.currency}. Your course is now available."
            ),
            payload={
                "payment_uuid": event.payment_uuid,
                "enrollment_id": event.enrollment_id,
                "counseling_booking_id": event.counseling_booking_id,
            },
            dedupe_key=f"payment.succeeded:{event.payment_uuid}",
        )

    return handler

def create_payment_failed_handler() -> Callable[[PaymentFailedEvent], Awaitable[None]]:
    async def handler(event: PaymentFailedEvent) -> None:
        is_counseling = event.counseling_booking_id is not None

        await _queue_and_send(
            recipient_id=event.user_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL),
            type="counseling.payment.failed" if is_counseling else "payment.failed",
            title="Counselling payment was not completed" if is_counseling else "Payment did not go through",
            body=(
                "Your counselling payment was not completed. Your booking remains unpaid. "
                "You can try again from your dashboard."
                if is_counseling
                else "Your payment was not completed. No money has been taken. You can try again."
            ),
            payload={
                "payment_uuid": event.payment_uuid,
                "failure_code": event.failure_code or "",
                "counseling_booking_id": event.counseling_booking_id,
            },
            dedupe_key=f"payment.failed:{event.payment_uuid}",
        )

    return handler

def create_refund_processed_handler() -> Callable[[RefundProcessedEvent], Awaitable[None]]:
    async def handler(event: RefundProcessedEvent) -> None:
        fully = event.fully_refunded
        is_counseling = event.counseling_booking_id is not None

        if is_counseling:
            body = (
                f"We have refunded {event.amount} for your counselling booking. "
                "The booking payment has been refunded."
                if fully
                else f"A partial refund of {event.amount} has been processed for your counselling booking."
            )
        else:
            body = (
                f"We have refunded {event.amount}. "
                + ("Your enrolment has been cancelled." if fully else "Your enrolment remains active.")
            )

        await _queue_and_send(
            recipient_id=event.user_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL),
            type="counseling.refund.processed" if is_counseling else "refund.processed",
            title="Counselling refund processed" if is_counseling else "Refund issued",
            body=body,
            payload={
                "payment_uuid": event.payment_uuid,
                "fully_refunded": fully,
                "counseling_booking_id": event.counseling_booking_id,
                "enrollment_id": event.enrollment_id,
            },
            dedupe_key=f"refund.processed:{event.refund_uuid}",
        )

    return handler

def create_booking_requested_handler() -> Callable[[CounselingBookingRequestedEvent], Awaitable[None]]:
    async def handler(event: CounselingBookingRequestedEvent) -> None:
        # The instructor is notified, not the student â€” the student just acted.
        await _queue_and_send(
            recipient_id=event.instructor_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL),
            type="counseling.booking.requested",
            title="New counselling request",
            body="A student has applied for one of your counselling slots.",
            payload={"booking_uuid": event.booking_uuid, "slot_uuid": event.slot_uuid},
            dedupe_key=f"counseling.requested:{event.booking_uuid}",
        )

    return handler


def create_booking_approved_handler() -> Callable[[CounselingBookingApprovedEvent], Awaitable[None]]:
    async def handler(event: CounselingBookingApprovedEvent) -> None:
        await _queue_and_send(
            recipient_id=event.student_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL, NotificationChannel.SMS),
            type="counseling.booking.approved",
            title="Counselling session confirmed",
            body="Your counselling session has been confirmed. Check your dashboard for the time.",
            payload={"booking_uuid": event.booking_uuid, "slot_uuid": event.slot_uuid},
            dedupe_key=f"counseling.approved:{event.booking_uuid}",
        )

    return handler


def create_booking_rejected_handler() -> Callable[[CounselingBookingRejectedEvent], Awaitable[None]]:
    async def handler(event: CounselingBookingRejectedEvent) -> None:
        await _queue_and_send(
            recipient_id=event.student_id,
            channels=(NotificationChannel.IN_APP, NotificationChannel.EMAIL),
            type="counseling.booking.rejected",
            title="Counselling request declined",
            body="Your counselling request was not accepted. You can apply for another slot.",
            payload={"booking_uuid": event.booking_uuid, "slot_uuid": event.slot_uuid},
            dedupe_key=f"counseling.rejected:{event.booking_uuid}",
        )

    return handler


# Deliberately absent: a handler for AnnouncementPublishedEvent.
#
# A global announcement addresses every user, and fanning it out would write one
# row per account â€” tens of thousands of near-identical rows for a single
# message, growing with the user base. The announcement row is already the
# record; the in-app feed should read it directly and union it with a user's
# personal notifications. Per-user rows are only for genuinely personal events,
# which is what every handler above is.

