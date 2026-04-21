from email.message import EmailMessage
from typing import Optional

import aiosmtplib
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import SMTP
from app.db import Contact
from app.db import implicit_session


class ContactDB:
    @staticmethod
    async def add_contact(contact: Contact, session: Optional[AsyncSession] = None):
        """Add new contact."""
        async with implicit_session(session) as s:
            s.add(contact)
    
    @staticmethod
    async def get_all_contacts(session: Optional[AsyncSession] = None) -> list[Contact]:
        """Get all contacts sorted by date."""
        async with implicit_session(session) as s:
            query = select(Contact).order_by(Contact.datetime.desc())
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def send_email(sender_email: str, recipient_email: str, subject: str, message: str) -> bool:
        """Send email to admin."""
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg.set_content(message)

        try:
            await aiosmtplib.send(
                msg,
                hostname=SMTP.HOST,
                port=SMTP.PORT,
                username=sender_email,
                password=SMTP.PASSWORD,
                use_tls=True  
            )
            return True
        except Exception as e:
            return False
    