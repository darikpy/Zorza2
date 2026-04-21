from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class Classes:
    class ClassSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Class ID",
            description="Unique identifier for the school class.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="Class Name",
            description="The name of the class or grade level.",
            examples=["1A"]
        )
        group_ids: Optional[list[int]] = Field(
            None,
            title="Group IDs",
            description="List of identifiers for sub-groups within this class.",
            examples=[[1, 2, 3]]
        )


class Default:
    class DefaultResponse(BaseModel):
        status: str = Field(
            "success",
            title="Status",
            description="Indicates the result of the operation.",
            examples=["success"]
        )
        message: Optional[str] = Field(
            None,
            title="Message",
            description="Provides additional details or error explanations.",
            examples=["Operation completed successfully"]
        )


class Documents:
    class AddDocumentGroupRequest(BaseModel):
        name: str = Field(
            ...,
            title="Document Group Name",
            description="The name of the document group.",
            examples=["Grupa Dokumentów 1"]
        )

    class DocumentGroup(BaseModel):
        id: int = Field(
            ...,
            title="Document Group ID",
            description="Unique identifier for the document group.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="Document Group Name",
            description="The name of the document group.",
            examples=["Grupa Dokumentów 1"]
        )

    class DocumentGroupsResponse(BaseModel):
        groups: list[Documents.DocumentGroup] = Field(
            ...,
            title="Document Groups",
            description="List of all document groups.",
        )

    class DocumentGroupResponse(BaseModel):
        group: Optional[Documents.DocumentGroup] = Field(
            None,
            title="Document Group",
            description="The document group matching the specified ID, or null if not found.",
        )

    class FileDescription(BaseModel):
        name: str = Field(
            ...,
            title="File Name",
            description="The original name of the uploaded file.",
            examples=["dokument.pdf"]
        )
        group_id: int = Field(
            ...,
            title="Document Group ID",
            description="Identifier of the group this document belongs to.",
            examples=[1]
        )

    class FileDescriptionUpdate(BaseModel):
        id: int = Field(
            ...,
            title="Document ID",
            description="Unique identifier for the document to be updated.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="File Name",
            description="The original name of the uploaded file.",
            examples=["dokument.pdf"]
        )

    class DocumentResponse(BaseModel):
        id: int = Field(
            ...,
            title="Document ID",
            description="Unique identifier for the document.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="File Name",
            description="The original name of the uploaded file.",
            examples=["dokument.pdf"]
        )
        file_path: str = Field(
            ...,
            title="File Path",
            description="The server path where the file is stored.",
            examples=["storage/dokument.pdf"]
        )
        group_id: int = Field(
            ...,
            title="Document Group ID",
            description="Identifier of the group this document belongs to.",
            examples=[1]
        )
        updated_at: Optional[datetime] = Field(
            None,
            title="Last Updated",
            description="Timestamp of the last update to the document.",
            examples=["2026-01-01T12:34:56"]
        )


class GroupAbsences:
    class GroupAbsenceSchema(BaseModel):
        group_id: int = Field(
            ...,
            title="Group ID",
            description="Unique identifier for the group absence record.",
            examples=[4]
        )
        date: datetime = Field(
            ...,
            title="Date",
            description="The date on which the group absence occurs.",
            examples=["2026-01-01T00:00:00"]
        )
        from_lesson_id: int = Field(
            ...,
            title="From Lesson ID",
            description="Unique identifier for the group absence record.",
            examples=[0],
        )
        to_lesson_id: int = Field(
            ...,
            title="To Lesson ID",
            description="Unique identifier for the group absence record.",
            examples=[10],
        )
        reason: str = Field(
            "brak",
            title="Reason",
            description="Reason for the group absence.",
            examples=["brak"]
        )

    class GroupAbsenceResponse(BaseModel):
        id: int = Field(..., title="Absence ID", examples=[1])
        group_id: int = Field(..., title="Group ID", examples=[4])
        date: datetime = Field(..., title="Date", examples=["2026-01-01T00:00:00"])
        from_lesson_id: int = Field(..., title="From Lesson ID", examples=[0])
        to_lesson_id: int = Field(..., title="To Lesson ID", examples=[10])
        reason: str = Field(..., title="Reason", examples=["brak"])


class Groups:
    class GroupSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Group ID",
            description="Unique identifier for the specific student group.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="Group Name",
            description="Descriptive name of the group.",
            examples=["Grupa 1"]
        )


class InterclassMatch:
    class InterclassMatchSchema(BaseModel):
        date: datetime = Field(..., title="Date", examples=["2026-01-25T00:00:00"])
        type: str = Field(..., title="Type", examples=["Piłka nożna"])
        class_one: str = Field(..., title="Class One")
        class_two: str = Field(..., title="Class Two")

    class EditInterclassMatchSchema(BaseModel):
        id: int = Field(..., title="Interclass ID", examples=[1])
        date: datetime = Field(..., title="Date", examples=["2026-01-25T00:00:00"])
        type: str = Field(..., title="Type", examples=["Piłka nożna"])
        class_one: str = Field(..., title="Class One")
        class_two: str = Field(..., title="Class Two")

    class InterclassMatchResponse(BaseModel):
        id: int = Field(..., title="Interclass Match ID", examples=[1])
        date: datetime = Field(..., title="Date", examples=["2026-01-01T00:00:00"])
        type: str = Field(..., title="Type", examples=["Piłka nożna"])
        class_one: str = Field(..., title="Class One")
        class_two: str = Field(..., title="Class Two")


class Login:
    class LoginRequest(BaseModel):
        login: str = Field(
            ...,
            title="Login",
            description="Administrator username for authentication.",
            examples=["Noname"]
        )
        password: str = Field(
            ...,
            title="Password",
            description="Secret credentials for the admin account.",
            examples=["123"]
        )

    class AddAdminRequest(BaseModel):
        login: str = Field(
            ...,
            title="Login",
            description="Unique username for the new administrator.",
            examples=["Noname"]
        )
        email: str = Field(
            ...,
            title="Email Address",
            description="Contact email for account recovery and notifications.",
            examples=["admin@gmail.com"]
        )
        password: str = Field(
            ...,
            title="Password",
            description="Strong password for the new admin account.",
            examples=["123"]
        )


class RoomReservations:
    class RoomReservationSchema(BaseModel):
        room_id: int = Field(..., title="Room ID", description="ID of the reserved room.", examples=[1])
        teacher_id: int = Field(..., title="Teacher ID", description="ID of the reserving teacher.", examples=[1])
        lesson_number: int = Field(..., title="Lesson Number", description="Lesson slot being reserved (0–10).",
                                   examples=[3])
        date: datetime = Field(..., title="Date", description="Date of the reservation (midnight).",
                               examples=["2026-01-01T00:00:00"])

    class RoomReservationResponse(BaseModel):
        id: int = Field(..., title="Reservation ID", examples=[1])
        room_id: int = Field(..., title="Room ID", examples=[1])
        teacher_id: int = Field(..., title="Teacher ID", examples=[1])
        lesson_number: int = Field(..., title="Lesson Number", examples=[3])
        date: datetime = Field(..., title="Date", examples=["2026-01-01T00:00:00"])


class Rooms:
    class RoomSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Room ID",
            description="Unique identifier for the classroom.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="Room Name",
            description="The full designation of the room.",
            examples=["Room 101"]
        )
        short_name: str = Field(
            ...,
            title="Short Name",
            description="Brief room code used in schedules.",
            examples=["101"]
        )


class ShortenLessons:
    class ShortenLessonSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Shorten Lesson ID",
            description="Unique identifier for the shorten lesson record.",
            examples=[1]
        )
        date: datetime = Field(
            ...,
            title="Date",
            description="The specific calendar date for the shorten lesson.",
            examples=["2026-01-01T00:00:00"]
        )
        type: str = Field(
            ...,
            title="Type",
            description="Type of lessons in this date",
            examples=["shorten", "canceled", "normal"]
        )

    class ShortenLessonResponseSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Shorten Lesson ID",
            description="Unique identifier for the shorten lesson record.",
            examples=[1]
        )
        date: str = Field(
            ...,
            title="Date",
            description="The specific calendar date for the shorten lesson.",
            examples=["2026-01-01T00:00:00"]
        )
        type: str = Field(
            ...,
            title="Type",
            description="Type of lessons in this date",
            examples=["shorten", "canceled", "normal"]
        )

    class BellSchema(BaseModel):
        number: int = Field(..., title="Lesson Number")
        start: str = Field(..., title="Normal Start Time")
        end: str = Field(..., title="Normal End Time")
        shorten_start: Optional[str] = Field(None, title="Shorten Start Time")
        shorten_end: Optional[str] = Field(None, title="Shorten End Time")


class Subjects:
    class SubjectSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Subject ID",
            description="Unique identifier for the academic subject.",
            examples=[1]
        )
        name: str = Field(
            ...,
            title="Subject Name",
            description="The full official name of the discipline.",
            examples=["Mathematics"]
        )
        short_name: Optional[str] = Field(
            None,
            title="Short Name",
            description="Abbreviated version of the subject name for reports.",
            examples=["Math"]
        )

        @model_validator(mode="before")
        @classmethod
        def set_short_name_default(cls, data):
            if isinstance(data, dict):
                if not data.get("short_name") and data.get("name"):
                    data["short_name"] = data["name"]
            return data


class Substitutions:
    class SubSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Substitution ID",
            description="Unique identifier for the substitution record.",
            examples=[100]
        )
        date: datetime = Field(
            ...,
            title="Date",
            description="The specific calendar date for the substitution.",
            examples=["2026-01-01T00:00:00"]
        )
        lesson_id: int = Field(
            ...,
            title="Lesson ID",
            description="Reference to the original lesson being replaced.",
            examples=[10]
        )
        lesson_name: Optional[str] = Field(
            None,
            title="Lesson Name",
            description="Custom name for the substitution lesson if different.",
            examples=["Matematyka (Zastępstwo)"]
        )
        teacher_id: int = Field(
            ...,
            title="Teacher ID",
            description="Identifier of the substitute teacher.",
            examples=[4]
        )
        room_id: Optional[int] = Field(
            None,
            title="Room ID",
            description="Identifier of the room used for substitution.",
            examples=[2]
        )

    class DailyLessonResponse(BaseModel):
        timetable_id: int = Field(
            ...,
            title="Timetable ID",
            description="Reference to the primary timetable entry.",
            examples=[10]
        )
        lesson_number: int = Field(
            ...,
            title="Lesson Number",
            description="Position of the lesson in the daily sequence.",
            examples=[1]
        )
        group_id: int = Field(
            ...,
            title="Group ID",
            description="Identifier of the student group.",
            examples=[5]
        )
        original_subject_id: int = Field(
            ...,
            title="Original Subject ID",
            description="ID of the subject originally planned.",
            examples=[8]
        )
        original_room_id: int = Field(
            ...,
            title="Original Room ID",
            description="ID of the room originally assigned.",
            examples=[3]
        )
        original_teacher_id: int = Field(
            ...,
            title="Original Teacher ID",
            description="ID of the teacher originally scheduled.",
            examples=[2]
        )
        sub_id: Optional[int] = Field(
            None,
            title="Substitution ID",
            description="ID of the substitution if one exists for this lesson.",
            examples=[100]
        )
        sub_lesson_name: Optional[str] = Field(
            None,
            title="Substitute Lesson Name",
            description="The name of the lesson under substitution.",
            examples=["Matematyka"]
        )
        sub_teacher_id: Optional[int] = Field(
            None,
            title="Substitute Teacher ID",
            description="ID of the replacement teacher.",
            examples=[4]
        )
        sub_room_id: Optional[int] = Field(
            None,
            title="Substitute Room ID",
            description="ID of the replacement room.",
            examples=[2]
        )


class Teachers:
    class TeacherSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Teacher ID",
            description="The unique identifier for the teacher record.",
            examples=[1]
        )
        first_name: str = Field(
            ...,
            title="First Name",
            description="The legal first name of the instructor.",
            examples=["Adam"]
        )
        second_name: str = Field(
            ...,
            title="Last Name",
            description="The family name or surname of the teacher.",
            examples=["Kaczyński"]
        )
        initials: str = Field(
            ...,
            title="Initials",
            description="Shortened name representation used in compact timetable views.",
            examples=["AK"]
        )


class Timetable:
    class TimetableSchema(BaseModel):
        id: Optional[int] = Field(
            None,
            title="Timetable ID",
            description="Unique identifier for the schedule entry.",
            examples=[10]
        )
        lesson_number: int = Field(
            ...,
            title="Lesson Number",
            description="The sequential position of the lesson in the day.",
            examples=[1]
        )
        day_of_week: int = Field(
            ...,
            title="Day of Week",
            description="Numerical representation of the weekday (1-7).",
            examples=[1]
        )
        group_id: int = Field(
            ...,
            title="Group ID",
            description="Identifier of the group attending the lesson.",
            examples=[5]
        )
        room_id: int = Field(
            ...,
            title="Room ID",
            description="Identifier of the room where the lesson takes place.",
            examples=[3]
        )
        subject_id: int = Field(
            ...,
            title="Subject ID",
            description="Identifier of the subject being taught.",
            examples=[8]
        )
        teacher_id: int = Field(
            ...,
            title="Teacher ID",
            description="Identifier of the assigned teacher.",
            examples=[2]
        )

    class SaveRequest(TimetableSchema):
        force: bool = Field(
            False,
            title="Force Save",
            description="If true, ignores scheduling conflicts and saves anyway.",
            examples=[False]
        )