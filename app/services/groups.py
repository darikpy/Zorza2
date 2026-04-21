from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Group
from app.db import implicit_session


class GroupDB:
    @staticmethod
    async def add_group(group: Group, session: Optional[AsyncSession] = None):
        """Add new group."""
        async with implicit_session(session) as s:
            s.add(group)
            
    @staticmethod
    async def update_group(group: Group, session: Optional[AsyncSession] = None):
        """Update existing group."""
        async with implicit_session(session) as s:
            await s.merge(group)
    
    @staticmethod
    async def get_all_groups(session: Optional[AsyncSession] = None) -> list[Group]:
        """Get all groups sorted by name."""
        async with implicit_session(session) as s:
            query = select(Group)
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda g: g.name)
    
    @staticmethod
    async def get_group_by_id(group_id: int, session: Optional[AsyncSession] = None) -> Optional[Group]:
        """Get group by ID."""
        async with implicit_session(session) as s:
            query = select(Group).where(Group.id == group_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_group_by_id(group_id: int, session: Optional[AsyncSession] = None):
        """Delete group by ID."""
        async with implicit_session(session) as s:
            group = await GroupDB.get_group_by_id(group_id, session=s)
            if group:
                await s.delete_absence(group)

    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all groups."""
        async with implicit_session(session) as s:
            await s.execute(delete(Group))

