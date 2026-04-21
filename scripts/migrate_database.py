from collections import defaultdict

from sqlalchemy import Column, Integer, String, Boolean, select, delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.db import Class, Group, Room, Subject, Teacher, Timetable
from app.db import init_sqlalchemy, engine as new_engine
from app.services import ClassDB, GroupDB, RoomDB, SubjectDB, TeacherDB, TimetableDB

OldBase = declarative_base()


# --- OLD DB MODELS ---

class OldClass(OldBase):
    __tablename__ = 'timetable_class'

    id = Column(Integer, primary_key=True)
    name = Column(String(20))


class OldGroup(OldBase):
    __tablename__ = 'timetable_group'

    id = Column(Integer, primary_key=True)
    name = Column(String(17))
    link_to_class = Column(Boolean, default=False)


class OldGroupClass(OldBase):
    __tablename__ = 'timetable_group_classes'

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer)
    class_id = Column(Integer)


class OldRoom(OldBase):
    __tablename__ = 'timetable_room'

    id = Column(Integer, primary_key=True)
    name = Column(String(40))
    short_name = Column(String(3))


class OldSubject(OldBase):
    __tablename__ = 'timetable_subject'

    id = Column(Integer, primary_key=True)
    name = Column(String(40))
    short_name = Column(String(15))


class OldTeacher(OldBase):
    __tablename__ = 'timetable_teacher'

    id = Column(Integer, primary_key=True)
    first_name = Column(String(50))
    last_name = Column(String(50))
    initials = Column(String(3))


class OldLesson(OldBase):
    __tablename__ = 'timetable_lesson'

    id = Column(Integer, primary_key=True)
    period = Column(Integer)
    weekday = Column(Integer)
    group_id = Column(Integer)
    room_id = Column(Integer, nullable=True)
    subject_id = Column(Integer)
    teacher_id = Column(Integer)


# --- HELPERS ---

async def clear_old_db(old_session: AsyncSession):
    # Clear tables in reverse dependency order
    await old_session.execute(delete(OldLesson))
    await old_session.execute(delete(OldGroupClass))
    await old_session.execute(delete(OldClass))
    await old_session.execute(delete(OldGroup))
    await old_session.execute(delete(OldRoom))
    await old_session.execute(delete(OldSubject))
    await old_session.execute(delete(OldTeacher))
    await old_session.flush()


async def clear_new_db(new_session: AsyncSession):
    await TimetableDB.drop_all(new_session)
    await ClassDB.drop_all(new_session)
    await GroupDB.drop_all(new_session)
    await RoomDB.drop_all(new_session)
    await SubjectDB.drop_all(new_session)
    await TeacherDB.drop_all(new_session)
    await new_session.flush()


# --- MIGRATION FUNCTIONS ---

async def migrate_old_to_new(old_session: AsyncSession, new_session: AsyncSession):
    """ Migrates data from Django DB structure to new SQLAlchemy DB structure """

    await clear_new_db(new_session)

    # 1. Teachers
    old_teachers = (await old_session.execute(select(OldTeacher))).scalars().all()
    for ot in old_teachers:
        new_teacher = Teacher(id=ot.id, first_name=ot.first_name, second_name=ot.last_name, initials=ot.initials)
        await TeacherDB.add_teacher(new_teacher, new_session)

    # 2. Subjects
    old_subjects = (await old_session.execute(select(OldSubject))).scalars().all()
    for os in old_subjects:
        new_subject = Subject(id=os.id, name=os.name, short_name=os.short_name)
        await SubjectDB.add_subject(new_subject, new_session)

    # 3. Rooms
    old_rooms = (await old_session.execute(select(OldRoom))).scalars().all()
    for oroom in old_rooms:
        new_room = Room(id=oroom.id, name=oroom.name, short_name=oroom.short_name)
        await RoomDB.add_room(new_room, new_session)

    # 4. Groups
    old_groups = (await old_session.execute(select(OldGroup))).scalars().all()
    for og in old_groups:
        new_group = Group(id=og.id, name=og.name)
        await GroupDB.add_group(new_group, new_session)

    # 5. Classes (with M2M mapping)
    old_classes = (await old_session.execute(select(OldClass))).scalars().all()
    old_group_classes = (await old_session.execute(select(OldGroupClass))).scalars().all()

    class_groups_map = defaultdict(list)
    for ogc in old_group_classes:
        class_groups_map[ogc.class_id].append(ogc.group_id)

    for oc in old_classes:
        new_class = Class(id=oc.id, name=oc.name, group_ids=class_groups_map[oc.id])
        await ClassDB.add_class(new_class, new_session)

    # 6. Timetable (Lessons)
    old_lessons = (await old_session.execute(select(OldLesson))).scalars().all()
    for ol in old_lessons:
        # Note: new DB requires room_id, skipping old lessons without rooms if needed, 
        # or setting a default room ID. Assuming room_id is valid for now.
        if ol.room_id is None:
            continue

        new_lesson = Timetable(
            id=ol.id,
            lesson_number=ol.period,
            day_of_week=ol.weekday,
            group_id=ol.group_id,
            room_id=ol.room_id,
            subject_id=ol.subject_id,
            teacher_id=ol.teacher_id
        )
        new_session.add(new_lesson)

    await new_session.commit()


async def migrate_new_to_old(new_session: AsyncSession, old_session: AsyncSession):
    """ Migrates data from new SQLAlchemy DB structure back to Django DB structure """

    await clear_old_db(old_session)

    # 1. Teachers
    new_teachers = await TeacherDB.get_all_teachers(new_session)
    for nt in new_teachers:
        old_teacher = OldTeacher(id=nt.id, first_name=nt.first_name, last_name=nt.second_name, initials=nt.initials)
        old_session.add(old_teacher)

    # 2. Subjects
    new_subjects = await SubjectDB.get_all_subjects(new_session)
    for ns in new_subjects:
        old_subject = OldSubject(id=ns.id, name=ns.name, short_name=ns.short_name)
        old_session.add(old_subject)

    # 3. Rooms
    new_rooms = await RoomDB.get_all_rooms(new_session)
    for nr in new_rooms:
        old_room = OldRoom(id=nr.id, name=nr.name, short_name=nr.short_name)
        old_session.add(old_room)

    # 4. Groups
    new_groups = await GroupDB.get_all_groups(new_session)
    for ng in new_groups:
        old_group = OldGroup(id=ng.id, name=ng.name, link_to_class=False)
        old_session.add(old_group)

    # 5. Classes & M2M
    new_classes = await ClassDB.get_all_classes(new_session)
    for nc in new_classes:
        old_class = OldClass(id=nc.id, name=nc.name)
        old_session.add(old_class)

        # Unpack JSON lists to OldGroupClass M2M table
        for group_id in (nc.group_ids or []):
            old_group_class = OldGroupClass(group_id=group_id, class_id=nc.id)
            old_session.add(old_group_class)

    # 6. Timetable (Lessons)
    new_lessons = (await new_session.execute(select(Timetable))).scalars().all()
    for nl in new_lessons:
        old_lesson = OldLesson(
            id=nl.id,
            period=nl.lesson_number,
            weekday=nl.day_of_week,
            group_id=nl.group_id,
            room_id=nl.room_id,
            subject_id=nl.subject_id,
            teacher_id=nl.teacher_id
        )
        old_session.add(old_lesson)

    await old_session.commit()

async def init_sqlalchemy_old(engine, Base):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def run_migration(old_db_path: str = "db.sqlite3"):
    old_engine = create_async_engine(
        f"sqlite+aiosqlite:///{old_db_path.split('///')[-1]}", 
        echo=False
    )

    async_session_old = async_sessionmaker(old_engine, expire_on_commit=False)
    async_session_new = async_sessionmaker(new_engine, expire_on_commit=False)

    await init_sqlalchemy_old(old_engine, OldBase)
    await init_sqlalchemy()  

    try:
        async with async_session_old() as old_session, async_session_new() as new_session:
            print("Starting migration")

            await migrate_old_to_new(new_session, old_session)

            print("Migration complete!")

    except Exception as e:
        print(f"Error on migration: {e}")
    finally:
        await old_engine.dispose()


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_migration())
    
    
    
    


