from datetime import datetime, date
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Bell, ShortenLesson
from app.db import implicit_session


class BellsDB:
    @staticmethod
    async def add_bell(bell: Bell, session: Optional[AsyncSession] = None):
        """Add new bell schedule entry."""
        async with implicit_session(session) as s:
            s.add(bell)

    @staticmethod
    async def update_bell(bell: Bell, session: Optional[AsyncSession] = None):
        """Update existing bell schedule."""
        async with implicit_session(session) as s:
            await s.merge(bell)

    @staticmethod
    async def get_bells(session: Optional[AsyncSession] = None) -> list[Bell]:
        """Get all bells sorted by lesson number."""
        async with implicit_session(session) as s:
            query = select(Bell).order_by(Bell.number)
            result = await s.execute(query)
            bells = result.scalars().all()
            
            return bells

class ShortenLessonsDB:
    @staticmethod
    def _midnight(date: datetime) -> datetime:
        return date.replace(hour=0, minute=0, second=0, microsecond=0)

    @staticmethod
    async def set_shorten_lessons(shorten: ShortenLesson, session: Optional[AsyncSession] = None):
        """Add or update shortened lesson schedule for date."""
        async with implicit_session(session) as s:
            date_midnight = ShortenLessonsDB._midnight(shorten.date)
            existing = await ShortenLessonsDB.get_shorten_lessons(date_midnight, session=s)
            if not existing:
                shorten.date = date_midnight
                s.add(shorten)
            else:
                existing.type = shorten.type

    @staticmethod
    async def get_shorten_lessons(date: datetime, session: Optional[AsyncSession] = None) -> Optional[ShortenLesson]:
        """Returns the lesson type for the given date ("shorten" / "canceled") or None if normal."""
        date_midnight = ShortenLessonsDB._midnight(date)
        async with implicit_session(session) as s:
            query = select(ShortenLesson).where(ShortenLesson.date == date_midnight)
            result = await s.execute(query)
            record = result.scalar_one_or_none()
            return record

    @staticmethod
    async def get_all_shorten_lessons(session: Optional[AsyncSession] = None) -> list[ShortenLesson]:
        """Get all shortened lesson dates sorted by date."""
        async with implicit_session(session) as s:
            result = await s.execute(select(ShortenLesson).order_by(ShortenLesson.date))
            return list(result.scalars().all())

    @staticmethod
    async def delete_shorten_lessons(date: datetime, session: Optional[AsyncSession] = None):
        """Delete shortened lesson schedule for date."""
        date_midnight = ShortenLessonsDB._midnight(date)
        async with implicit_session(session) as s:
            await s.execute(delete(ShortenLesson).where(ShortenLesson.date == date_midnight))
    
    @staticmethod
    async def delete_outdated(session: Optional[AsyncSession] = None):
        """Delete all shortened lessons with dates before today."""
        async with implicit_session(session) as s:
            today = datetime.combine(date.today(), datetime.min.time())
            await s.execute(delete(ShortenLesson).where(ShortenLesson.date < today))
        
            
        