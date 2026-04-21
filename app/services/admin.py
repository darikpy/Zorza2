from typing import Optional

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorisation import verify_password
from app.db import Admin
from app.db import implicit_session


class AdminDB:
    @staticmethod
    async def add_admin(admin: Admin, session: Optional[AsyncSession] = None):
        """Add new admin user."""
        async with implicit_session(session) as s:
            s.add(admin)

    @staticmethod
    async def get_all_admins(session: Optional[AsyncSession] = None) -> list[Admin]:
        """Get all admin users."""
        async with implicit_session(session) as s:
            query = select(Admin)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_admin_by_id(admin_id: int, session: Optional[AsyncSession] = None) -> Optional[Admin]:
        """Get admin by ID."""
        async with implicit_session(session) as s:
            query = select(Admin).where(Admin.id == admin_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def verify_admin(username: str, plain_password: str, session: Optional[AsyncSession] = None) -> Admin | None:
        """Verify admin credentials. Returns admin or None."""
        async with implicit_session(session) as s:
            query = (
                select(Admin)
                .where(
                    or_(
                        Admin.name == username,
                        Admin.email == username
                    )
                )
            )
            result = await s.execute(query)
            admin = result.scalar_one_or_none()

            if admin and verify_password(plain_password, admin.password):
                return admin

            return None
    
    @staticmethod
    async def delete_admin(admin_id: int, session: Optional[AsyncSession] = None):
        """Delete admin user by ID."""
        async with implicit_session(session) as s:
            query = select(Admin).where(Admin.id == admin_id)
            result = await s.execute(query)
            admin = result.scalar_one_or_none()
            if admin:
                await s.delete_absence(admin)
    