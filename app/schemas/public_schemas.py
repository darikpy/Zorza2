from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class Bells:
    class BellModel(BaseModel):
        number: int = Field(..., title="Bell Number")
        start: str = Field(..., title="Bell Start")
        end: str = Field(..., title="Bell End")

    class BellsResponse(BaseModel):
        today_lessons_type: Optional[str] = Field(None, title="Today lesson type (shorten/canceled/None)")
        tomorrow_lessons_type: Optional[str] = Field(None, title="Tomorrow lesson type (shorten/canceled/None)")
        bells: list[Bells.BellModel] = Field(..., title="Bells List")

class Contact:
    class ContactModel(BaseModel):
        email: str = Field(
            ..., 
            title="Contact Email",
            description="User email address for contact.",
            examples=["example@gmail.com"]
        )
        subject: str = Field(
            ...,
            title="Contact Subject",
            description="Subject of the contact message.",
            examples=["Question about timetable"]
        )
        message: str = Field(
            ...,
            title="Contact Message",
            description="Content of the contact message.",
            examples=["Hello, I have a question regarding the timetable for next week..."]
        )
        
class InterclassMatches:
    class InterclassMatchPublicResponse(BaseModel):
        id: int = Field(..., title="Match ID")
        date: datetime = Field(..., title="Match Date")
        type: str = Field(..., title="Match Type")
        class_one: str = Field(..., title="First Class")
        class_two: str = Field(..., title="Second Class")

class RoomReservation:
    class RoomReservationModel(BaseModel):
        id: int = Field(..., title="Room ID")
        lesson_number: int = Field(..., title="Lesson Number")
        date: datetime = Field(..., title="Date of Reservation")
        teacher_id: int = Field(..., title="Teacher ID")
        teacher_full_name: str = Field(..., title="Teacher Full Name")
        teacher_initials: str = Field(..., title="Teacher Initials")
        room_id: int = Field(..., title="Room ID")
        room_name: str = Field(..., title="Room Full Name")
        room_short: str = Field(..., title="Room Short Name")

class Timetable:
    class PublicLessonResponse(BaseModel):
        id: int = Field(
            ..., 
            title="Lesson ID", 
            description="Unique identifier for the specific lesson entry.",
            examples=[12]
        )
        lesson_number: int = Field(
            ..., 
            title="Lesson Number", 
            description="The sequence number of the lesson during the day. (Starting from 0)",
            examples=[1]
        )
        day_of_week: int = Field(
            ..., 
            title="Day of Week", 
            description="Integer representing the day (0 for Monday, 6 for Sunday).",
            examples=[1]
        )
        subject_name: str = Field(
            ..., 
            title="Subject Name", 
            description="Full official title of the academic subject.",
            examples=["Wychowanie Fizyczne"]
        )
        subject_short: str = Field(
            ..., 
            title="Subject Abbreviation", 
            description="Shortened version of the subject name for UI display.",
            examples=["WF"]
        )
        teacher_id: int = Field(
            ..., 
            title="Teacher ID", 
            description="Unique identifier of the assigned primary teacher.",
            examples=[1]
        )
        teacher_initials: str = Field(
            ..., 
            title="Teacher Initials", 
            description="Brief initials used to identify the teacher in compact views.",
            examples=["BL"]
        )
        teacher_full_name: str = Field(
            ..., 
            title="Teacher Full Name", 
            description="Complete first and last name of the instructor.",
            examples=["Beata Laszkiewicz"]
        )
        room_id: int = Field(
            ..., 
            title="Room ID", 
            description="Unique identifier of the assigned classroom.",
            examples=[4]
        )
        room_full: str = Field(
            ...,
            title="Room Full Name",
            description="Complete name or description of the room, including building and floor if applicable.",
            examples=["Sala 28", "AWARYJNA"]
        )
        room_short: str = Field(
            ..., 
            title="Room Code", 
            description="Short designation or number of the room.",
            examples=["28"]
        )
        class_ids: list[dict] = Field(
            [],
            title="Class IDs",
            description="List of class identifiers that attend this lesson.",
            examples=[{"id": 1, "name": "1A"}, {"id": 2, "name": "1B"}]
        )
        group_id: int = Field(
            ..., 
            title="Group ID", 
            description="Identifier for the specific student group.",
            examples=[3]
        )
        group_name: str = Field(
            ..., 
            title="Group Name", 
            description="Descriptive name of the attending student group.",
            examples=["1A Cała klasa"]
        )
        sub_date: Optional[datetime] = Field(
            None,
            title="Date of substitution",
            description="Date only for substitution.",
            examples=["2026-01-01T00:00:00"]
        )
        is_canceled: bool = Field(
            False, 
            title="Cancellation Status", 
            description="Flag indicating if the lesson has been canceled for this date.",
            examples=[False]
        )
        sub_subject_name: Optional[str] = Field(
            None, 
            title="Substitute Subject", 
            description="Name of the replacement subject if a substitution occurs.",
            examples=["Matematyka"]
        )
        sub_teacher_id: Optional[int] = Field(
            None, 
            title="Substitute Teacher ID", 
            description="Identifier of the teacher performing the substitution.",
            examples=[4]
        )
        sub_teacher_initials: Optional[str] = Field(
            None,
            title="Substitute Teacher Initials",
            description="Initials of the substitute teacher for compact display.",
            examples=["Ka"]
        )
        sub_teacher_full_name: Optional[str] = Field(
            None, 
            title="Substitute Name", 
            description="Full name of the replacement instructor.",
            examples=["Agnieszka Kazun"]
        )
        sub_room_id: Optional[int] = Field(
            None,
            title="Substitute Room ID",
            description="Unique identifier of the room used for the substitution.",
            examples=[5]
        )
        sub_room_short: Optional[str] = Field(
            None,
            title="Substitute Room",
            description="Code of the room used for the substitution.",
            examples=["28"]
        )
        sub_room_full: Optional[str] = Field(
            None,
            title="Substitute Room Full Name",
            description="Complete name of the substitute room, including building and floor if applicable.",
            examples=["Sala 28", "AWARYJNA"]
        )
