from collections.abc import Generator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.cache import NullCache
from app.main import app as fastapi_app
from app.modules.auth.api.dependencies import get_cache_service, get_user_repo, require_authenticated_user
from app.modules.rbac.api.dependencies import (
    get_assign_permission_use_case,
    get_assign_role_use_case,
    get_create_permission_use_case,
    get_create_role_use_case,
    get_list_permissions_use_case,
    get_list_roles_use_case,
    get_update_role_use_case,
)
from app.modules.rbac.tests.conftest import InMemoryRbacRepository
from app.modules.rbac.use_cases.assign_permission import AssignPermissionToRoleUseCase
from app.modules.rbac.use_cases.assign_role import AssignRoleUseCase
from app.modules.rbac.use_cases.create_permission import CreatePermissionUseCase
from app.modules.rbac.use_cases.create_role import CreateRoleUseCase
from app.modules.rbac.use_cases.list_permissions import ListPermissionsUseCase
from app.modules.rbac.use_cases.list_roles import ListRolesUseCase
from app.modules.rbac.use_cases.update_role import UpdateRoleUseCase
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber
from app.modules.user.tests.conftest import InMemoryUserRepository


def _mock_superuser() -> User:
    return User(
        id=1,
        uuid="mock-user-uuid",
        email=Email("mock@example.com"),
        hashed_password=HashedPassword("mock"),
        username="mockuser",
        phone_number=PhoneNumber("+1234567890"),
        is_superuser=True,
        status=UserStatus.ACTIVE,
    )


@pytest.fixture
def app() -> FastAPI:
    return fastapi_app


@pytest.fixture
def user_repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def override_rbac_deps(
    app: FastAPI, rbac_repo: InMemoryRbacRepository, user_repo: InMemoryUserRepository
) -> Generator[None]:
    app.dependency_overrides[get_create_permission_use_case] = lambda: CreatePermissionUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[get_create_role_use_case] = lambda: CreateRoleUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[get_list_permissions_use_case] = lambda: ListPermissionsUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[get_list_roles_use_case] = lambda: ListRolesUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[get_assign_permission_use_case] = lambda: AssignPermissionToRoleUseCase(
        rbac_repo=rbac_repo
    )
    app.dependency_overrides[get_assign_role_use_case] = lambda: AssignRoleUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[get_update_role_use_case] = lambda: UpdateRoleUseCase(rbac_repo=rbac_repo)
    app.dependency_overrides[require_authenticated_user] = _mock_superuser
    app.dependency_overrides[get_cache_service] = lambda: NullCache()
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_create_permission_returns_201(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/rbac/permissions", json={"name": "course:create", "resource": "course", "action": "create"}
        )

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["name"] == "course:create"


@pytest.mark.asyncio
async def test_create_permission_returns_409_on_duplicate(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post(
            "/api/v1/rbac/permissions", json={"name": "course:create", "resource": "course", "action": "create"}
        )
        response = await client.post(
            "/api/v1/rbac/permissions", json={"name": "course:create", "resource": "course", "action": "create"}
        )

    assert response.status_code == 409
    body = response.json()
    assert body["errors"][0]["code"] == "PERMISSION_ALREADY_EXISTS"


@pytest.mark.asyncio
async def test_create_role_returns_201(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/rbac/roles", json={"name": "admin"})

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["name"] == "admin"


@pytest.mark.asyncio
async def test_assign_permission_to_role_returns_200(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        perm_resp = await client.post(
            "/api/v1/rbac/permissions",
            json={"name": "course_category:read", "resource": "course_category", "action": "read"},
        )
        perm_uuid = perm_resp.json()["data"]["uuid"]

        role_resp = await client.post("/api/v1/rbac/roles", json={"name": "manager"})
        role_uuid = role_resp.json()["data"]["uuid"]

        response = await client.post(f"/api/v1/rbac/roles/{role_uuid}/permissions", json={"permission_uuid": perm_uuid})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["message"] == "Permission assigned to role."


@pytest.mark.asyncio
async def test_list_permissions_returns_200(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/v1/rbac/permissions", json={"name": "p1", "resource": "r", "action": "a"})
        await client.post("/api/v1/rbac/permissions", json={"name": "p2", "resource": "r", "action": "a"})

        response = await client.get("/api/v1/rbac/permissions")

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["total"] == 2


@pytest.mark.asyncio
async def test_update_role_returns_200(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        role_resp = await client.post("/api/v1/rbac/roles", json={"name": "editor", "description": "old"})
        role_uuid = role_resp.json()["data"]["uuid"]

        response = await client.patch(
            f"/api/v1/rbac/roles/{role_uuid}", json={"name": "content-editor", "description": "new"}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["name"] == "content-editor"
    assert body["data"]["description"] == "new"


@pytest.mark.asyncio
async def test_update_role_not_found_returns_404(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.patch("/api/v1/rbac/roles/nonexistent-uuid", json={"name": "whatever"})

    assert response.status_code == 404
    body = response.json()
    assert body["errors"][0]["code"] == "ROLE_NOT_FOUND"


@pytest.mark.asyncio
async def test_assign_role_to_user_by_uuid_returns_200(app, override_rbac_deps, user_repo) -> None:
    target = await user_repo.create(
        User(
            email=Email("target@example.com"),
            hashed_password=HashedPassword("mock"),
            username="targetuser",
            phone_number=PhoneNumber("+1234567891"),
            status=UserStatus.ACTIVE,
        )
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        role_resp = await client.post("/api/v1/rbac/roles", json={"name": "editor"})
        role_uuid = role_resp.json()["data"]["uuid"]

        response = await client.post(f"/api/v1/rbac/roles/{role_uuid}/users", json={"user_uuid": target.uuid})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["message"] == "Role assigned to user."


@pytest.mark.asyncio
async def test_assign_role_to_user_unknown_uuid_returns_404(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        role_resp = await client.post("/api/v1/rbac/roles", json={"name": "editor2"})
        role_uuid = role_resp.json()["data"]["uuid"]

        response = await client.post(f"/api/v1/rbac/roles/{role_uuid}/users", json={"user_uuid": "nonexistent-uuid"})

    assert response.status_code == 404
    body = response.json()
    assert body["errors"][0]["code"] == "USER_NOT_FOUND"


@pytest.mark.asyncio
async def test_list_roles_returns_200(app, override_rbac_deps) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/v1/rbac/roles", json={"name": "role1"})
        await client.post("/api/v1/rbac/roles", json={"name": "role2"})

        response = await client.get("/api/v1/rbac/roles")

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["total"] == 2
