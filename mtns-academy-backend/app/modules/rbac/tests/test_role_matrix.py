"""Locks the seeded role → permission matrix.

Without this, adding a permission and forgetting to grant it silently changes
what a role can do. Every assertion here should be read as a product decision,
not an implementation detail — if one fails, decide whether the *matrix* or the
*test* is wrong before changing either.
"""

from app.core.seed import _ADDITIONAL_ROLES, _SEED_PERMISSIONS

ALL_PERMISSIONS = {name for name, _resource, _action in _SEED_PERMISSIONS}
ROLES = {name: set(perms) for name, _description, perms in _ADDITIONAL_ROLES}

# Irreversible or authority-minting actions, reserved for superadmin alone.
SUPERADMIN_ONLY = {"user:prune", "rbac:permission:create"}


def test_every_granted_permission_exists() -> None:
    for role, perms in ROLES.items():
        unknown = perms - ALL_PERMISSIONS
        assert not unknown, f"role '{role}' grants permissions that are not seeded: {sorted(unknown)}"


def test_permission_names_match_their_resource_and_action() -> None:
    for name, resource, action in _SEED_PERMISSIONS:
        assert name.startswith(f"{resource}:"), f"{name} does not start with its resource '{resource}'"
        assert name.endswith(f":{action}"), f"{name} does not end with its action '{action}'"


def test_expected_roles_are_seeded() -> None:
    assert set(ROLES) == {"student", "instructor", "teaching_assistant", "moderator", "admin"}


def test_superadmin_only_permissions_are_granted_to_nobody_else() -> None:
    for role, perms in ROLES.items():
        leaked = perms & SUPERADMIN_ONLY
        assert not leaked, f"role '{role}' must not hold {sorted(leaked)} — superadmin only"


def test_admin_holds_everything_except_the_reserved_two() -> None:
    assert ROLES["admin"] == ALL_PERMISSIONS - SUPERADMIN_ONLY


def test_student_cannot_author_or_administer() -> None:
    student = ROLES["student"]
    forbidden = {
        "course:create",
        "course:update",
        "course:delete",
        "course_category:create",
        "announcement:create",
        "announcement:publish",
        "user:list",
        "user:read",
        "session:list",
    }
    assert not (student & forbidden), f"student must not hold {sorted(student & forbidden)}"
    # A student must still be able to enrol and see what they are enrolled in.
    assert {"course:list", "course:read", "course_enrollment:create", "course_enrollment:read"} <= student


def test_instructor_can_author_courses_but_not_administer_users_or_rbac() -> None:
    instructor = ROLES["instructor"]
    assert {"course:create", "course:update", "course:delete"} <= instructor
    assert not any(p.startswith(("user:", "rbac:", "session:")) for p in instructor)
    # Ownership is enforced per-object in the use case layer, not by these grants.


def test_teaching_assistant_mirrors_instructor_minus_authorship() -> None:
    ta, instructor = ROLES["teaching_assistant"], ROLES["instructor"]
    assert ta <= instructor, f"TA holds permissions the instructor does not: {sorted(ta - instructor)}"
    assert "course:create" not in ta
    assert "course:delete" not in ta
    assert "counseling:slot:create" not in ta
    assert "course:update" in ta


def test_moderator_reviews_content_but_never_destroys_or_grants() -> None:
    moderator = ROLES["moderator"]
    assert {"announcement:publish", "course:update", "user:list"} <= moderator
    assert not any(p.endswith(":delete") for p in moderator), "moderator must hold no delete permission"
    # Read-only on RBAC: may inspect roles, may not assign them.
    rbac = {p for p in moderator if p.startswith("rbac:")}
    assert all(p.endswith(("list", "read", "read_roles", "read_permissions")) for p in rbac), sorted(rbac)
    assert not any(p.startswith("user:") and p not in {"user:read", "user:list"} for p in moderator)


def test_no_role_can_revoke_sessions_except_admin() -> None:
    for role, perms in ROLES.items():
        if role == "admin":
            assert "session:revoke" in perms
        else:
            assert "session:revoke" not in perms, f"role '{role}' must not revoke other users' sessions"
