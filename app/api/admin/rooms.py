from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Room
from app.db import get_session
from app.schemas import Rooms, Default
from app.services import RoomDB

router = APIRouter(
    tags=["Rooms"], 
    prefix="/api/rooms", 
)

@router.post(
    "/add", 
    response_model=Default.DefaultResponse,
    summary="Add New Room",
    description="Creates a new classroom or facility entry in the database with a specific name and short code."
)    
async def add_room_handler(room: Rooms.RoomSchema, session: AsyncSession = Depends(get_session)):
    new_room = Room(
        name=room.name,
        short_name=room.short_name
    )
    await RoomDB.add_room(new_room, session=session)
    return Default.DefaultResponse(status="success", message="Room added successfully.")

@router.get(
    "/get_all", 
    response_model=list[Rooms.RoomSchema],
    summary="Get All Rooms",
    description="Fetches a complete list of all registered rooms and facilities available in the system."
)
async def get_all_rooms_handler(session: AsyncSession = Depends(get_session)):
    rooms = await RoomDB.get_all_rooms(session=session)
    return [
        Rooms.RoomSchema(
            id=room.id,
            name=room.name,
            short_name=room.short_name
        )
        for room in rooms
    ]

@router.get(
    "/get/{room_id}", 
    response_model=Optional[Rooms.RoomSchema],
    summary="Get Room by ID",
    description="Retrieves detailed information for a specific room using its unique identifier."
)
async def get_room_by_id_handler(room_id: int, session: AsyncSession = Depends(get_session)):
    room = await RoomDB.get_room_by_id(room_id, session=session)
    if room:
        return Rooms.RoomSchema(id=room.id, name=room.name, short_name=room.short_name)
    return Default.DefaultResponse(status="error", message="Room not found.")

@router.put(
    "/update/{room_id}",
    response_model=Default.DefaultResponse,
    summary="Update Room",
    description="Updates the name and short name of an existing room."
)
async def update_room_handler(room_id: int, room: Rooms.RoomSchema, session: AsyncSession = Depends(get_session)):
    existing = await RoomDB.get_room_by_id(room_id, session=session)
    if existing:
        existing.name = room.name
        existing.short_name = room.short_name
        await RoomDB.update_room(existing, session=session)
        return Default.DefaultResponse(status="success", message="Room updated successfully.")
    return Default.DefaultResponse(status="error", message="Room not found.")

@router.delete(
    "/delete/{room_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Room",
    description="Permanently removes a room record from the database based on the provided ID."
)
async def delete_room_by_id_handler(room_id: int, session: AsyncSession = Depends(get_session)):
    room = await RoomDB.get_room_by_id(room_id, session=session)
    if room:
        await RoomDB.delete_room_by_id(room_id, session=session)
        return Default.DefaultResponse(status="success", message="Room deleted successfully.")
    return Default.DefaultResponse(status="error", message="Room not found.")