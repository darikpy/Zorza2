from typing import Optional

from sqlalchemy import select, delete, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Teacher
from app.db import implicit_session


class TeacherDB:
    @staticmethod
    async def add_teacher(teacher: Teacher, session: Optional[AsyncSession] = None):
        """Add new teacher to database."""
        async with implicit_session(session) as s:
            s.add(teacher)
    
    @staticmethod
    async def update_teacher(teacher: Teacher, session: Optional[AsyncSession] = None):
        """Update existing teacher data."""
        async with implicit_session(session) as s:
            await s.merge(teacher)
    
    @staticmethod
    async def get_all_teachers(session: Optional[AsyncSession] = None) -> list[Teacher]:
        """Get all teachers sorted by last name, first name."""
        async with implicit_session(session) as s:
            query = select(Teacher)
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda t: (t.second_name, t.first_name))
    
    @staticmethod
    async def get_teacher_by_id(teacher_id: int, session: Optional[AsyncSession] = None) -> Optional[Teacher]:
        """Get teacher by ID."""
        async with implicit_session(session) as s:
            query = select(Teacher).where(Teacher.id == teacher_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def get_teacher_by_name(teacher_name: str, session: Optional[AsyncSession] = None) -> Optional[Teacher]:
        """Find teacher by initials or full name (first last or last first)."""
        parts = teacher_name.strip().split()
    
        if not parts:
            return None
    
        async with implicit_session(session) as s:
            query = select(Teacher)
    
            if len(parts) == 1:
                query = query.where(Teacher.initials == parts[0])
    
            elif len(parts) == 2:
                p1, p2 = parts
                query = query.where(
                    or_(
                        and_(
                            Teacher.first_name == p1,
                            Teacher.second_name == p2
                        ),
                        and_(
                            Teacher.first_name == p2,
                            Teacher.second_name == p1
                        )
                    )
                )
            else:
                return None
    
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_teacher_by_id(teacher_id: int, session: Optional[AsyncSession] = None):
        """Delete teacher by ID."""
        async with implicit_session(session) as s:
            teacher = await TeacherDB.get_teacher_by_id(teacher_id, session=s)
            if teacher:
                await s.delete_absence(teacher)
    
    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all teachers."""
        async with implicit_session(session) as s:
            await s.execute(delete(Teacher))
