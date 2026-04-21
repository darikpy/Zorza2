from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Subject
from app.db import get_session
from app.schemas import Subjects, Default
from app.services import SubjectDB

router = APIRouter(
    tags=["Subjects"], 
    prefix="/api/subjects", 
)

@router.post(
    "/add", 
    response_model=Default.DefaultResponse,
    summary="Add New Subject",
    description="Creates a new academic subject entry in the database with an optional abbreviated name."
)    
async def add_subject_handler(subject: Subjects.SubjectSchema, session: AsyncSession = Depends(get_session)):
    new_subject = Subject(
        name=subject.name,
        short_name=subject.short_name
    )
    await SubjectDB.add_subject(new_subject, session=session)
    return Default.DefaultResponse(status="success", message="Subject added successfully.")

@router.get(
    "/get_all", 
    response_model=list[Subjects.SubjectSchema],
    summary="Get All Subjects",
    description="Retrieves a complete list of all academic subjects registered in the system."
)
async def get_all_subjects_handler(session: AsyncSession = Depends(get_session)):
    subjects = await SubjectDB.get_all_subjects(session=session)
    return [
        Subjects.SubjectSchema(
            id=subject.id,
            name=subject.name,
            short_name=subject.short_name
        )
        for subject in subjects
    ]

@router.get(
    "/get/{subject_id}", 
    response_model=Optional[Subjects.SubjectSchema],
    summary="Get Subject by ID",
    description="Fetches detailed information for a specific subject using its unique identifier."
)
async def get_subject_by_id_handler(subject_id: int, session: AsyncSession = Depends(get_session)):
    subject = await SubjectDB.get_subject_by_id(subject_id, session=session)
    if subject:
        return Subjects.SubjectSchema(id=subject.id, name=subject.name, short_name=subject.short_name)
    return Default.DefaultResponse(status="error", message="Subject not found.")

@router.put(
    "/update/{subject_id}",
    response_model=Default.DefaultResponse,
    summary="Update Subject",
    description="Updates the name and short name of an existing subject."
)
async def update_subject_handler(subject_id: int, subject: Subjects.SubjectSchema, session: AsyncSession = Depends(get_session)):
    existing = await SubjectDB.get_subject_by_id(subject_id, session=session)
    if existing:
        existing.name = subject.name
        existing.short_name = subject.short_name or subject.name
        await SubjectDB.update_subject(existing, session=session)
        return Default.DefaultResponse(status="success", message="Subject updated successfully.")
    return Default.DefaultResponse(status="error", message="Subject not found.")

@router.delete(
    "/delete/{subject_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Subject",
    description="Permanently removes a subject record from the database based on the provided ID."
)
async def delete_subject_by_id_handler(subject_id: int, session: AsyncSession = Depends(get_session)):
    subject = await SubjectDB.get_subject_by_id(subject_id, session=session)
    if subject:
        await SubjectDB.delete_subject_by_id(subject_id, session=session)
        return Default.DefaultResponse(status="success", message="Subject deleted successfully.")
    return Default.DefaultResponse(status="error", message="Subject not found.")