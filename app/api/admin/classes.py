from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Class
from app.db import get_session
from app.schemas import Classes, Default
from app.services import ClassDB

router = APIRouter(
    tags=["Classes"], 
    prefix="/api/classes", 
)

@router.post(
    "/add", 
    response_model=Default.DefaultResponse,
    summary="Add New Class",
    description="Creates a new class record in the database with an initial empty group list."
)    
async def add_class_handler(class_data: Classes.ClassSchema, session: AsyncSession = Depends(get_session)):
    class_name = class_data.name.replace("Klasa", "").strip().upper()
    new_class = Class(name=class_name, group_ids=[])
    await ClassDB.add_class(new_class, session=session)
    return Default.DefaultResponse(status="success", message="Class added successfully.")

@router.get(
    "/get_all", 
    response_model=list[Classes.ClassSchema],
    summary="Get All Classes",
    description="Retrieves a complete list of all registered classes from the system."
)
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
    "/get/{class_id}", 
    response_model=Classes.ClassSchema,
    summary="Get Class by ID",
    description="Fetches detailed information for a specific class using its unique identifier."
)
async def get_class_by_id_handler(class_id: int, session: AsyncSession = Depends(get_session)):
    class_obj = await ClassDB.get_class_by_id(class_id, session=session)
    if class_obj:
        return Classes.ClassSchema(id=class_obj.id, name=class_obj.name, group_ids=class_obj.group_ids or [])
    raise HTTPException(status_code=404, detail="Class not found.")

@router.delete(
    "/delete/{class_id}", 
    response_model=Default.DefaultResponse,
    summary="Delete Class",
    description="Permanently removes a class record from the database based on the provided ID."
)
async def delete_class_by_id_handler(class_id: int, session: AsyncSession = Depends(get_session)):
    class_obj = await ClassDB.get_class_by_id(class_id, session=session)
    if class_obj:
        await ClassDB.delete_class_by_id(class_id, session=session)
        return Default.DefaultResponse(status="success", message="Class deleted successfully.")
    raise HTTPException(status_code=404, detail="Class not found.")

@router.post(
    "/{class_id}/toggle_group/{group_id}", 
    response_model=Default.DefaultResponse,
    summary="Toggle Class Group",
    description="Adds or removes a group association for a specific class by toggling the group ID."
)
async def toggle_class_group_handler(class_id: int, group_id: int, session: AsyncSession = Depends(get_session)):
    await ClassDB.toggle_group(class_id, group_id, session=session)
    return Default.DefaultResponse(status="success", message="Group toggled successfully.")