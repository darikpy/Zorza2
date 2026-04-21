from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Group
from app.db import get_session
from app.schemas import Groups, Default
from app.services import GroupDB

router = APIRouter(
    tags=["Groups"], 
    prefix="/api/groups", 
)

@router.post(
    "/add", 
    response_model=Default.DefaultResponse,
    summary="Add New Group",
    description="Registers a new student group in the database."
)    
async def add_group_handler(group_data: Groups.GroupSchema, session: AsyncSession = Depends(get_session)):
    new_group = Group(name=group_data.name)
    await GroupDB.add_group(new_group, session=session)
    return Default.DefaultResponse(status="success", message="Group added successfully.")

@router.get(
    "/get_all", 
    response_model=list[Groups.GroupSchema],
    summary="Get All Groups",
    description="Returns a list of all student groups available in the system."
)
async def get_all_groups_handler(session: AsyncSession = Depends(get_session)):
    groups = await GroupDB.get_all_groups(session=session)
    return [
        Groups.GroupSchema(
            id=g.id,
            name=g.name
        )
        for g in groups
    ]

@router.get(
    "/get/{group_id}", 
    response_model=Optional[Groups.GroupSchema],
    summary="Get Group by ID",
    description="Retrieves the details of a specific group by its unique ID."
)
async def get_group_by_id_handler(group_id: int, session: AsyncSession = Depends(get_session)):
    group_obj = await GroupDB.get_group_by_id(group_id, session=session)
    if group_obj:
        return Groups.GroupSchema(id=group_obj.id, name=group_obj.name)
    return Default.DefaultResponse(status="error", message="Group not found.")

@router.put(
    "/update/{group_id}",
    response_model=Default.DefaultResponse,
    summary="Update Group",
    description="Updates the name of an existing student group."
)
async def update_group_handler(group_id: int, group_data: Groups.GroupSchema, session: AsyncSession = Depends(get_session)):
    existing = await GroupDB.get_group_by_id(group_id, session=session)
    if existing:
        existing.name = group_data.name
        await GroupDB.update_group(existing, session=session)
        return Default.DefaultResponse(status="success", message="Group updated successfully.")
    return Default.DefaultResponse(status="error", message="Group not found.")

@router.delete(
    "/delete/{group_id}",
    response_model=Default.DefaultResponse,
    summary="Delete Group",
    description="Removes the specified group record from the system."
)
async def delete_group_by_id_handler(group_id: int, session: AsyncSession = Depends(get_session)):
    group_obj = await GroupDB.get_group_by_id(group_id, session=session)
    if group_obj:
        await GroupDB.delete_group_by_id(group_id, session=session)
        return Default.DefaultResponse(status="success", message="Group deleted successfully.")
    return Default.DefaultResponse(status="error", message="Group not found.")