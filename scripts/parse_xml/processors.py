import itertools
import operator
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Group
from app.services import GroupDB, ClassDB, TimetableDB, SubjectDB, TeacherDB
from constants import SUBJECT_REPLACES, DAY_NAMES


def merge_names(names):
    """Łączy nazwy klas tak:
        ['1A','2A','2B'] -> '1A2AB'
    """
    
    if not names:
        return ""

    prefix_to_suffixes = defaultdict(set)
    for name in names:
        prefix = name[0]
        suffix = name[1:]
        prefix_to_suffixes[prefix].add(suffix)

    suffixes_to_prefixes = defaultdict(list)
    for prefix, suffixes in prefix_to_suffixes.items():
        key = tuple(sorted(suffixes))
        suffixes_to_prefixes[key].append(prefix)

    result_parts = []

    sorted_suffix_groups = sorted(suffixes_to_prefixes.items(), key=lambda x: min(x[1]))

    for suffixes, prefixes in sorted_suffix_groups:
        p_str = "".join(sorted(prefixes))
        s_str = "".join(suffixes)
        result_parts.append(p_str + s_str)

    return "".join(result_parts)


async def merge_identical_groups(session: AsyncSession = None):
    # Merges groups with the exact same name into a single group entity
    all_groups = await GroupDB.get_all_groups(session)
    all_groups.sort(key=operator.attrgetter('name'))
    grouped_by_name = {k: list(g) for k, g in itertools.groupby(all_groups, operator.attrgetter('name'))}

    for name, groups in grouped_by_name.items():
        if len(groups) <= 1:
            continue

        first = groups[0]
        for group in groups[1:]:
            classes_with_group = await ClassDB.get_classes_by_group_id(group.id, session)
            for c in classes_with_group:
                await ClassDB.toggle_group(c.id, first.id, session)
                await ClassDB.toggle_group(c.id, group.id, session)  # remove old

            lessons = await TimetableDB.get_group_timetable(group.id, session)
            for lesson in lessons:
                lesson.group_id = first.id
                await TimetableDB.upsert_lesson(lesson, session)

            await GroupDB.delete_group_by_id(group.id, session)


async def split_specific_groups(session: AsyncSession = None):
    # Splits generic BO groups into specific ones based on teacher and day
    to_split = ['BO', 'BOF']
    all_subjects = await SubjectDB.get_all_subjects(session)
    target_subject_ids = [s.id for s in all_subjects if s.short_name in to_split]

    lessons = await TimetableDB.get_lessons_by_subject_ids(target_subject_ids, session)
    for l in lessons:
        group = await GroupDB.get_group_by_id(l.group_id, session)
        subject = await SubjectDB.get_subject_by_id(l.subject_id, session)
        teacher = await TeacherDB.get_teacher_by_id(l.teacher_id, session)

        base_class_name = group.name.split()[0] if group.name.split() else group.name
        new_name = f"{base_class_name} {teacher.initials} {subject.short_name} {DAY_NAMES[l.day_of_week]}"

        if new_name == group.name:
            continue

        new_group = await GroupDB.get_group_by_name(new_name, session)
        if not new_group:
            new_group = Group(name=new_name[:20])
            await GroupDB.add_group(new_group, session)

            # Link new group to classes that had the old group
            classes = await ClassDB.get_classes_by_group_id(group.id, session)
            for c in classes:
                await ClassDB.toggle_group(c.id, new_group.id, session)

        similar_lessons = await TimetableDB.get_lessons_by_time_and_teacher(
            l.teacher_id, l.room_id, l.lesson_number, l.day_of_week, session
        )
        for sl in similar_lessons:
            sl.group_id = new_group.id
            await TimetableDB.upsert_lesson(sl, session)


async def merge_multi_class_lessons(session: AsyncSession = None):
    # Merges classes into a combined group if they share the exact same lesson
    all_lessons = await TimetableDB.get_all_lessons(session)

    for lesson in all_lessons:
        similar = await TimetableDB.get_lessons_by_time_and_teacher(
            lesson.teacher_id, lesson.room_id, lesson.lesson_number, lesson.day_of_week, session
        )

        if len(similar) > 1:
            class_names = []
            class_ids = []
            common_suffix = ""

            for sl in similar:
                group = await GroupDB.get_group_by_id(sl.group_id, session)
                parts = group.name.replace('/', ' ').split(' ', 1)
                klass = parts[0]
                if len(parts) > 1 and not common_suffix:
                    common_suffix = parts[1]

                classes = await ClassDB.get_classes_by_group_id(group.id, session)
                class_names.append(klass)
                class_ids.extend([c.id for c in classes])

            new_name = f"{merge_names(class_names)} {common_suffix}".strip()
            new_group = await GroupDB.get_group_by_name(new_name[:20], session)

            if not new_group:
                new_group = Group(name=new_name[:20])
                await GroupDB.add_group(new_group, session)
                for c_id in set(class_ids):
                    await ClassDB.toggle_group(c_id, new_group.id, session)

            for sl in similar:
                await TimetableDB.delete_lesson(sl.lesson_number, sl.day_of_week, sl.group_id, session)

            lesson.group_id = new_group.id
            await TimetableDB.upsert_lesson(lesson, session)


async def rename_subjects_in_db(session: AsyncSession = None):
    # Updates subject short names based on the defined dictionary
    subjects = await SubjectDB.get_all_subjects(session)
    for subject in subjects:
        display_name = SUBJECT_REPLACES.get(subject.short_name)
        if display_name:
            subject.short_name = display_name[:20]
            await SubjectDB.update_subject(subject, session)