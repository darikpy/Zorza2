from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import RoomReservation as RoomReservationModel
from app.db import get_session
from app.schemas import RoomReservations, Default
from app.services import RoomReservationDB

router = APIRouter(
    tags=["Room Reservations"],
    prefix="/api/room_reservations",
)


@router.post(
    "/add",
    response_model=Default.DefaultResponse,
    summary="Add Room Reservation",
    description="Creates a new room reservation for a specific lesson slot."
)
async def add_reservation(data: RoomReservations.RoomReservationSchema, session: AsyncSession = Depends(get_session)):
    new_record = RoomReservationModel(
        room_id=data.room_id,
        teacher_id=data.teacher_id,
        lesson_number=data.lesson_number,
        date=data.date,
    )
    await RoomReservationDB.add_reservation(new_record, session)
    return Default.DefaultResponse(status="success", message="Room reservation added successfully.")


@router.get(
    "/get_all",
    response_model=list[RoomReservations.RoomReservationResponse],
    summary="Get All Room Reservations",
    description="Returns all room reservation records ordered by date and lesson number."
)
async def get_all(session: AsyncSession = Depends(get_session)):
    records = await RoomReservationDB.get_all_reservations(session)
    return [
        RoomReservations.RoomReservationResponse(
            id=r.id, 
            room_id=r.room_id, 
            teacher_id=r.teacher_id,
            lesson_number=r.lesson_number, 
            date=r.date
        )
        for r in records
    ]


@router.delete(
    "/{reservation_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Room Reservation",
    description="Deletes a room reservation by its ID."
)
async def delete_reservation(reservation_id: int, session: AsyncSession = Depends(get_session)):
    record = await RoomReservationDB.get_reservation_by_id(reservation_id, session)
    if not record:
        raise HTTPException(status_code=404, detail="Reservation not found.")
    await RoomReservationDB.delete_reservation_by_id(reservation_id, session)
    return Default.DefaultResponse(status="success", message="Room reservation deleted.")