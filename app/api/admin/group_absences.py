from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import GroupAbsence as GroupAbsenceModel
from app.db import get_session
from app.schemas import GroupAbsences, Default
from app.services import GroupAbsenceDB

router = APIRouter(
    tags=["Group Absences"],
    prefix="/api/group_absences",
)


@router.post(
    "/add",
    response_model=Default.DefaultResponse,
    summary="Add Group Absence",
    description="Creates a new group absence record."
)
async def add_absence(data: GroupAbsences.GroupAbsenceSchema, session: AsyncSession = Depends(get_session)):
    new_record = GroupAbsenceModel(date=data.date, group_id=data.group_id, from_lesson_id=data.from_lesson_id, to_lesson_id=data.to_lesson_id, reason=data.reason)
    await GroupAbsenceDB.add_absence(new_record, session)
    return Default.DefaultResponse(status="success", message="Group absence added successfully.")


@router.get(
    "/get_all",
    response_model=list[GroupAbsences.GroupAbsenceResponse],
    summary="Get All Group Absences",
    description="Returns all group absence records ordered by date."
)
async def get_all(session: AsyncSession = Depends(get_session)):
    records = await GroupAbsenceDB.get_all(session)
    return [
        GroupAbsences.GroupAbsenceResponse(id=r.id, date=r.date, group_id=r.group_id, from_lesson_id=r.from_lesson_id, to_lesson_id=r.to_lesson_id, reason=r.reason)
        for r in records
    ]


@router.get(
    "/get_absence/{absence_id}",
    response_model=GroupAbsences.GroupAbsenceResponse,
    summary="Get Group Absence by ID",
    description="Returns a single group absence record by its ID."
)
async def get_by_id(absence_id: int, session: AsyncSession = Depends(get_session)):
    record = await GroupAbsenceDB.get_by_id(absence_id, session)
    if not record:
        raise HTTPException(status_code=404, detail="Group absence not found.")
    return GroupAbsences.GroupAbsenceResponse(id=record.id, date=record.date, from_lesson_id=record.from_lesson_id, to_lesson_id=record.to_lesson_id, reason=record.reason)


@router.delete(
    "/{absence_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Group Absence",
    description="Deletes a group absence record by its ID."
)
async def delete_absence(absence_id: int, session: AsyncSession = Depends(get_session)):
    await GroupAbsenceDB.delete_absence(absence_id, session)
    return Default.DefaultResponse(status="success", message="Group absence deleted.")

