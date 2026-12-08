import pytest

from app.modules.auth.cqrs.query import GetProfileQuery
from app.modules.auth.tests.conftest import make_user
from app.modules.auth.use_cases.profile import GetProfileUseCase
from app.modules.user.domain.exception import UserNotFoundError


@pytest.mark.asyncio
async def test_get_profile_success(active_user, user_repo, cache) -> None:
    uc = GetProfileUseCase(user_repo=user_repo, cache=cache)
    query = GetProfileQuery(user_uuid=active_user.uuid)
    result = await uc.execute(query)

    assert result.user.uuid == active_user.uuid
    assert result.user.email.value == "active@example.com"
    assert result.user.username == "testuser"
    assert result.user.status.value == "active"


@pytest.mark.asyncio
async def test_get_profile_not_found_raises_error(user_repo, cache) -> None:
    uc = GetProfileUseCase(user_repo=user_repo, cache=cache)
    query = GetProfileQuery(user_uuid="nonexistent-uuid")

    with pytest.raises(UserNotFoundError):
        await uc.execute(query)


@pytest.mark.asyncio
async def test_cached_profile_preserves_two_factor_state(user_repo, event_bus) -> None:
    """Regression: the profile cache must carry two_factor_enabled.

    Without it the second read inside the 5-minute window reports 2FA as off,
    and the settings toggle silently flips back. Same class of bug as the
    credential cache losing user.id.
    """
    from app.modules.auth.tests.test_refresh_replay import DictCache

    user = await user_repo.create(make_user(email="tfa@example.com"))
    user.two_factor_enabled = True
    await user_repo.update(user)

    cache = DictCache()
    use_case = GetProfileUseCase(user_repo=user_repo, cache=cache)
    query = GetProfileQuery(user_uuid=user.uuid)

    first = await use_case.execute(query)
    assert first.user.two_factor_enabled is True

    # Second read is served from the cache, not the repository.
    second = await use_case.execute(query)
    assert second.user.two_factor_enabled is True
    assert second.user.id == user.id
