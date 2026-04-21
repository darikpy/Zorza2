from datetime import datetime, timezone, time
from typing import Annotated

from sqlalchemy import DateTime, String, JSON, UniqueConstraint, Time, func, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PrimaryKey = Annotated[int, mapped_column(primary_key=True)]


class Base(DeclarativeBase):
    pass


class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(nullable=False, unique=True)
    email: Mapped[str] = mapped_column(nullable=True)
    password: Mapped[str] = mapped_column(nullable=False)
    role: Mapped[str] = mapped_column(nullable=False, default="admin")


class Bell(Base):
    __tablename__ = "bells"

    id: Mapped[PrimaryKey]
    number: Mapped[int] = mapped_column(nullable=False, unique=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    shorten_start_time: Mapped[time] = mapped_column(Time, nullable=True)
    shorten_end_time: Mapped[time] = mapped_column(Time, nullable=True)


class Class(Base):
    __tablename__ = "classes"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(String(3), nullable=False, unique=True)
    group_ids: Mapped[list[int]] = mapped_column(JSON, nullable=True, default=lambda: [])


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[PrimaryKey]
    sender: Mapped[str] = mapped_column(String(256), nullable=False)
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str] = mapped_column(String(2000), nullable=False)
    datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class DocumentsGroup(Base):
    __tablename__ = "documents_groups"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(nullable=False, unique=True)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[PrimaryKey]
    group_id: Mapped[int] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    filename: Mapped[str] = mapped_column(nullable=False, unique=True)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )


class GroupAbsence(Base):
    __tablename__ = "group_absences"

    id: Mapped[PrimaryKey]
    group_id: Mapped[int] = mapped_column(nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    from_lesson_id: Mapped[int] = mapped_column(nullable=False)
    to_lesson_id: Mapped[int] = mapped_column(nullable=False)
    reason: Mapped[str] = mapped_column(nullable=True)

    __table_args__ = (
        UniqueConstraint("group_id", "date", name="uq_group_absence_id"),
    )


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)


class InterclassMatch(Base):
    __tablename__ = "interclass_matches"

    id: Mapped[PrimaryKey]
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    class_one: Mapped[str] = mapped_column(String(20), nullable=False)
    class_two: Mapped[str] = mapped_column(String(20), nullable=False)
    approved: Mapped[bool] = mapped_column(default=True)

    __table_args__ = (
        Index(
            "uq_interclass_match_symmetric",
            "date",
            func.least(class_one, class_two),
            func.greatest(class_one, class_two),
            unique=True
        ),
    )


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    short_name: Mapped[str] = mapped_column(String(10), nullable=False)


class RoomReservation(Base):
    __tablename__ = "room_reservations"

    id: Mapped[PrimaryKey]
    room_id: Mapped[int] = mapped_column(nullable=False)
    teacher_id: Mapped[int] = mapped_column(nullable=False)
    lesson_number: Mapped[int] = mapped_column(nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint("room_id", "date", "lesson_number", name="uq_room_reservation"),
    )


class ShortenLesson(Base):
    __tablename__ = "shorten_lessons"

    id: Mapped[PrimaryKey]
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[PrimaryKey]
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    short_name: Mapped[str] = mapped_column(String(20), nullable=False)


class Substitution(Base):
    __tablename__ = "substitutions"

    id: Mapped[PrimaryKey]
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    lesson_id: Mapped[int] = mapped_column(nullable=False)
    lesson_name: Mapped[str] = mapped_column(String(50), nullable=True)
    teacher_id: Mapped[int] = mapped_column(nullable=False)
    room_id: Mapped[int] = mapped_column(nullable=True)


class Teacher(Base):
    __tablename__ = "teachers"

    id: Mapped[PrimaryKey]
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    second_name: Mapped[str] = mapped_column(String(50), nullable=False)
    initials: Mapped[str] = mapped_column(String(5), nullable=False)

    __table_args__ = (
        UniqueConstraint("first_name", "second_name", name="uq_teacher_full_name"),
    )


class Timetable(Base):
    __tablename__ = "timetable"

    id: Mapped[PrimaryKey]
    lesson_number: Mapped[int] = mapped_column(nullable=False)
    day_of_week: Mapped[int] = mapped_column(nullable=False) # Weekday (0-6, where 0 is Monday)
    group_id: Mapped[int] = mapped_column(nullable=False)
    room_id: Mapped[int] = mapped_column(nullable=False)
    subject_id: Mapped[int] = mapped_column(nullable=False)
    teacher_id: Mapped[int] = mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("lesson_number", "day_of_week", "teacher_id", name="_teacher_time_uc"),
        UniqueConstraint("lesson_number", "day_of_week", "room_id", name="_room_time_uc"),
    )