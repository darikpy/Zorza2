import logging
import os
import tempfile
from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Substitution as SubstitutionModel
from app.db import get_session
from app.schemas import Substitutions, Teachers, Default
from app.services import SubstitutionDB, SubjectDB, TimetableDB
from app.services import generate_substitutions_pdf, TeacherSubstitutionGroup, SubstitutionItem, format_date

router = APIRouter(
    tags=["Substitutions"],
    prefix="/api/substitutions",
)


class PrintPdfSchema(BaseModel):
    date: str
    teacher_ids: list[int]


@router.get(
    "/active_teachers/{day_of_week}", 
    response_model=list[Teachers.TeacherSchema],
    summary="Get Active Teachers",
    description="Retrieves a list of teachers who have scheduled lessons on a specific day of the week."
)
async def get_active_teachers(day_of_week: int, session: AsyncSession = Depends(get_session)):
    teachers = await SubstitutionDB.get_active_teachers_by_day(day_of_week, session)
    return [
        Teachers.TeacherSchema(
            id=t.id,
            first_name=t.first_name,
            second_name=t.second_name,
            initials=t.initials
        ) for t in teachers
    ]


@router.get(
    "/daily_lessons/{teacher_id}/{day_of_week}", 
    response_model=list[Substitutions.DailyLessonResponse],
    summary="Get Daily Lessons",
    description="Fetches all lessons for a specific teacher on a given day, including any existing substitution data."
)
async def get_daily_lessons(teacher_id: int, day_of_week: int, date: str, session: AsyncSession = Depends(get_session)):
    target_date = datetime.fromisoformat(date)
    records = await SubstitutionDB.get_daily_lessons(teacher_id, day_of_week, target_date, session)

    response = []
    for timetable, sub in records:
        response.append(Substitutions.DailyLessonResponse(
            timetable_id=timetable.id,
            lesson_number=timetable.lesson_number,
            group_id=timetable.group_id,
            original_subject_id=timetable.subject_id,
            original_room_id=timetable.room_id,
            original_teacher_id=timetable.teacher_id,
            sub_id=sub.id if sub else None,
            sub_lesson_name=sub.lesson_name if sub else None,
            sub_teacher_id=sub.teacher_id if sub else None,
            sub_room_id=sub.room_id if sub else None
        ))
    return response


@router.post(
    "/save", 
    response_model=Default.DefaultResponse,
    summary="Save Substitution",
    description="Creates or updates a substitution record for a specific lesson on a given date."
)
async def save_substitution(data: Substitutions.SubSchema, session: AsyncSession = Depends(get_session)):
    new_sub = SubstitutionModel(
        date=data.date,
        lesson_id=data.lesson_id,
        lesson_name=data.lesson_name,
        teacher_id=data.teacher_id,
        room_id=data.room_id
    )
    if not data.lesson_name:
        try:
            timetable_lesson = await TimetableDB.get_lesson_by_id(data.lesson_id, session)
            subject_id = timetable_lesson.subject_id
            if subject_id and str(subject_id).isdigit():
                subject = await SubjectDB.get_subject_by_id(int(str(subject_id)), session)
                new_sub.lesson_name = subject.name if subject else "Nie zaznaczono"
        
        except Exception as e:
            logging.exception("Error fetching lesson or subject for substitution: %s", e)
            new_sub.lesson_name = "Nie zaznaczono"
    
    await SubstitutionDB.upsert_substitution(new_sub, session)
    return Default.DefaultResponse(status="success", message="Substitution saved.")


@router.post(
    "/import_csv",
    response_model=Default.DefaultResponse,
    summary="Import Substitutions from CSV",
    description="Imports substitutions from an uploaded CSV file (columns: date, period, teacher, substitute)."
)
async def import_substitutions_csv(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session)
):
    contents = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode='wb') as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        from scripts.parse_csv.parser import import_substitutions_from_csv
        success = await import_substitutions_from_csv(tmp_path, session)
    finally:
        os.unlink(tmp_path)

    if success:
        return Default.DefaultResponse(status="success", message="CSV imported successfully.")
    return Default.DefaultResponse(status="error", message="Import failed: file not found or empty.")


@router.delete(
    "/delete/{lesson_id}",
    response_model=Default.DefaultResponse,
    summary="Revert Substitution",
    description="Removes a substitution record and reverts the lesson to its original state for the specified date."
)
async def revert_substitution(lesson_id: int, date: str, session: AsyncSession = Depends(get_session)):
    target_date = datetime.fromisoformat(date)
    await SubstitutionDB.delete_substitution(lesson_id, target_date, session)
    return Default.DefaultResponse(status="success", message="Substitution reverted.")


@router.get(
    "/teachers_with_substitutions",
    response_model=list[Teachers.TeacherSchema],
    summary="Get Teachers With Substitutions",
    description="Returns teachers who have substitution records on a specific date."
)
async def get_teachers_with_substitutions(date: str, session: AsyncSession = Depends(get_session)):
    target_date = datetime.fromisoformat(date)
    teachers = await SubstitutionDB.get_teachers_with_substitutions_on_date(target_date, session)
    return [
        Teachers.TeacherSchema(
            id=t.id,
            first_name=t.first_name,
            second_name=t.second_name,
            initials=t.initials
        ) for t in teachers
    ]


@router.post(
    "/generate_pdf",
    summary="Generate Substitutions PDF",
    description="Generates a PDF document with substitution data for selected teachers on a given date."
)
async def generate_substitutions_pdf_endpoint(data: PrintPdfSchema, session: AsyncSession = Depends(get_session)):
    target_date = datetime.fromisoformat(data.date)
    records = await SubstitutionDB.get_all_substitutions_week(target_date, target_date, session)

    teacher_id_set = set(data.teacher_ids)
    grouped = defaultdict(list)
    teacher_name_map = {}

    for row in records:
        timetable, subject, teacher, room, group, sub, sub_teacher, sub_room = row
        if teacher.id in teacher_id_set:
            grouped[teacher.id].append(row)
            teacher_name_map[teacher.id] = f"{teacher.first_name} {teacher.second_name}"

    date_str = target_date.strftime("%d.%m.%Y")
    groups = []

    for tid in data.teacher_ids:
        if tid not in grouped:
            continue
        rows = grouped[tid]
        items = []
        for i, row in enumerate(rows, 1):
            timetable, subject, teacher, room, group, sub, sub_teacher, sub_room = row
            sub_name = f"{sub_teacher.first_name} {sub_teacher.second_name}" if sub_teacher else "-"
            room_name = (sub_room.short_name if sub_room else None) or (room.short_name if room else "-")
            items.append(SubstitutionItem(
                no=i,
                substitute=sub_name,
                group=group.name if group else "-",
                room=room_name
            ))
        groups.append(TeacherSubstitutionGroup(
            date_info=format_date(date_str),
            teacher_name=teacher_name_map[tid],
            items=items
        ))

    pdf_bytes = generate_substitutions_pdf(groups)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "inline; filename=zastepstwa.pdf"}
    )