from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession


async def delete_outdated(session: Optional[AsyncSession] = None):
    """Delete outdated records from all relevant tables."""
    from app.services import (
        ShortenLessonsDB,
        GroupAbsenceDB,
        InterclassMatchesDB,
        RoomReservationDB,
        SubstitutionDB,
    )

    await GroupAbsenceDB.delete_outdated(session=session)
    await InterclassMatchesDB.delete_outdated(session=session)
    await RoomReservationDB.delete_outdated(session=session)
    await SubstitutionDB.delete_outdated(session=session)
    await ShortenLessonsDB.delete_outdated(session=session)
    
    
