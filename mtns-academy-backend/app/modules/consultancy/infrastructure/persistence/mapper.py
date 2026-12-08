from app.modules.consultancy.domain.entities import InstructorProfile
from app.modules.consultancy.infrastructure.persistence.models import InstructorProfileModel
from app.modules.user.infrastructure.persistence.models import UserModel


def map_profile_to_domain(
    orm: InstructorProfileModel,
    user: UserModel | None = None,
) -> InstructorProfile:
    return InstructorProfile(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        user_id=orm.user_id,
        slug=orm.slug,
        professional_title=orm.professional_title,
        bio=orm.bio,
        photo_url=orm.photo_url,
        years_experience=orm.years_experience,
        current_position=orm.current_position,
        organization=orm.organization,
        specializations=list(orm.specializations or []),
        countries=list(orm.countries or []),
        universities=list(orm.universities or []),
        languages=list(orm.languages or []),
        is_featured=orm.is_featured,
        is_published=orm.is_published,
        username=user.username if user else None,
        first_name=user.first_name if user else None,
        last_name=user.last_name if user else None,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_profile_to_persistence(
    entity: InstructorProfile,
) -> InstructorProfileModel:
    return InstructorProfileModel(
        user_id=entity.user_id,
        slug=entity.slug,
        professional_title=entity.professional_title,
        bio=entity.bio,
        photo_url=entity.photo_url,
        years_experience=entity.years_experience,
        current_position=entity.current_position,
        organization=entity.organization,
        specializations=list(entity.specializations),
        countries=list(entity.countries),
        universities=list(entity.universities),
        languages=list(entity.languages),
        is_featured=entity.is_featured,
        is_published=entity.is_published,
    )
