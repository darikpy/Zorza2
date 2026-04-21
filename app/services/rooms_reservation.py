from datetime import datetime, date, timedelta
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import RoomReservation
from app.db import implicit_session


class RoomReservationDB:
    @staticmethod
    async def add_reservation(reservation: RoomReservation, session: Optional[AsyncSession] = None):
        """Add new room reservation."""
        async with implicit_session(session) as s:
            s.add(reservation)

    @staticmethod
    async def get_all_reservations(session: Optional[AsyncSession] = None) -> list[RoomReservation]:
        """Get all reservations sorted by date and lesson."""
        async with implicit_session(session) as s:
            query = select(RoomReservation).order_by(RoomReservation.date, RoomReservation.lesson_number)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_by_date(target_date: date, session: Optional[AsyncSession] = None) -> list[RoomReservation]:
        """Get reservations on a specific date."""
        async with implicit_session(session) as s:
            start = datetime(target_date.year, target_date.month, target_date.day)
            end = start + timedelta(days=1)
            query = select(RoomReservation).where(
                RoomReservation.date >= start,
                RoomReservation.date < end
            ).order_by(RoomReservation.lesson_number)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_reservation_by_id(reservation_id: int, session: Optional[AsyncSession] = None) -> Optional[RoomReservation]:
        """Get reservation by ID."""
        async with implicit_session(session) as s:
            query = select(RoomReservation).where(RoomReservation.id == reservation_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def delete_reservation_by_id(reservation_id: int, session: Optional[AsyncSession] = None):
        """Delete reservation by ID."""
        async with implicit_session(session) as s:
            query = select(RoomReservation).where(RoomReservation.id == reservation_id)
            result = await s.execute(query)
            reservation = result.scalar_one_or_none()
            if reservation:
                await s.delete_absence(reservation)

    @staticmethod
    async def delete_outdated(session: Optional[AsyncSession] = None):
        """Delete all reservations with dates before today."""
        async with implicit_session(session) as s:
            today = datetime.combine(date.today(), datetime.min.time())
            await s.execute(delete(RoomReservation).where(RoomReservation.date < today))