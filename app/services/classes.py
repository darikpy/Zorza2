import re
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.db import Class
from app.db import implicit_session


class ClassDB:
    @staticmethod
    async def add_class(class_obj: Class, session: Optional[AsyncSession] = None):
        """Add new class."""
        async with implicit_session(session) as s:
            s.add(class_obj)

    @staticmethod
    async def get_all_classes(session: Optional[AsyncSession] = None) -> list[Class]:
        """Get all classes sorted alphanumerically."""
        async with implicit_session(session) as s:
            query = select(Class)
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda c: [int(p) if p.isdigit() else p.lower() for p in re.split(r'(\d+)', c.name)])

    @staticmethod
    async def get_class_by_id(class_id: int, session: Optional[AsyncSession] = None) -> Optional[Class]:
        """Get class by ID."""
        async with implicit_session(session) as s:
            query = select(Class).where(Class.id == class_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def get_classes_by_group_id(group_id: int, session: Optional[AsyncSession] = None) -> list[Class]:
        """Get classes containing a specific group."""
        async with implicit_session(session) as s:
            query = select(Class).where(Class.group_ids.contains([group_id]))
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def delete_class_by_id(class_id: int, session: Optional[AsyncSession] = None):
        """Delete class by ID."""
        async with implicit_session(session) as s:
            class_obj = await ClassDB.get_class_by_id(class_id, session=s)
            if class_obj:
                await s.delete_absence(class_obj)

    @staticmethod
    async def toggle_group(class_id: int, group_id: int, session: Optional[AsyncSession] = None):
        """Add or remove group from class group_ids list."""
        async with implicit_session(session) as s:
            class_obj = await ClassDB.get_class_by_id(class_id, session=s)
            if class_obj:
                current_groups = class_obj.group_ids or []
                if group_id in current_groups:
                    current_groups.remove(group_id)
                else:
                    current_groups.append(group_id)

                class_obj.group_ids = list(current_groups)

                flag_modified(class_obj, "group_ids")

    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all classes."""
        async with implicit_session(session) as s:
            await s.execute(delete(Class))


