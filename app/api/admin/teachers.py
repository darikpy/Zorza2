from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Teacher
from app.db import get_session
from app.schemas import Teachers, Default
from app.services import TeacherDB

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT.parent / "frontend"

router = APIRouter(tags=["Teachers"], prefix="/api/teachers")

@router.post(
    "/add", 
    summary="Add a new teacher",
    description="Add a new teacher to the database. Requires teacher details in the request body.",
    response_model=Default.DefaultResponse
)    
async def add_teacher_handler(teacher: Teachers.TeacherSchema, session: AsyncSession = Depends(get_session)):
    new_teacher = Teacher(
        first_name=teacher.first_name,
        second_name=teacher.second_name,
        initials=teacher.initials
    )
    await TeacherDB.add_teacher(new_teacher, session=session)
    return Default.DefaultResponse(
        status="success",
        message=f"Teacher {teacher.first_name} {teacher.second_name} added successfully."
    )

@router.get(
    "/get_all",
    summary="Get all teachers",
    description="Retrieve a list of all teachers in the database.",
    response_model=list[Teachers.TeacherSchema]
)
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
    "/get/{teacher_id}",
    summary="Get teacher by ID",
    description="Retrieve details of a specific teacher by their ID.",
    response_model=Optional[Teachers.TeacherSchema]
)
async def get_teacher_by_id_handler(teacher_id: int, session: AsyncSession = Depends(get_session)):
    teacher = await TeacherDB.get_teacher_by_id(teacher_id, session=session)
    if teacher:
        return Teachers.TeacherSchema(
            first_name=teacher.first_name,
            second_name=teacher.second_name,
            initials=teacher.initials
        )
    return Default.DefaultResponse(
        status="error",
        message=f"Teacher with ID {teacher_id} not found."
    )

@router.put(
    "/update/{teacher_id}",
    summary="Update teacher by ID",
    description="Update first name, last name and initials of an existing teacher.",
    response_model=Default.DefaultResponse
)
async def update_teacher_handler(teacher_id: int, teacher: Teachers.TeacherSchema, session: AsyncSession = Depends(get_session)):
    existing = await TeacherDB.get_teacher_by_id(teacher_id, session=session)
    if existing:
        existing.first_name = teacher.first_name
        existing.second_name = teacher.second_name
        existing.initials = teacher.initials
        await TeacherDB.update_teacher(existing, session=session)
        return Default.DefaultResponse(status="success", message=f"Teacher {teacher_id} updated successfully.")
    return Default.DefaultResponse(status="error", message=f"Teacher with ID {teacher_id} not found.")

@router.delete(
    "/delete/{teacher_id}",
    summary="Delete teacher by ID",
    description="Delete a specific teacher from the database by their ID.",
    response_model=Default.DefaultResponse
)
async def delete_teacher_by_id_handler(teacher_id: int, session: AsyncSession = Depends(get_session)):
    teacher = await TeacherDB.get_teacher_by_id(teacher_id, session=session)
    if teacher:
        await TeacherDB.delete_teacher_by_id(teacher_id, session=session)
        return Default.DefaultResponse(
            status="success",
            message=f"Teacher with ID {teacher_id} deleted successfully."
        )
    return Default.DefaultResponse(
        status="error",
        message=f"Teacher with ID {teacher_id} not found."
    )
