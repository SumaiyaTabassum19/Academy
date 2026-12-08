import uuid as uuid_lib

from app.modules.it_services.domain.entities import (
    ITServiceRequest,
    ITServiceRequestStatus,
)
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
)


def map_request_to_domain(orm: ITServiceRequestModel) -> ITServiceRequest:
    return ITServiceRequest(
        id=orm.id,
        uuid=str(orm.uuid),
        name=orm.name,
        email=orm.email,
        phone=orm.phone,
        service_slug=orm.service_slug,
        project_title=orm.project_title,
        details=orm.details,
        budget=orm.budget,
        timeline=orm.timeline,
        status=ITServiceRequestStatus(orm.status),
        admin_note=orm.admin_note,
        updated_by_user_id=orm.updated_by_user_id,
        status_changed_at=orm.status_changed_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_request_to_persistence(entity: ITServiceRequest) -> ITServiceRequestModel:
    orm = ITServiceRequestModel(
        name=entity.name,
        email=entity.email,
        phone=entity.phone,
        service_slug=entity.service_slug,
        project_title=entity.project_title,
        details=entity.details,
        budget=entity.budget,
        timeline=entity.timeline,
        status=entity.status.value,
        admin_note=entity.admin_note,
        updated_by_user_id=entity.updated_by_user_id,
        status_changed_at=entity.status_changed_at,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        setattr(orm, "uuid", uuid_lib.UUID(entity.uuid))
    return orm
