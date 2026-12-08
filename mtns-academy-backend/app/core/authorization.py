"""Object-level authorization.

`require_permission` answers "may this user update *a* course?". It cannot
answer "may this user update *this* course?" — only the domain knows who owns
what, so ownership is enforced in the use case layer, after the entity is loaded.

Permissions gate the *kind* of action; these helpers gate the *instance*.
"""

from app.modules.user.domain.entities import User


class ForbiddenError(Exception):
    """Raised when a caller holds the permission but not this particular object."""


def is_owner(actor: User, *owner_ids: int | None) -> bool:
    """Whether the actor is any of the given owners.

    Several resources have more than one legitimate owner — a course is owned by
    its instructor, its creator, and its teaching assistant — so this takes a
    varargs list rather than a single id.
    """
    if actor.id is None:
        return False
    return any(owner_id is not None and owner_id == actor.id for owner_id in owner_ids)


def require_ownership(actor: User, *owner_ids: int | None, message: str | None = None) -> None:
    """Allow superusers and owners through; reject everyone else.

    Raises:
        ForbiddenError: the actor owns none of ``owner_ids`` and is not a superuser.
    """
    if actor.is_superuser or is_owner(actor, *owner_ids):
        return
    raise ForbiddenError(message or "You do not have access to this resource.")


def require_self(actor: User, target_user_id: int | None, message: str | None = None) -> None:
    """Allow a user to act only on their own records, superusers on anyone's."""
    if actor.is_superuser or (actor.id is not None and actor.id == target_user_id):
        return
    raise ForbiddenError(message or "You may only act on your own records.")
