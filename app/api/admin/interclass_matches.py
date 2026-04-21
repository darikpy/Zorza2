from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import InterclassMatch
from app.db import get_session
from app.schemas import InterclassMatch as InterclassMatchModel, Default
from app.services import InterclassMatchesDB

router = APIRouter(
    tags=["Interclass Matches"],
    prefix="/api/interclass_matches",
)

@router.post(
    "/add",
    response_model=Default.DefaultResponse,
    summary="Add Interclass match",
    description="Add Interclass match."
)
async def add_reservation(data: InterclassMatchModel.InterclassMatchSchema, session: AsyncSession = Depends(get_session)):
    new_record = InterclassMatch(
        date=data.date,
        type=data.type,
        class_one=data.class_one,
        class_two=data.class_two,
        approved=True
    )
    await InterclassMatchesDB.add_interclass_match(new_record, session)
    return Default.DefaultResponse(status="success", message="Interclass match added successfully.")


@router.get(
    "/get_by_date",
    response_model=list[InterclassMatchModel.InterclassMatchResponse],
    summary="Get Interclass Matches by Date",
    description="Returns interclass matches for a specific date."
)
async def get_by_date(date: str = Query(..., description="Date in YYYY-MM-DD format"), session: AsyncSession = Depends(get_session)):
    parsed = date_type.fromisoformat(date)
    records = await InterclassMatchesDB.get_interclass_matches_by_date(parsed, session)
    return [
        InterclassMatchModel.InterclassMatchResponse(
            id=r.id,
            date=r.date,
            type=r.type,
            class_one=r.class_one,
            class_two=r.class_two,
        )
        for r in records
    ]


@router.get(
    "/get_all",
    response_model=list[InterclassMatchModel.InterclassMatchResponse],
    summary="Get All Interclass Matches",
    description="Returns all interclass matches records."
)
async def get_all(session: AsyncSession = Depends(get_session)):
    records = await InterclassMatchesDB.get_all_interclass_matches(approved=True, session=session)
    return [
        InterclassMatchModel.InterclassMatchResponse(
            id=r.id,
            date=r.date,
            type=r.type,
            class_one=r.class_one,
            class_two=r.class_two,
        )
        for r in records
    ]


@router.get(
    "/get_pending",
    response_model=list[InterclassMatchModel.InterclassMatchResponse],
    summary="Get Pending Interclass Matches",
    description="Returns interclass matches awaiting admin approval."
)
async def get_pending(session: AsyncSession = Depends(get_session)):
    records = await InterclassMatchesDB.get_all_interclass_matches(approved=False, session=session)
    return [
        InterclassMatchModel.InterclassMatchResponse(
            id=r.id,
            date=r.date,
            type=r.type,
            class_one=r.class_one,
            class_two=r.class_two,
        )
        for r in records
    ]


@router.put(
    "/approve", 
    response_model=Default.DefaultResponse,
    summary="Approve Interclass Match",
    description="Approve an interclass match suggested by user by its ID."
)
async def approve_interclass_match(
        match_id: int = Query(..., description="ID of the interclass match to approve"), 
        session: AsyncSession = Depends(get_session)
):
    record = await InterclassMatchesDB.get_interclass_match_by_id(match_id, session)
    if not record:
        raise HTTPException(status_code=404, detail="Interclass match not found.")
    record.approved = True
    await InterclassMatchesDB.update_interclass_match(record, session)
    return Default.DefaultResponse(status="success", message="Interclass match approved.")


@router.put(
    "/edit", 
    response_model=Default.DefaultResponse, 
    summary="Edit Interclass match",
    description="Update Interclass match."
)
async def edit_interclass_match(match: InterclassMatchModel.EditInterclassMatchSchema, session: AsyncSession = Depends(get_session)):
    await InterclassMatchesDB.update_interclass_match(
        InterclassMatch(
            id=match.id,
            date=match.date,
            type=match.type,
            class_one=match.class_one,
            class_two=match.class_two,
        ), session
    )
    return Default.DefaultResponse(status="success", message="Interclass match updated successfully.")

@router.delete(
    "/{reservation_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Interclass Match",
    description="Deletes a interclass match by its ID."
)
async def delete_reservation(reservation_id: int, session: AsyncSession = Depends(get_session)):
    record = await InterclassMatchesDB.get_interclass_match_by_id(reservation_id, session)
    if not record:
        raise HTTPException(status_code=404, detail="Interclass match not found.")
    await InterclassMatchesDB.delete_interclass_match_by_id(reservation_id, session)
    return Default.DefaultResponse(status="success", message="Interclass match deleted.")