import asyncio
import os

from sqlalchemy import text
from app.core.database import AsyncSessionLocal
from app.core.hasher import verify_password


async def main():
    email = os.getenv("FIRST_SUPERUSER_EMAIL")
    password = os.getenv("FIRST_SUPERUSER_PASSWORD")

    if not email or not password:
        print("CONFIGURATION: MISSING")
        return

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("""
                SELECT hashed_password
                FROM users
                WHERE email = :email
                  AND deleted_at IS NULL
            """),
            {"email": email},
        )

        hashed_password = result.scalar_one_or_none()

        if not hashed_password:
            print("ADMIN ACCOUNT: NOT FOUND")
            return

        if verify_password(password, hashed_password):
            print("PASSWORD CHECK: MATCH")
        else:
            print("PASSWORD CHECK: NO MATCH")


asyncio.run(main())