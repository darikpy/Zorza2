import re
from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Room
from app.db import implicit_session


class RoomDB:
    @staticmethod
    async def add_room(room: Room, session: Optional[AsyncSession] = None):
        """Add new room."""
        async with implicit_session(session) as s:
            s.add(room)
            
    @staticmethod
    async def update_room(room: Room, session: Optional[AsyncSession] = None):
        """Update existing room."""
        async with implicit_session(session) as s:
            await s.merge(room)

    @staticmethod
    async def get_all_rooms(session: Optional[AsyncSession] = None) -> list[Room]:
        """Get all rooms sorted alphanumerically by short name."""
        async with implicit_session(session) as s:
            query = select(Room)
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda r: [int(p) if p.isdigit() else p.lower() for p in re.split(r'(\d+)', r.short_name)])

    @staticmethod
    async def get_room_by_id(room_id: int, session: Optional[AsyncSession] = None) -> Optional[Room]:
        """Get room by ID."""
        async with implicit_session(session) as s:
            query = select(Room).where(Room.id == room_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def delete_room_by_id(room_id: int, session: Optional[AsyncSession] = None):
        """Delete room by ID."""
        async with implicit_session(session) as s:
            room = await RoomDB.get_room_by_id(room_id, session=s)
            if room:
                await s.delete_absence(room)
    
    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all rooms."""
        async with implicit_session(session) as s:
            await s.execute(delete(Room))
    