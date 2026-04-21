from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import ShortenLesson
from app.db import get_session
from app.schemas import ShortenLessons as ShortenLessonsModel, Default
from app.services import ShortenLessonsDB, BellsDB

router = APIRouter(
    tags=["Shorten Lessons"],
    prefix="/api/shorten_lessons",
)

@router.get(
    "/get_all",
    response_model=list[ShortenLessonsModel.ShortenLessonResponseSchema],
    summary="Get Shorten Lessons",
    description="Retrieves all dates with shortened lesson schedules."
)
async def get_all(session: AsyncSession = Depends(get_session)):
    records = await ShortenLessonsDB.get_all_shorten_lessons(session=session)
    return [ShortenLessonsModel.ShortenLessonResponseSchema(id=r.id, date=r.date.strftime("%Y-%m-%d"), type=r.type) for r in records]


@router.post(
    "/toggle",
    response_model=Default.DefaultResponse,
    summary="Toggle Shortened Lessons",
    description="Adds or removes shortened schedule for a date."
)
async def toggle(data: ShortenLessonsModel.ShortenLessonSchema, session: AsyncSession = Depends(get_session)):
    date_midnight = data.date.replace(hour=0, minute=0, second=0, microsecond=0)
    type = data.type
    if type == "normal":
        await ShortenLessonsDB.delete_shorten_lessons(date_midnight, session=session)
        return Default.DefaultResponse(status="success", message=f"Shortened lessons for {data.date.strftime('%Y-%m-%d')} removed successfully.")
    
    new = ShortenLesson(date=date_midnight, type=type)
    await ShortenLessonsDB.set_shorten_lessons(new, session=session)
    return Default.DefaultResponse(status="success", message=f"Shortened lessons for {data.date.strftime('%Y-%m-%d')} set to '{type}' successfully.")


@router.get(
    "/bells",
    response_model=list[ShortenLessonsModel.BellSchema],
    summary="Get Bell Schedules",
    description="Retrieves all bell times for normal and shortened schedules."
)
async def get_bells(session: AsyncSession = Depends(get_session)):
    def fmt(t) -> str:
        return f"{t.hour:02d}:{t.minute:02d}"

    bells = await BellsDB.get_bells(session=session)
    return [
        ShortenLessonsModel.BellSchema(
            number=b.number,
            start=fmt(b.start_time),
            end=fmt(b.end_time),
            shorten_start=fmt(b.shorten_start_time) if b.shorten_start_time else None,
            shorten_end=fmt(b.shorten_end_time) if b.shorten_end_time else None,
        )
        for b in bells
    ]