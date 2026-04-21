import xml.etree.ElementTree as ET

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Teacher, Subject, Room, Class, Group, Timetable
from app.services import TeacherDB, SubjectDB, RoomDB, ClassDB, GroupDB, TimetableDB
from constants import UNSPECIFIC_GROUPS


def get_xml_id(obj, name='id') -> str:
    # Extracts and cleans the ID from XML attributes
    return obj.attrib[name].replace('*', '')


async def parse_and_import_xml(filename: str, session: AsyncSession = None):
    # Parses the ASC timetable XML and populates the database
    tree = ET.parse(filename)
    root = tree.getroot()

    await TeacherDB.drop_all(session)
    await SubjectDB.drop_all(session)
    await RoomDB.drop_all(session)
    await ClassDB.drop_all(session)
    await GroupDB.drop_all(session)
    await TimetableDB.drop_all(session) 

    for t in root.find('teachers'):
        a = t.attrib
        name = a['name'].split(maxsplit=1)
        initials = a['short'] if len(a['short']) <= 2 else '??'
        await TeacherDB.add_teacher(Teacher(
            id=int(get_xml_id(t)), first_name=name[0], second_name=name[1], initials=initials
        ), session)

    for s in root.find('subjects'):
        a = s.attrib
        await SubjectDB.add_subject(Subject(
            id=int(get_xml_id(s)), name=a['name'][:50], short_name=a['short'][:20]
        ), session)

    for r in root.find('classrooms'):
        a = r.attrib
        await RoomDB.add_room(Room(
            id=int(get_xml_id(r)), name=a['name'][:20], short_name=a['short'][:10]
        ), session)

    class_names = {}
    for c in root.find('classes'):
        a = c.attrib
        c_id = int(get_xml_id(c))
        class_names[c_id] = a['name']
        await ClassDB.add_class(Class(id=c_id, name=a['name'][:3]), session)

    for g in root.find('groups'):
        a = g.attrib
        g_id = int(get_xml_id(g))
        c_id = int(get_xml_id(g, 'classid'))
        name = a['name']

        if name in UNSPECIFIC_GROUPS:
            name = f"{class_names[c_id]} {name}"

        await GroupDB.add_group(Group(id=g_id, name=name[:20]), session)
        await ClassDB.toggle_group(c_id, g_id, session)

    lessons_meta = {}
    for l in root.find('lessons'):
        idx = int(get_xml_id(l))
        lessons_meta[idx] = {
            'subject': int(get_xml_id(l, 'subjectid')),
            'teacher': int(get_xml_id(l, 'teacherids')),
            'groupids': get_xml_id(l, 'groupids').split(',')
        }

    catchall_room = Room(id=9999, name="Default", short_name="def")
    await RoomDB.add_room(catchall_room, session)

    for c in root.find('cards'):
        needle = int(get_xml_id(c, 'lessonid'))
        meta = lessons_meta[needle]

        try:
            room_id = int(get_xml_id(c, 'classroomids'))
        except (KeyError, ValueError):
            room_id = 9999

        for groupid in meta['groupids']:
            await TimetableDB.upsert_lesson(Timetable(
                lesson_number=int(get_xml_id(c, 'period')),
                day_of_week=int(get_xml_id(c, 'day')),
                group_id=int(groupid),
                room_id=room_id,
                subject_id=meta['subject'],
                teacher_id=meta['teacher']
            ), session)