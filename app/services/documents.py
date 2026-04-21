from typing import Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Document, DocumentsGroup
from app.db import implicit_session


class DocumentsGroupsDB:
    @staticmethod
    async def add_group(group: DocumentsGroup, session: Optional[AsyncSession] = None):
        """Add new document group."""
        async with implicit_session(session) as s:
            s.add(group)
    
    @staticmethod
    async def get_all_groups(session: Optional[AsyncSession] = None) -> list[DocumentsGroup]:
        """Get all document groups."""
        async with implicit_session(session) as s:
            query = select(DocumentsGroup)
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def get_group_by_id(group_id: int, session: Optional[AsyncSession] = None) -> DocumentsGroup | None:
        """Get document group by ID."""
        async with implicit_session(session) as s:
            query = select(DocumentsGroup).where(DocumentsGroup.id == group_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_group_by_id(group_id: int, session: Optional[AsyncSession] = None):
        """Delete document group by ID."""
        async with implicit_session(session) as s:
            group = await DocumentsGroupsDB.get_group_by_id(group_id, session=s)
            if group:
                await s.delete_absence(group)

    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all documents and groups."""
        async with implicit_session(session) as s:
            await s.execute(delete(DocumentsGroup))


class DocumentsDB:
    @staticmethod
    async def add_document(document: Document, session: Optional[AsyncSession] = None):
        """Add new document."""
        async with implicit_session(session) as s:
            s.add(document)
    
    @staticmethod
    async def update_document(document: Document, session: Optional[AsyncSession] = None):
        """Update existing document."""
        async with implicit_session(session) as s:
            await s.merge(document)
    
    @staticmethod
    async def get_all_documents(session: Optional[AsyncSession] = None) -> list[Document]:
        """Get all documents."""
        async with implicit_session(session) as s:
            query = select(Document)
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def get_documents_by_group_id(group_id: int, session: Optional[AsyncSession] = None) -> list[Document]:
        """Get documents belonging to a group."""
        async with implicit_session(session) as s:
            query = select(Document).where(Document.group_id == group_id)
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def get_document_by_id(document_id: int, session: Optional[AsyncSession] = None) -> Document | None:
        """Get document by ID."""
        async with implicit_session(session) as s:
            query = select(Document).where(Document.id == document_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def get_document_by_filename(filename: str, session: Optional[AsyncSession] = None) -> Document | None:
        """Get document by filename."""
        async with implicit_session(session) as s:
            query = select(Document).where(Document.filename == filename)
            result = await s.execute(query)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_document_by_id(document_id: int, session: Optional[AsyncSession] = None):
        """Delete document by ID."""
        async with implicit_session(session) as s:
            document = await DocumentsDB.get_document_by_id(document_id, session=s)
            if document:
                await s.delete_absence(document)
    
    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        """Delete all documents and groups."""
        async with implicit_session(session) as s:
            await s.execute(delete(Document))
