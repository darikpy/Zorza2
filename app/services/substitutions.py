from datetime import date
from datetime import datetime
from typing import Optional

from sqlalchemy import delete
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db import Timetable, Subject, Teacher, Room, Group, Substitution
from app.db import implicit_session


class SubstitutionDB:
    @staticmethod
    async def get_active_teachers_by_day(day_of_week: int, session: Optional[AsyncSession] = None):
        """Get teachers with lessons on a day, sorted by name."""
        async with implicit_session(session) as s:
            query = select(Teacher).join(Timetable, Teacher.id == Timetable.teacher_id) \
                .where(Timetable.day_of_week == day_of_week) \
                .distinct()
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda t: (t.second_name, t.first_name))

    @staticmethod
    async def get_daily_lessons(teacher_id: int, day_of_week: int, target_date: datetime, session: Optional[AsyncSession] = None) -> list[tuple[Timetable, Optional[Substitution]]]:
        """Get teacher lessons for day with any substitutions on date."""
        async with implicit_session(session) as s:
            query = select(Timetable, Substitution) \
                .outerjoin(Substitution, and_(
                Timetable.id == Substitution.lesson_id,
                Substitution.date == target_date
            )).where(and_(
                Timetable.teacher_id == teacher_id,
                Timetable.day_of_week == day_of_week
            )).order_by(Timetable.lesson_number)

            result = await s.execute(query)
            return result.all()

    @staticmethod
    async def upsert_substitution(data: Substitution, session: Optional[AsyncSession] = None):
        """Insert or update substitution."""
        async with implicit_session(session) as s:
            query = select(Substitution).where(and_(
                Substitution.date == data.date,
                Substitution.lesson_id == data.lesson_id
            ))
            result = await s.execute(query)
            existing = result.scalar_one_or_none()

            if existing:
                existing.lesson_name = data.lesson_name
                existing.teacher_id = data.teacher_id
                existing.room_id = data.room_id
            else:
                s.add(data)

    @staticmethod
    async def delete_substitution(lesson_id: int, target_date: datetime, session: Optional[AsyncSession] = None):
        """Delete substitution for lesson on date."""
        async with implicit_session(session) as s:
            query = delete(Substitution).where(and_(
                Substitution.lesson_id == lesson_id,
                Substitution.date == target_date
            ))
            await s.execute(query)

    @staticmethod
    async def get_all_substitutions_week(
            start_of_week: datetime,
            end_of_week: datetime,
            session: Optional[AsyncSession] = None
    ) -> list[tuple[Timetable, Subject, Teacher, Room, Group, Substitution, Optional[Teacher], Optional[Room]]]:
        """Get all substitutions in date range with complete data."""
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
                .join(
                    Substitution,
                    and_(
                        Substitution.lesson_id == Timetable.id,
                        Substitution.date >= start_of_week,
                        Substitution.date <= end_of_week
                    )
                )
                .outerjoin(SubTeacher, Substitution.teacher_id == SubTeacher.id)
                .outerjoin(SubRoom, Substitution.room_id == SubRoom.id)
                .order_by(
                    Substitution.date,
                    Teacher.second_name,
                    Teacher.first_name,
                    Substitution.lesson_id
                )
            )

            result = await s.execute(query)
            return result.all()

    @staticmethod
    async def get_teachers_with_substitutions_on_date(target_date: datetime, session: Optional[AsyncSession] = None) -> list[Teacher]:
        """Get teachers with substitutions on a date."""
        async with implicit_session(session) as s:
            query = (
                select(Teacher)
                .join(Timetable, Teacher.id == Timetable.teacher_id)
                .join(Substitution, and_(
                    Substitution.lesson_id == Timetable.id,
                    Substitution.date == target_date
                ))
                .distinct()
            )
            result = await s.execute(query)
            items = result.scalars().all()
            return sorted(items, key=lambda t: (t.second_name, t.first_name))

    @staticmethod
    async def delete_outdated(session: Optional[AsyncSession] = None):
        """Delete all substitutions with a date strictly before today."""
        async with implicit_session(session) as s:
            today = date.today()
            query = delete(Substitution).where(Substitution.date < today)
            await s.execute(query)
            