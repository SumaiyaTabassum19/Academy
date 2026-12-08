from app.modules.rbac.cqrs.command import UpdateRoleCommand
from app.modules.rbac.cqrs.result import RoleActionResult
from app.modules.rbac.domain.exception import RoleAlreadyExistsError, RoleNotFoundError
from app.modules.rbac.domain.interfaces import IRbacRepository


class UpdateRoleUseCase:
    def __init__(self, rbac_repo: IRbacRepository):
        self.rbac_repo = rbac_repo

    async def execute(self, command: UpdateRoleCommand) -> RoleActionResult:
        role = await self.rbac_repo.get_role_by_uuid(command.uuid)
        if not role:
            raise RoleNotFoundError(f"Role with uuid '{command.uuid}' not found.")

        if command.name is not None and command.name != role.name:
            conflict = await self.rbac_repo.get_role_by_name(command.name)
            if conflict and conflict.uuid != command.uuid:
                raise RoleAlreadyExistsError(f"Role '{command.name}' already exists.")
            role.name = command.name

        if command.description is not None:
            role.description = command.description or None

        updated = await self.rbac_repo.update_role(role)
        return RoleActionResult(role=updated)
