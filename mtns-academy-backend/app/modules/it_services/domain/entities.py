from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.modules.it_services.domain.exceptions import (
    InvalidRequestStatusTransitionError,
)


class ITServiceRequestStatus(StrEnum):
    RECEIVED = "received"
    REVIEWING = "reviewing"
    CONTACTED = "contacted"
    QUOTED = "quoted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"


ALLOWED_TRANSITIONS: dict[ITServiceRequestStatus, set[ITServiceRequestStatus]] = {
    ITServiceRequestStatus.RECEIVED: {
        ITServiceRequestStatus.REVIEWING,
        ITServiceRequestStatus.REJECTED,
    },
    ITServiceRequestStatus.REVIEWING: {
        ITServiceRequestStatus.CONTACTED,
        ITServiceRequestStatus.QUOTED,
        ITServiceRequestStatus.REJECTED,
    },
    ITServiceRequestStatus.CONTACTED: {
        ITServiceRequestStatus.QUOTED,
        ITServiceRequestStatus.REJECTED,
    },
    ITServiceRequestStatus.QUOTED: {
        ITServiceRequestStatus.IN_PROGRESS,
        ITServiceRequestStatus.REJECTED,
    },
    ITServiceRequestStatus.IN_PROGRESS: {
        ITServiceRequestStatus.COMPLETED,
    },
    ITServiceRequestStatus.COMPLETED: set(),
    ITServiceRequestStatus.REJECTED: set(),
}


@dataclass
class ITServiceRequest:
    name: str
    email: str
    service_slug: str
    details: str
    phone: str | None = None
    project_title: str | None = None
    budget: str | None = None
    timeline: str | None = None
    status: ITServiceRequestStatus = ITServiceRequestStatus.RECEIVED
    admin_note: str | None = None
    updated_by_user_id: int | None = None
    status_changed_at: datetime | None = None
    id: int | None = None
    uuid: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def change_status(
        self,
        new_status: ITServiceRequestStatus,
        updated_by_user_id: int,
        admin_note: str | None = None,
    ) -> None:
        if new_status == self.status:
            if admin_note is not None:
                self.admin_note = admin_note
            self.updated_by_user_id = updated_by_user_id
            return

        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidRequestStatusTransitionError(
                f"Cannot change request status from '{self.status.value}' to '{new_status.value}'."
            )

        from datetime import UTC, datetime

        self.status = new_status
        self.status_changed_at = datetime.now(UTC)
        self.updated_by_user_id = updated_by_user_id

        if admin_note is not None:
            self.admin_note = admin_note
