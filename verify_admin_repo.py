import asyncio
import os

from app.core.database import AsyncSessionLocal
from app.core.hasher import verify_password
from app.modules.user.domain.value_objects import Email
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository


async def main():
    email = os.getenv("FIRST_SUPERUSER_EMAIL")
    password = os.getenv("FIRST_SUPERUSER_PASSWORD")

    if not email or not password:
        print("CONFIGURATION: MISSING")
        return

    async with AsyncSessionLocal() as session:
        repo = SQLAlchemyUserRepository(session)
        user = await repo.get_by_email(Email(email))

        if not user:
            print("REPOSITORY LOOKUP: USER NOT FOUND")
            return

        print("REPOSITORY LOOKUP: FOUND")
        print("USER ID:", user.id)
        print("EMAIL MATCH:", user.email.value == email)
        print("STATUS:", user.status.value)
        print("SUPERUSER:", user.is_superuser)
        print("PASSWORD CHECK:", "MATCH" if verify_password(
            password, user.hashed_password.value
        ) else "NO MATCH")


asyncio.run(main())