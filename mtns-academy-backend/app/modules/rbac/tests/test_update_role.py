import pytest

from app.modules.rbac.cqrs.command import CreateRoleCommand, UpdateRoleCommand
from app.modules.rbac.domain.exception import RoleAlreadyExistsError, RoleNotFoundError
from app.modules.rbac.use_cases.create_role import CreateRoleUseCase
from app.modules.rbac.use_cases.update_role import UpdateRoleUseCase


@pytest.mark.asyncio
async def test_update_role_success(rbac_repo):
    created = await CreateRoleUseCase(rbac_repo=rbac_repo).execute(
        CreateRoleCommand(name="editor", description="Old description")
    )

    use_case = UpdateRoleUseCase(rbac_repo=rbac_repo)
    result = await use_case.execute(
        UpdateRoleCommand(uuid=created.role.uuid, name="content-editor", description="New description")
    )

    assert result.role.name == "content-editor"
    assert result.role.description == "New description"


@pytest.mark.asyncio
async def test_update_role_partial_update_keeps_other_field(rbac_repo):
    created = await CreateRoleUseCase(rbac_repo=rbac_repo).execute(
        CreateRoleCommand(name="editor", description="Original description")
    )

    use_case = UpdateRoleUseCase(rbac_repo=rbac_repo)
    result = await use_case.execute(UpdateRoleCommand(uuid=created.role.uuid, name="senior-editor"))

    assert result.role.name == "senior-editor"
    assert result.role.description == "Original description"


@pytest.mark.asyncio
async def test_update_role_not_found_raises_error(rbac_repo):
    use_case = UpdateRoleUseCase(rbac_repo=rbac_repo)

    with pytest.raises(RoleNotFoundError):
        await use_case.execute(UpdateRoleCommand(uuid="nonexistent-uuid", name="whatever"))


@pytest.mark.asyncio
async def test_update_role_duplicate_name_raises_error(rbac_repo):
    await CreateRoleUseCase(rbac_repo=rbac_repo).execute(CreateRoleCommand(name="admin"))
    other = await CreateRoleUseCase(rbac_repo=rbac_repo).execute(CreateRoleCommand(name="editor"))

    use_case = UpdateRoleUseCase(rbac_repo=rbac_repo)
    with pytest.raises(RoleAlreadyExistsError):
        await use_case.execute(UpdateRoleCommand(uuid=other.role.uuid, name="admin"))
