from datetime import datetime, date, timedelta
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import InterclassMatch
from app.db import implicit_session


class InterclassMatchesDB:
    @staticmethod
    async def add_interclass_match(match: InterclassMatch, session: Optional[AsyncSession] = None):
        """Add new interclass match."""
        async with implicit_session(session) as s:
            s.add(match)

    @staticmethod
    async def get_interclass_match_by_id(match_id: int, session: Optional[AsyncSession] = None) -> Optional[InterclassMatch]:
        """Get interclass match by ID."""
        async with implicit_session(session) as s:
            query = select(InterclassMatch).where(InterclassMatch.id == match_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def get_all_interclass_matches(approved: Optional[bool] = None, session: Optional[AsyncSession] = None) -> list[InterclassMatch]:
        """Get all interclass matches sorted by date."""
        async with implicit_session(session) as s:
            if type(approved) is not bool:
                query = select(InterclassMatch).order_by(InterclassMatch.date)
            else:
                query = select(InterclassMatch).where(InterclassMatch.approved == approved).order_by(InterclassMatch.date)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_interclass_matches_by_date(target_date: date, session: Optional[AsyncSession] = None) -> list[InterclassMatch]:
        """Get interclass matches on a specific date."""
        async with implicit_session(session) as s:
            day_start = datetime.combine(target_date, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            query = select(InterclassMatch).where(
                InterclassMatch.date >= day_start,
                InterclassMatch.date < day_end
            ).order_by(InterclassMatch.date)
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def update_interclass_match(match: InterclassMatch, session: Optional[AsyncSession] = None):
        """Update or insert interclass match."""
        async with implicit_session(session) as s:
            query = select(InterclassMatch).where(InterclassMatch.id == match.id)
            result = await s.execute(query)
            if not result.scalar_one_or_none():
                s.add(match)
            else:
                await s.merge(match)
    
    @staticmethod
    async def delete_interclass_match_by_id(match_id: int, session: Optional[AsyncSession] = None):
        """Delete interclass match by ID."""
        async with implicit_session(session) as s:
            query = select(InterclassMatch).where(InterclassMatch.id == match_id)
            result = await s.execute(query)
            match = result.scalar_one_or_none()
            if match:
                await s.delete_absence(match)

    @staticmethod
    async def delete_outdated(session: Optional[AsyncSession] = None):
        """Delete all interclass matches with dates before today."""
        async with implicit_session(session) as s:
            today = datetime.combine(date.today(), datetime.min.time())
            await s.execute(delete(InterclassMatch).where(InterclassMatch.date < today))
            