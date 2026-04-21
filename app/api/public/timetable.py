from datetime import datetime, timedelta, time, date
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.params import Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import cache_response
from app.core.config import Timings
from app.db import get_session
from app.schemas import Rooms, Teachers, Classes, Groups, GroupAbsences
from app.schemas.public_schemas import Bells as BellsModel
from app.schemas.public_schemas import Timetable, RoomReservation
from app.services import TimetableDB, RoomDB, TeacherDB, ClassDB, BellsDB, GroupAbsenceDB, GroupDB, RoomReservationDB, \
    SubstitutionDB, ShortenLessonsDB

router = APIRouter(
    tags=["Timetable"], 
    prefix="/api/public", 
)

@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_classes_by_groups(session: Optional[AsyncSession] = None) -> dict[int, list[Classes.ClassSchema]]:
    classes = await ClassDB.get_all_classes(session=session)
    classes_by_groups = {}
    for c in classes:
        for group_id in c.group_ids or []:
            if group_id not in classes_by_groups:
                classes_by_groups[group_id] = []
            classes_by_groups[group_id].append(Classes.ClassSchema(
                id=c.id,
                name=c.name,
                group_ids=c.group_ids or []
            ))
    
    return classes_by_groups

@router.get(
    "/timetable/week",
    response_model=list[Timetable.PublicLessonResponse],
    summary="Get Weekly Timetable",
    description="Retrieves timetable for a week by entity (teacher, class, room)."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_public_week_timetable(
        entity_type: str = Query(..., description="Type of the entity.", examples=["teacher", "class", "room"]),
        entity_id: int = Query(..., description="ID of the entity.", examples=[1, 2, 3]),
        date: str = Query(..., description="Any date within the week to retrieve the timetable for (ISO format 2026-01-01).", examples=["2026-01-01"]),
        session: AsyncSession = Depends(get_session)
):
    target_date = datetime.fromisoformat(date).replace(hour=0, minute=0, second=0, microsecond=0)
    today_midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_of_week = min(target_date - timedelta(days=target_date.weekday()), today_midnight)
    end_of_week = start_of_week + timedelta(days=6, hours=23, minutes=59, seconds=59)
    
    records = await TimetableDB.get_public_week(
        entity_type, entity_id, start_of_week, end_of_week, session
    )
    
    classes_by_groups = await get_classes_by_groups(session=session)

    response = []
    for lesson, subject, teacher, room, group, substitution, sub_teacher, sub_room in records:
        is_canceled = False
        if substitution and substitution.lesson_name and substitution.lesson_name.lower() == "odwołane":
            is_canceled = True

        response.append(Timetable.PublicLessonResponse(
            id=lesson.id,
            lesson_number=lesson.lesson_number,
            day_of_week=lesson.day_of_week,
            subject_name=subject.name,
            subject_short=subject.short_name,
            teacher_id=teacher.id,
            teacher_initials=teacher.initials,
            teacher_full_name=f"{teacher.first_name} {teacher.second_name}",
            room_id=room.id,
            room_full=room.name,
            room_short=room.short_name,
            class_ids=[{"id": c.id, "name": c.name} for c in classes_by_groups.get(group.id, [])],
            group_id=group.id,
            group_name=group.name,
            sub_date=substitution.date if substitution else None,
            is_canceled=is_canceled,
            sub_subject_name=substitution.lesson_name if substitution and not is_canceled else None,
            sub_teacher_id=sub_teacher.id if sub_teacher else None,
            sub_teacher_initials=sub_teacher.initials if sub_teacher else None,
            sub_teacher_full_name=f"{sub_teacher.first_name} {sub_teacher.second_name}" if sub_teacher else None,
            sub_room_id=sub_room.id if sub_room else None,
            sub_room_short=sub_room.short_name if sub_room else None,
            sub_room_full=sub_room.name if sub_room else None
        ))

    return response

@router.get(
    "/substitutions/week",
    response_model=list[Timetable.PublicLessonResponse],
    summary="Get All Substitutions for Week",
    description="Retrieves a complete list of all substitutions across all groups for a specified week."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_public_week_substitutions(
        date: str = Query(...,
                          description="Any date within the week to retrieve the substitutions for (ISO format 2026-01-01).",
                          examples=["2026-01-01"]),
        session: AsyncSession = Depends(get_session)
):
    target_date = datetime.fromisoformat(date).replace(hour=0, minute=0, second=0, microsecond=0)
    today_midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_of_week = min(target_date - timedelta(days=target_date.weekday()), today_midnight)
    end_of_week = start_of_week + timedelta(days=30, hours=23, minutes=59, seconds=59)

    records = await SubstitutionDB.get_all_substitutions_week(start_of_week, end_of_week, session)

    classes_by_groups = await get_classes_by_groups(session=session)

    response = []
    for lesson, subject, teacher, room, group, substitution, sub_teacher, sub_room in records:
        is_canceled = False
        if substitution and substitution.lesson_name and substitution.lesson_name.lower() == "odwołane":
            is_canceled = True

        response.append(Timetable.PublicLessonResponse(
            id=lesson.id,
            lesson_number=lesson.lesson_number,
            day_of_week=lesson.day_of_week,
            subject_name=subject.name,
            subject_short=subject.short_name,
            teacher_id=teacher.id,
            teacher_initials=teacher.initials,
            teacher_full_name=f"{teacher.first_name} {teacher.second_name}",
            room_id=room.id,
            room_full=room.name,
            room_short=room.short_name,
            class_ids=[{"id": c.id, "name": c.name} for c in classes_by_groups.get(group.id, [])],
            group_id=group.id,
            group_name=group.name,
            sub_date=substitution.date,
            is_canceled=is_canceled,
            sub_subject_name=substitution.lesson_name if substitution and not is_canceled else None,
            sub_teacher_id=sub_teacher.id if sub_teacher else None,
            sub_teacher_initials=sub_teacher.initials if sub_teacher else None,
            sub_teacher_full_name=f"{sub_teacher.first_name} {sub_teacher.second_name}" if sub_teacher else None,
            sub_room_id=sub_room.id if sub_room else None,
            sub_room_short=sub_room.short_name if sub_room else None,
            sub_room_full=sub_room.name if sub_room else None
        ))

    return response

@router.get(
    "/classes/get_all",
    response_model=list[Classes.ClassSchema],
    summary="Get All Classes",
    description="Retrieves all registered classes."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_all_classes_handler(session: AsyncSession = Depends(get_session)):
    classes = await ClassDB.get_all_classes(session=session)
    return [
        Classes.ClassSchema(
            id=c.id,
            name=c.name,
            group_ids=c.group_ids or []
        )
        for c in classes
    ]

@router.get(
    "/teachers/get_all",
    summary="Get All Teachers",
    description="Retrieves all registered teachers.",
    response_model=list[Teachers.TeacherSchema]
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_all_teachers_handler(session: AsyncSession = Depends(get_session)):
    teachers = await TeacherDB.get_all_teachers(session=session)
    return [
        Teachers.TeacherSchema(
            id=teacher.id,
            first_name=teacher.first_name,
            second_name=teacher.second_name,
            initials=teacher.initials
        )
        for teacher in teachers
    ]

@router.get(
    "/rooms/get_all",
    response_model=list[Rooms.RoomSchema],
    summary="Get All Rooms",
    description="Retrieves all registered rooms and facilities."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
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
    "/groups/get_all",
    response_model=list[Groups.GroupSchema],
    summary="Get All Groups",
    description="Retrieves all student groups."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_groups_handler(session: AsyncSession = Depends(get_session)):
    classes = await GroupDB.get_all_groups(session=session)
    groups = [Groups.GroupSchema(
            id=c.id,
            name=c.name,
        ) for c in classes
    ]
    
    return groups

@router.get(
    "/classes/get_by_group_id",
    response_model=list[Classes.ClassSchema],
    summary="Get Classes by Group",
    description="Retrieves classes associated with a group."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_classes_by_group_id_handler(group_id: int = Query(..., description="ID of the group to retrieve classes for.", examples=[1, 2, 3]), session: AsyncSession = Depends(get_session)):
    classes = await ClassDB.get_classes_by_group_id(group_id, session=session)
    return [
        Classes.ClassSchema(
            id=c.id,
            name=c.name,
            group_ids=c.group_ids or []
        )
        for c in classes
    ]

@router.get(
    "/bells/get_all",
    response_model=BellsModel.BellsResponse,
    summary="Get Bell Schedule",
    description="Retrieves bell times and lesson type info."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_bells_handler(session: AsyncSession = Depends(get_session)):
    def format_time(t: time) -> str:
        return f"{t.hour}:{t.minute:02d}"
    
    today = datetime.today()
    tomorrow = datetime.today() + timedelta(days=1) 
    today_shorten = await ShortenLessonsDB.get_shorten_lessons(today, session=session)
    tomorrow_shorten = await ShortenLessonsDB.get_shorten_lessons(tomorrow, session=session)

    today_type = today_shorten.type if today_shorten else None
    tomorrow_type = tomorrow_shorten.type if tomorrow_shorten else None
    
    bells = await BellsDB.get_bells(session=session)
    if today_type == "shorten":
        result_bells = [BellsModel.BellModel(number=bell.number, start=format_time(bell.shorten_start_time), end=format_time(bell.shorten_end_time)) for bell in bells]
    else:
        result_bells = [BellsModel.BellModel(number=bell.number, start=format_time(bell.start_time), end=format_time(bell.end_time)) for bell in bells]
    
    return BellsModel.BellsResponse(
        today_lessons_type=today_type,
        tomorrow_lessons_type=tomorrow_type,
        bells=result_bells,
    )

@router.get(
    "/room_reservations/get_all",
    summary="Get Future Room Reservations",
    description="Returns all upcoming room reservations (today and beyond) with enriched teacher and room info.",
    response_model=list[RoomReservation.RoomReservationModel]
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_room_reservations(session: AsyncSession = Depends(get_session)):
    today = date.today()
    all_reservations = await RoomReservationDB.get_all_reservations(session)
    all_records = [r for r in all_reservations if r.date.date() >= today]

    if not all_records:
        return []

    teachers = await TeacherDB.get_all_teachers(session)
    rooms = await RoomDB.get_all_rooms(session)

    teacher_map = {t.id: t for t in teachers}
    room_map = {r.id: r for r in rooms}

    result = []
    for r in all_records:
        teacher = teacher_map.get(r.teacher_id)
        room = room_map.get(r.room_id)
        result.append(
            RoomReservation.RoomReservationModel(
                id=r.id,
                lesson_number=r.lesson_number,
                date=r.date,
                teacher_id=r.teacher_id,
                teacher_full_name=f"{teacher.first_name} {teacher.second_name}" if teacher else "",
                teacher_initials=teacher.initials if teacher else "",
                room_id=r.room_id,
                room_name=room.name if room else "",
                room_short=room.short_name if room else "",
            )
        )

    return result


@router.get(
    "/group_absences/get_all",
    response_model=list[GroupAbsences.GroupAbsenceResponse],
    summary="Get Group Absences",
    description="Returns all upcoming group absences (today and beyond)."
)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def get_all(session: AsyncSession = Depends(get_session)):
    today = date.today()
    records = await GroupAbsenceDB.get_all(session)

    return [
        GroupAbsences.GroupAbsenceResponse(
            id=r.id,
            date=r.date,
            group_id=r.group_id,
            from_lesson_id=r.from_lesson_id,
            to_lesson_id=r.to_lesson_id,
            reason=r.reason
        )
        for r in records if r.date.date() >= today
    ]

