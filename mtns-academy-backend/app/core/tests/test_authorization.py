import pytest

from app.core.authorization import ForbiddenError, is_owner, require_ownership, require_self
from app.modules.user.domain.entities import User


def _user(user_id: int | None = 1, superuser: bool = False) -> User:
    return User(id=user_id, uuid="u", username="u", is_superuser=superuser)


def test_owner_is_recognised_across_several_owner_slots() -> None:
    actor = _user(7)
    assert is_owner(actor, 7) is True
    assert is_owner(actor, None, 7) is True
    assert is_owner(actor, 9, None) is False


def test_unsaved_actor_owns_nothing() -> None:
    assert is_owner(_user(None), None) is False


def test_require_ownership_allows_owner_and_superuser() -> None:
    require_ownership(_user(7), 7)
    require_ownership(_user(9, superuser=True), 7)


def test_require_ownership_rejects_a_stranger() -> None:
    with pytest.raises(ForbiddenError):
        require_ownership(_user(9), 7)


def test_require_ownership_rejects_when_the_resource_has_no_owner() -> None:
    """A course with a null instructor must not become everyone's course."""
    with pytest.raises(ForbiddenError):
        require_ownership(_user(7), None, None)


def test_require_self_allows_only_the_subject_or_a_superuser() -> None:
    require_self(_user(7), 7)
    require_self(_user(9, superuser=True), 7)
    with pytest.raises(ForbiddenError):
        require_self(_user(9), 7)
