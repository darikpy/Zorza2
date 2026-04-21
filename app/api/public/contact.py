import re

from fastapi import APIRouter, Depends
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import SMTP, limiter
from app.db import Contact as ContactDBModel
from app.db import get_session
from app.schemas import Contact, Default
from app.services import AdminDB, ContactDB

router = APIRouter(
    tags=["Contact"],
    prefix="/api/public/contact",
)

@router.post(
    "/send",
    summary="Send Contact Message",
    description="Endpoint to send a contact message to the administration. The message will be sent to the administration's email address and will include the sender's name, email, and message content. This allows users to easily reach out with questions, feedback, or concerns.",
    response_model=Default.DefaultResponse
)
@limiter.limit("5/day")
async def send_contact_message(request: Request, data: Contact.ContactModel, session: AsyncSession = Depends(get_session)):
    def is_valid_email(email: str) -> bool:
        pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'

        if re.match(pattern, email):
            return True
        return False
    
    if not is_valid_email(data.email):
        return JSONResponse(
            status_code=400,
            content=Default.DefaultResponse(status="error", message="Cannot suggest interclass match for past date.").model_dump()
        )
    
    await ContactDB.add_contact(ContactDBModel(sender=data.email, subject=data.subject, content=data.message), session=session)
    
    admins = await AdminDB.get_all_admins(session=session)
    for admin in admins:
        if is_valid_email(admin.email):
            await ContactDB.send_email(sender_email=SMTP.FROM_EMAIL, recipient_email=admin.email, subject=data.subject, message=data.message + f"\n\nSender: {data.email}") 
    
    return Default.DefaultResponse(status="success", message="Message sent successfully")
            
