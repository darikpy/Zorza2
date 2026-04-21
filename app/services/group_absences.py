from datetime import date, datetime
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import GroupAbsence
from app.db import implicit_session


class GroupAbsenceDB:
    @staticmethod
    async def add_absence(data: GroupAbsence, session: Optional[AsyncSession] = None):
        """Add a new group absence record."""
        async with implicit_session(session) as s:
            s.add(data)
            await s.commit()
            await s.refresh(data)
            return data

    @staticmethod
    async def get_all(session: Optional[AsyncSession] = None) -> list[GroupAbsence]:
        """Return all group absence records."""
        async with implicit_session(session) as s:
            result = await s.execute(select(GroupAbsence).order_by(GroupAbsence.date))
            return result.scalars().all()

    @staticmethod
    async def get_by_id(absence_id: int, session: Optional[AsyncSession] = None) -> Optional[GroupAbsence]:
        """Return a single group absence by its ID, or None if not found."""
        async with implicit_session(session) as s:
            result = await s.execute(
                select(GroupAbsence).where(GroupAbsence.id == absence_id)
            )
            return result.scalar_one_or_none()

    @staticmethod
    async def delete_absence(absence_id: int, session: Optional[AsyncSession] = None):
        """Delete a group absence record by ID."""
        async with implicit_session(session) as s:
            await s.execute(
                delete(GroupAbsence).where(GroupAbsence.id == absence_id)
            )

    @staticmethod
    async def delete_outdated(session: Optional[AsyncSession] = None):
        """Delete all group absence records with a date strictly before today."""
        async with implicit_session(session) as s:
            today = datetime.combine(date.today(), datetime.min.time())
            await s.execute(delete(GroupAbsence).where(GroupAbsence.date < today))

