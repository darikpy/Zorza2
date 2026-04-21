import json
import os
import uuid

import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from unidecode import unidecode

from app.core.config import Documents as DocumentsConfig
from app.db import Document, DocumentsGroup
from app.db import get_session
from app.schemas import Documents as DocumentsModel, Default
from app.services import DocumentsDB, DocumentsGroupsDB

router = APIRouter(
    tags=["Documents"],
    prefix="/api/documents",
)

async def process_filename(filename: str, session: AsyncSession = None) -> str:
    file = await DocumentsDB.get_document_by_filename(filename, session=session)
    if file is not None:
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{str(uuid.uuid4())[:3]}{ext}"
    return unidecode(filename)

@router.post(
    "/groups/add",
    response_model=Default.DefaultResponse,
    summary="Add Document Group",
    description="Creates a new document group for organizing documents."
)
async def add_group(request: DocumentsModel.AddDocumentGroupRequest, session: AsyncSession = Depends(get_session)):
    await DocumentsGroupsDB.add_group(DocumentsGroup(name=request.name), session=session)
    return Default.DefaultResponse(status="success", message=f"Group '{request.name}' added successfully")


@router.get(
    "/groups/get_all",
    response_model=DocumentsModel.DocumentGroupsResponse,
    summary="Get All Document Groups",
    description="Retrieves all document groups."
)
async def get_all_groups(session: AsyncSession = Depends(get_session)):
    groups = await DocumentsGroupsDB.get_all_groups(session=session)
    return DocumentsModel.DocumentGroupsResponse(
        groups=[DocumentsModel.DocumentGroup(id=group.id, name=group.name) for group in groups])


@router.get(
    "/groups/get_by_id",
    response_model=DocumentsModel.DocumentGroupResponse,
    summary="Get Document Group by ID",
    description="Retrieves a specific document group by its ID."
)
async def get_group_by_id(group_id: int, session: AsyncSession = Depends(get_session)):
    group = await DocumentsGroupsDB.get_group_by_id(group_id, session=session)
    if not group:
        raise HTTPException(status_code=404, detail=f"Group with ID {group_id} not found")
    return DocumentsModel.DocumentGroupResponse(group=DocumentsModel.DocumentGroup(id=group.id, name=group.name))


@router.delete(
    "/groups/delete_by_id",
    response_model=Default.DefaultResponse,
    summary="Delete Document Group",
    description="Deletes a document group by its ID."
)
async def delete_group_by_id(group_id: int, session: AsyncSession = Depends(get_session)):
    group = await DocumentsGroupsDB.get_group_by_id(group_id, session=session)
    if not group:
        raise HTTPException(status_code=404, detail=f"Group with ID {group_id} not found")
    await DocumentsGroupsDB.delete_group_by_id(group_id, session=session)
    return Default.DefaultResponse(status="success", message=f"Group with ID {group_id} deleted successfully")


@router.post(
    "/documents/add",
    response_model=Default.DefaultResponse,
    summary="Upload Document",
    description="Uploads a new document with metadata to a specific group."
)
async def upload_document(
        file: UploadFile = File(...),
        description_str: str = Form(...),
        session: AsyncSession = Depends(get_session)
):
    if not file.filename.endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(status_code=400, detail="Invalid file type")

    try:
        desc_data = json.loads(description_str)
        description = DocumentsModel.FileDescription(**desc_data)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON in description")

    safe_filename = os.path.basename(file.filename)
    safe_filename = await process_filename(safe_filename, session=session)
    file_path = f"{DocumentsConfig.LOCAL_PATH}/{safe_filename}"
    
    if not os.path.exists(DocumentsConfig.LOCAL_PATH):
        os.makedirs(DocumentsConfig.LOCAL_PATH)
    
    async with aiofiles.open(file_path, 'wb') as out_file:
        while content := await file.read(1024 * 1024):
            await out_file.write(content)

    document = Document(
        name=description.name,
        filename=safe_filename,
        group_id=description.group_id,
    )

    await DocumentsDB.add_document(document, session=session)

    return Default.DefaultResponse(
        status="success",
        message=f"File '{safe_filename}' uploaded successfully"
    )


@router.put(
    "/documents/update_info",
    response_model=Default.DefaultResponse,
    summary="Update Document Info",
    description="Updates document metadata (name)."
)
async def update_document_info(request: DocumentsModel.FileDescriptionUpdate,
                               session: AsyncSession = Depends(get_session)):
    existing_document = await DocumentsDB.get_document_by_id(request.id, session=session)
    if not existing_document:
        raise HTTPException(status_code=404, detail=f"Document with ID '{request.id}' not found")
    existing_document.name = request.name
    await DocumentsDB.update_document(existing_document, session=session)
    return Default.DefaultResponse(status="success", message=f"Document with ID '{request.id}' updated successfully")


@router.put(
    "/documents/update",
    response_model=Default.DefaultResponse,
    summary="Update Document",
    description="Replaces document file and metadata."
)
async def update_upload_document(
        file: UploadFile = File(...),
        description_str: str = Form(...),
        session: AsyncSession = Depends(get_session)
):
    if not file.filename.endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(status_code=400, detail="Invalid file type")

    try:
        desc_data = json.loads(description_str)
        description = DocumentsModel.FileDescriptionUpdate(**desc_data)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON in description")

    existing_document = await DocumentsDB.get_document_by_id(description.id, session=session)

    if not existing_document:
        raise HTTPException(status_code=404, detail=f"Document with ID '{description.id}' not found")

    if os.path.exists(f"{DocumentsConfig.LOCAL_PATH}/{existing_document.filename}"):
        os.remove(f"{DocumentsConfig.LOCAL_PATH}/{existing_document.filename}")
    
    safe_filename = os.path.basename(file.filename)
    safe_filename = await process_filename(safe_filename, session=session)
    file_path = f"{DocumentsConfig.LOCAL_PATH}/{safe_filename}"

    async with aiofiles.open(file_path, 'wb') as out_file:
        while content := await file.read(1024 * 1024):
            await out_file.write(content)

    existing_document.filename = safe_filename
    existing_document.name = description.name

    await DocumentsDB.update_document(existing_document, session=session)

    return Default.DefaultResponse(
        status="success",
        message=f"File '{safe_filename}' updated successfully"
    )

@router.get(
    "/documents/get_by_group",
    response_model=list[DocumentsModel.DocumentResponse],
    summary="Get Documents by Group",
    description="Retrieves all documents belonging to a specific group."
)
async def get_documents_by_group(group_id: int, session: AsyncSession = Depends(get_session)):
    docs = await DocumentsDB.get_documents_by_group_id(group_id, session=session)
    result =  [
        DocumentsModel.DocumentResponse(
            id=doc.id, 
            name=doc.name, 
            file_path=f"{DocumentsConfig.PUBLIC_URL}/{doc.filename}", 
            group_id=doc.group_id,
            updated_at=doc.updated_at or doc.date
        ) for doc in docs
    ]
    return sorted(result, key=lambda x: x.name)

@router.delete(
    "/documents/delete",
    response_model=Default.DefaultResponse,
    summary="Delete Document",
    description="Deletes a document by its ID."
)
async def delete_document(document_id: int, session: AsyncSession = Depends(get_session)):
    document = await DocumentsDB.get_document_by_id(document_id, session=session)
    if not document:
        raise HTTPException(status_code=404, detail=f"Document with ID '{document_id}' not found")
    
    if os.path.exists(f"{DocumentsConfig.LOCAL_PATH}/{document.filename}"):
        os.remove(f"{DocumentsConfig.LOCAL_PATH}/{document.filename}")

    await DocumentsDB.delete_document_by_id(document_id, session=session)
    return Default.DefaultResponse(status="success", message=f"Document with ID '{document_id}' deleted successfully")