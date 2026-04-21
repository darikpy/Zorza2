from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Documents
from app.db import get_session
from app.schemas import Documents as DocumentsModel
from app.services import DocumentsGroupsDB, DocumentsDB

router = APIRouter(
    tags=["Documents"], 
    prefix="/api/public/documents", 
)

@router.get(
    "/groups/get_all",
    response_model=DocumentsModel.DocumentGroupsResponse,
    summary="Get All Document Groups",
    description="Retrieves all document groups for public access."
)
async def get_all_groups(session: AsyncSession = Depends(get_session)):
    groups = await DocumentsGroupsDB.get_all_groups(session=session)
    return DocumentsModel.DocumentGroupsResponse(
        groups=[DocumentsModel.DocumentGroup(id=group.id, name=group.name) for group in groups])


@router.get(
    "/groups/get_by_id",
    response_model=DocumentsModel.DocumentGroupResponse,
    summary="Get Document Group by ID",
    description="Retrieves a specific document group."
)
async def get_group_by_id(group_id: int, session: AsyncSession = Depends(get_session)):
    group = await DocumentsGroupsDB.get_group_by_id(group_id, session=session)
    if not group:
        raise HTTPException(status_code=404, detail=f"Group with ID {group_id} not found")
    return DocumentsModel.DocumentGroupResponse(group=DocumentsModel.DocumentGroup(id=group.id, name=group.name))

@router.get(
    "/get_by_group",
    response_model=list[DocumentsModel.DocumentResponse],
    summary="Get Documents by Group",
    description="Retrieves documents from a specific group."
)
async def get_documents_by_group(group_id: int, session: AsyncSession = Depends(get_session)):
    docs = await DocumentsDB.get_documents_by_group_id(group_id, session=session)
    
    result = [
        DocumentsModel.DocumentResponse(
            id=doc.id, 
            name=doc.name, 
            file_path=f"{Documents.PUBLIC_URL}/{doc.filename}", 
            group_id=doc.group_id,
            updated_at=doc.updated_at or doc.date
        ) for doc in docs
    ]
    return sorted(result, key=lambda x: x.name) 
