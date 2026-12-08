import asyncio
from app.core.database import AsyncSessionLocal
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository

async def main():
    async with AsyncSessionLocal() as session:
        repo = SQLAlchemyRbacRepository(session)

        for role_name in ["instructor", "admin", "superadmin"]:
            role = await repo.get_role_by_name(role_name)
            print("\nROLE:", role_name)

            if not role:
                print("  ROLE NOT FOUND")
                continue

            permissions = await repo.get_role_permissions(role.id)
            for permission in permissions:
                if permission.name.startswith("consultancy_service:"):
                    print(" ", permission.name)

asyncio.run(main())
