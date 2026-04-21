import csv
import os.path
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import CSV
from app.db import Substitution
from app.db import implicit_session
from app.services import SubstitutionDB, TeacherDB, TimetableDB


async def import_substitutions_from_csv(file_path: str, session: Optional[AsyncSession] = None) -> bool:
    if not os.path.exists(file_path):
        return False
    
    async with implicit_session(session) as s:
        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f, skipinitialspace=True, delimiter=CSV.delimiter)

            for row in reader:
                if not any(row.values()):
                    continue

                try:
                    canceled = row['Nauczyciel zastępujący'].strip().lower() == 'odwołane'
                    date_str = row['Data'].split()[0]
                    target_date = datetime.strptime(date_str, "%Y-%m-%d")
                    day_of_week = target_date.weekday()
                    lesson_number = int(row['Nr lekcji'])
                    
                    teacher_name = row['Nauczyciel nieobecny']
                    orig_teacher = await TeacherDB.get_teacher_by_name(teacher_name)

                    if not orig_teacher:
                        continue
                    
                    orig_teacher_id = orig_teacher.id

                    sub_teacher_name = row['Nauczyciel zastępujący']
                    sub_teacher = await TeacherDB.get_teacher_by_name(sub_teacher_name)

                    if not sub_teacher and not canceled:
                        continue
                    
                    sub_teacher_id = sub_teacher.id if sub_teacher else None

                    lesson = await TimetableDB.get_lesson_by_teacher_time(teacher_id=orig_teacher_id, lesson_number=lesson_number, day_of_week=day_of_week)

                    if not lesson:
                        continue

                    timetable_obj, subject_name = lesson
                    
                    if canceled or sub_teacher_id is None:
                        new_sub = Substitution(
                            date=target_date,
                            lesson_id=timetable_obj.id,
                            lesson_name=subject_name,
                            teacher_id=orig_teacher_id,
                            room_id=None # type: ignore
                        )

                    else:
                        new_sub = Substitution(
                            date=target_date,
                            lesson_id=timetable_obj.id,
                            lesson_name=subject_name,
                            teacher_id=int(str(sub_teacher_id)),
                            room_id=timetable_obj.room_id
                        )

                    await SubstitutionDB.upsert_substitution(new_sub, session=s)

                except Exception as e:
                    print(f"Error processing row: {row}. Error: {e}")
                    
    return True
