from datetime import datetime
from typing import Optional

from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db import Timetable, Subject, Teacher, Room, Group, Substitution, Class
from app.db import implicit_session


class TimetableDB:
    @staticmethod
    async def get_lesson_by_id(lesson_id: int, session: Optional[AsyncSession] = None) -> Optional[Timetable]:
        """Get timetable lesson by ID."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(Timetable.id == lesson_id)
            result = await s.execute(query)
            return result.scalar_one_or_none()

    @staticmethod
    async def get_all_lessons(session: Optional[AsyncSession] = None) -> list[Timetable]:
        """Get all timetable lessons."""
        async with implicit_session(session) as s:
            query = select(Timetable)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_lessons_by_subject_ids(subject_ids: list[int], session: Optional[AsyncSession] = None) -> list[Timetable]:
        """Get lessons for multiple subject IDs."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(Timetable.subject_id.in_(subject_ids))
            result = await s.execute(query)
            return result.scalars().all()
    
    @staticmethod
    async def get_group_timetable(group_id: int, session: Optional[AsyncSession] = None) -> list[Timetable]:
        """Get all lessons for a group."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(Timetable.group_id == group_id)
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_lessons_by_time_and_teacher(
            teacher_id: int,
            room_id: int,
            lesson_number: int,
            day_of_week: int,
            session: Optional[AsyncSession] = None
    ) -> list[Timetable]:
        """Get lessons matching time, teacher, and room."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(and_(
                Timetable.teacher_id == teacher_id,
                Timetable.room_id == room_id,
                Timetable.lesson_number == lesson_number,
                Timetable.day_of_week == day_of_week
            ))
            result = await s.execute(query)
            return result.scalars().all()

    @staticmethod
    async def get_lesson_by_teacher_time(
            teacher_id: int,
            day_of_week: int,
            lesson_number: int,
            session: Optional[AsyncSession] = None
    ):
        """Get lesson with subject name for teacher at specific time."""
        async with implicit_session(session) as s:
            query = (
                select(Timetable, Subject.short_name)
                .join(Subject, Timetable.subject_id == Subject.id)
                .where(and_(
                    Timetable.day_of_week == day_of_week,
                    Timetable.lesson_number == lesson_number,
                    Timetable.teacher_id == teacher_id
                ))
            )
            result = await s.execute(query)
            return result.first()

    @staticmethod
    async def check_conflicts(lesson_num: int, day: int, teacher_id: int, room_id: int, session: Optional[AsyncSession] = None) -> tuple[Optional[Timetable], Optional[Timetable]]:
        """Check for teacher and room conflicts at given time."""
        async with implicit_session(session) as s:
            t_query = select(Timetable).where(and_(
                Timetable.lesson_number == lesson_num,
                Timetable.day_of_week == day,
                Timetable.teacher_id == teacher_id,
            ))

            r_query = select(Timetable).where(and_(
                Timetable.lesson_number == lesson_num,
                Timetable.day_of_week == day,
                Timetable.room_id == room_id,
            ))

            t_res = await s.execute(t_query)
            r_res = await s.execute(r_query)

            return t_res.scalar_one_or_none(), r_res.scalar_one_or_none()

    @staticmethod
    async def upsert_lesson(data: Timetable, session: Optional[AsyncSession] = None):
        """Insert or update lesson (upsert)."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(and_(
                Timetable.lesson_number == data.lesson_number,
                Timetable.day_of_week == data.day_of_week,
                Timetable.group_id == data.group_id
            ))
            result = await s.execute(query)
            existing = result.scalar_one_or_none()

            if existing:
                existing.subject_id = data.subject_id
                existing.teacher_id = data.teacher_id
                existing.room_id = data.room_id
            else:
                s.add(data)

    @staticmethod
    async def delete_lesson(lesson_num: int, day: int, group_id: int, session: Optional[AsyncSession] = None):
        """Delete lesson by lesson_number, day, and group_id."""
        async with implicit_session(session) as s:
            query = select(Timetable).where(and_(
                Timetable.lesson_number == lesson_num,
                Timetable.day_of_week == day,
                Timetable.group_id == group_id
            ))
            result = await s.execute(query)
            existing = result.scalar_one_or_none()
            if existing:
                await s.delete_absence(existing)

    @staticmethod
    async def get_public_week(
            entity_type: str,
            entity_id: int,
            start_of_week: datetime,
            end_of_week: datetime,
            session: Optional[AsyncSession] = None
    ) -> list[tuple[Timetable, Subject, Teacher, Room, Group, Optional[Substitution], Optional[Teacher], Optional[Room]]]:
        """Get week timetable with substitutions by entity (teacher/class/room)."""
        async with implicit_session(session) as s:
            SubTeacher = aliased(Teacher)
            SubRoom = aliased(Room)

            query = (
                select(
                    Timetable, Subject, Teacher, Room,
                    Group, Substitution, SubTeacher, SubRoom
                )
                .join(Subject, Timetable.subject_id == Subject.id)
                .join(Teacher, Timetable.teacher_id == Teacher.id)
                .join(Room, Timetable.room_id == Room.id)
                .join(Group, Timetable.group_id == Group.id)
                .outerjoin(
                    Substitution,
                    and_(
                        Substitution.lesson_id == Timetable.id,
                        Substitution.date >= start_of_week,
                        Substitution.date <= end_of_week
                    )
                )
                .outerjoin(SubTeacher, Substitution.teacher_id == SubTeacher.id)
                .outerjoin(SubRoom, Substitution.room_id == SubRoom.id)
            )

            if entity_type == "class":
                class_obj = await s.get(Class, entity_id)
                if not (class_obj and class_obj.group_ids):
                    return []
                query = query.where(Timetable.group_id.in_(class_obj.group_ids))

            elif entity_type == "group":
                query = query.where(Timetable.group_id == entity_id)

            elif entity_type == "teacher":
                query = query.where(Timetable.teacher_id == entity_id)

            elif entity_type == "room":
                query = query.where(Timetable.room_id == entity_id)

            else:
                return []

            result = await s.execute(query)
            return result.all()
        
    @staticmethod
    async def drop_all(session: Optional[AsyncSession] = None):
        async with implicit_session(session) as s:
            await s.execute(delete(Timetable))
    
        
