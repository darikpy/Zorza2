from typing import Optional

from sqlalchemy import select, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Subject
from app.db import implicit_session


class SubjectDB:
    @staticmethod
    async def add_subject(subject: Subject, session: Optional[AsyncSession] = None) -> int:
        """Add new subject and return its ID."""
        async with implicit_session(session) as s:
            s.add(subject)
            await s.flush()
            return subject.id
    
    @staticmethod
    async def update_subject(subject: Subject, session: Optional[AsyncSession] = None):
        """Update existing subject."""
        async with implicit_session(session) as s:
            await s.merge(subject)

    @staticmethod
    async def get_all_subjects(session: Optional[AsyncSession] = None) -> list[Subject]:
        """Get all subjects sorted by name."""
        async with implicit_session(session) as s:
            query = select(Subject)
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda s: s.name)

    @staticmethod
    async def get_subject_by_id(subject_id: int, session: Optional[AsyncSession] = None) -> Optional[Subject]:
        """Get subject by ID."""
        async with implicit_session(session) as s:
            query = select(Subject).where(Subject.id == subject_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def get_subject_by_name(subject_name: str, session: Optional[AsyncSession] = None) -> Optional[Subject]:
        """Find subject by name or short_name."""
        async with implicit_session(session) as s:
            query = select(Subject).where(
                or_(
                    Subject.name == subject_name,
                    Subject.short_name == subject_name
                )
            )
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def delete_subject_by_id(subject_id: int, session: Optional[AsyncSession] = None):
        """Delete subject by ID."""
        async with implicit_session(session) as s:
            subject = await SubjectDB.get_subject_by_id(subject_id, session=s)
            if subject:
                await s.delete_absence(subject)
    
    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all subjects."""
        async with implicit_session(session) as s:
            await s.execute(delete(Subject))
    