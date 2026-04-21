import importlib
import os
import sys
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Timetable as TimetableModel
from app.db import get_session, implicit_session
from app.schemas import Timetable, Default
from app.services import TimetableDB

# Path to the XML parsing scripts directory
_XML_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent.parent.parent / "scripts" / "parse_xml")

router = APIRouter(
    tags=["Timetable"],
    prefix="/api/timetable",
)

@router.get(
    "/group/{group_id}", 
    response_model=list[Timetable.TimetableSchema],
    summary="Get Group Schedule",
    description="Retrieves the complete weekly timetable for a specific student group."
)
async def get_group_schedule(group_id: int, session: AsyncSession = Depends(get_session)):
    return await TimetableDB.get_group_timetable(group_id, session)


@router.post(
    "/save", 
    response_model=Default.DefaultResponse,
    summary="Save Lesson",
    description="Updates or creates a lesson entry while performing conflict checks for teachers and rooms."
)
async def save_lesson(data: Timetable.SaveRequest, session: AsyncSession = Depends(get_session)):
    t_conf, r_conf = await TimetableDB.check_conflicts(
        data.lesson_number,
        data.day_of_week,
        data.teacher_id,
        data.room_id,
        session
    )

    if t_conf or r_conf:
        msg = "\n"
        if t_conf: msg += "Teacher is busy in another class. \n"
        if r_conf: msg += "Room is occupied by another class. \n "
        raise HTTPException(status_code=409, detail=msg)

    new_lesson = TimetableModel(
        lesson_number=data.lesson_number,
        day_of_week=data.day_of_week,
        group_id=data.group_id,
        subject_id=data.subject_id,
        teacher_id=data.teacher_id,
        room_id=data.room_id
    )

    await TimetableDB.upsert_lesson(new_lesson, session)
    return Default.DefaultResponse(status="success", message="Lesson updated")

@router.delete(
    "/clear",
    response_model=Default.DefaultResponse,
    summary="Clear Timetable Lesson",
    description="Removes a specific lesson from the timetable for a given group, day, and lesson number."
)
async def clear_lesson(day: int, lesson: int, group_id: int, session: AsyncSession = Depends(get_session)):
    await TimetableDB.delete_lesson(lesson, day, group_id, session)
    return Default.DefaultResponse(status="success", message="Lesson cleared")


@router.post(
    "/import-xml",
    response_model=Default.DefaultResponse,
    summary="Import XML Timetable",
    description="Imports a full timetable from an ASC XML file. Replaces all existing timetable data."
)
async def import_xml_timetable(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".xml"):
        raise HTTPException(status_code=400, detail="Only .xml files are accepted")

    # Save uploaded file to a temporary location
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".xml")
    try:
        with os.fdopen(tmp_fd, "wb") as f:
            f.write(await file.read())

        # Ensure scripts/parse_xml directory is on sys.path for local imports
        if _XML_SCRIPTS_DIR not in sys.path:
            sys.path.insert(0, _XML_SCRIPTS_DIR)

        # Import parsing modules after sys.path is configured
        parser_mod = importlib.import_module("parser")
        processors_mod = importlib.import_module("processors")

        async with implicit_session() as session:
            async with session.begin():
                await parser_mod.parse_and_import_xml(tmp_path, session)
                await processors_mod.merge_identical_groups(session)
                await processors_mod.split_specific_groups(session)
                await processors_mod.merge_multi_class_lessons(session)
                await processors_mod.rename_subjects_in_db(session)

        return Default.DefaultResponse(status="success", message="XML imported successfully")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {e}")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)