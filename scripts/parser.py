import asyncio
import os
import shutil
import urllib.parse
from collections import defaultdict
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from tqdm import tqdm

from app.api.admin.documents import process_filename
from app.core.config import Documents
from app.db import Teacher, Room, Class, Group, Subject, Timetable, DocumentsGroup, Document, init_sqlalchemy, \
    Substitution
from app.services import TeacherDB, RoomDB, ClassDB, GroupDB, SubjectDB, TimetableDB, DocumentsGroupsDB, DocumentsDB, \
    SubstitutionDB

class_locks = defaultdict(asyncio.Lock)
BASE_URL = "https://zorza.lo3.wroc.pl"


async def parse_timetable_select(client: httpx.AsyncClient):
    resp = await client.get(f"{BASE_URL}/timetable/teacher/1/")
    html_data = resp.text
    full_result = {}
    for key in ['class', 'teacher', 'room']:
        soup = BeautifulSoup(html_data, 'html.parser')
        results = []
        select_tag = soup.find('select', attrs={'name': key})
        if not select_tag:
            full_result[key] = results
            continue
        for option in select_tag.find_all('option'):
            if option.has_attr('disabled') or not option.get('value'):
                continue
            results.append({'id': option.get('value'), 'name': option.get_text(strip=True)})
        full_result[key] = results
    return full_result


def get_timetable_caption(html):
    soup = BeautifulSoup(html, 'html.parser')
    target = soup.find('h3', class_='timetable-caption')
    return target.decode_contents().strip() if target else "Not found"


async def get_teacher_name(client: httpx.AsyncClient, teacher_id: int):
    resp = await client.get(f"{BASE_URL}/timetable/teacher/{teacher_id}/")
    return get_timetable_caption(resp.text)


async def get_room_name(client: httpx.AsyncClient, room_id: int):
    resp = await client.get(f"{BASE_URL}/timetable/room/{room_id}/")
    return get_timetable_caption(resp.text)


async def get_group_name(client: httpx.AsyncClient, group_id: int):
    resp = await client.get(f"{BASE_URL}/timetable/groups/{group_id}/")
    return get_timetable_caption(resp.text).strip()


async def parse_teachers(client: httpx.AsyncClient):
    pbar = tqdm(range(1, 71), desc="[STEP 1/6] Parsing teachers", unit="teacher", leave=False)
    for teacher_id in pbar:
        try:
            full_name = await get_teacher_name(client, teacher_id)
            if "Not found" in full_name or len(full_name.split()) < 2:
                continue

            pbar.set_postfix_str(f"Last: {full_name}")

            name, surname = full_name.split(" ", 1)
            await TeacherDB.add_teacher(
                Teacher(id=teacher_id, first_name=name, second_name=surname, initials=(name[0] + surname[0])),
                session=None)

            pbar.write(f"[DB] + Teacher: {full_name}")
        except Exception as e:
            pbar.write(f"[ERR] Teacher {teacher_id}: {str(e).splitlines()[0]}")
    pbar.close()


async def parse_rooms(client: httpx.AsyncClient):
    pbar = tqdm(range(1, 36), desc="[STEP 2/6] Parsing rooms", unit="room", leave=False)
    for room_id in pbar:
        try:
            full_name = await get_room_name(client, room_id)
            if not full_name or full_name == "Not found":
                continue

            full = full_name.replace("Sala", "").strip()
            pbar.set_postfix_str(f"Last: {full}")

            short = full.split(" ")[0]
            short = short.replace("AWARYJNA", "AWA").replace("Awaryjna", "Awa")
            await RoomDB.add_room(Room(id=room_id, short_name=short, name=full), session=None)
            pbar.write(f"[DB] + Room: {full}")
        except Exception as e:
            pbar.write(f"[ERR] Room {room_id}: {str(e).splitlines()[0]}")
    pbar.close()


async def add_classes():
    classes = ["1A", "1B", "1C", "1D", "1E", "2A", "2B", "2C", "2D", "2E", "3A", "3B", "3C", "3D", "3E", "4A", "4B",
               "4C", "4D", "4E"]
    pbar = tqdm(classes, desc="[STEP 3/6] Adding classes", unit="class", leave=False)

    added_classes = await ClassDB.get_all_classes(session=None)
    if len(added_classes) > 20:
        pbar.write("[SKIP] Classes already exist")
        pbar.close()
        return

    for i, class_name in enumerate(pbar, start=1):
        try:
            await ClassDB.add_class(Class(id=i, name=class_name), session=None)
            pbar.write(f"[DB] + Class: {class_name}")
        except:
            pass
    pbar.close()


async def add_group(class_id: int, group_id: int, pbar):
    async with class_locks[class_id]:
        class_ = await ClassDB.get_class_by_id(class_id, session=None)
        if class_ and group_id not in class_.group_ids:
            await ClassDB.toggle_group(class_id=class_id, group_id=group_id, session=None)
            pbar.write(f"[DB] Link: Group {group_id} -> Class {class_id}")


async def process_class_for_group(client: httpx.AsyncClient, class_id: int, pbar):
    try:
        resp = await client.get(f"{BASE_URL}/timetable/personalize/{class_id}/")
        if resp.status_code != 200: return
        soup = BeautifulSoup(resp.text, 'html.parser')
        labels = soup.find_all('label', class_='group-checkbox')
        for label in labels:
            input_tag = label.find('input')
            span_tag = label.find('span')
            if input_tag and span_tag:
                g_id, g_name = input_tag.get('value'), span_tag.get_text(strip=True)
                if not g_id.isdigit():
                    continue
                if not await GroupDB.get_group_by_id(int(g_id), session=None):
                    await GroupDB.add_group(Group(id=int(g_id), name=g_name), session=None)
                    pbar.write(f"[DB] + Group: {g_name}")
                await add_group(class_id, int(g_id), pbar)
    except Exception as e:
        pbar.write(f"[ERR] Class {class_id} groups: {str(e).splitlines()[0]}")


async def parse_all_groups(client: httpx.AsyncClient):
    pbar = tqdm(range(1, 21), desc="[STEP 4/6] Group relations", unit="class", leave=False)
    for class_id in pbar:
        await process_class_for_group(client, class_id, pbar)
    pbar.close()


async def parse_timetable(client: httpx.AsyncClient):
    total_steps = 5 * 11
    pbar = tqdm(total=total_steps, desc="[STEP 5/6] Timetable", unit="lesson", leave=False)

    for day in range(1, 6):
        for lesson_id in range(0, 11):
            url = f"{BASE_URL}/timetable/rooms/2026-01-0{4 + day}/{lesson_id}/"
            try:
                resp = await client.get(url)
                soup = BeautifulSoup(resp.text, 'html.parser')

                for row in soup.find_all('tr'):
                    tds = row.find_all('td')
                    if len(tds) < 4: continue

                    room_link = tds[0].find('a')
                    room_id = room_link['href'].split('/')[-2] if room_link else None

                    teacher_link = tds[1].find('a')
                    teacher_id = None
                    teacher_initials = ""

                    if teacher_link:
                        teacher_id = teacher_link['href'].split('/')[-2]
                        teacher_initials = teacher_link.get_text(strip=True)

                    subject_span = tds[2].find('span')
                    subject_short = subject_span.get_text(strip=True) if subject_span else None
                    subject_full = subject_span.get('title') if subject_span else None

                    group_link = tds[3].find('a')
                    group_id = group_link['href'].split('/')[-2] if group_link else None

                    if not teacher_id and not subject_short:
                        continue

                    subject = await SubjectDB.get_subject_by_name(subject_short, session=None)
                    if subject:
                        s_id = subject.id
                    else:
                        s_id = await SubjectDB.add_subject(Subject(name=subject_full, short_name=subject_short), session=None)

                    teacher = await TeacherDB.get_teacher_by_id(int(teacher_id), session=None) if teacher_id else None
                    if teacher and teacher.initials != teacher_initials:
                        teacher.initials = teacher_initials
                        await TeacherDB.update_teacher(teacher, session=None)
                        pbar.write(f"[DB] Update Teacher {teacher_id} initials: {teacher_initials}")

                    await TimetableDB.upsert_lesson(Timetable(
                        day_of_week=day - 1,
                        lesson_number=lesson_id,
                        teacher_id=int(teacher_id) if teacher_id else None,
                        room_id=int(room_id) if room_id else None,
                        subject_id=s_id,
                        group_id=int(group_id) if group_id else None
                    ), session=None)

                pbar.set_postfix_str(f"Day {day}, L {lesson_id}")
            except Exception as e:
                pbar.write(f"[ERR] Day {day} L {lesson_id}: {str(e)}")

            pbar.update(1)
    pbar.close()


async def download_file(client: httpx.AsyncClient, url: str, path: str):
    async with client.stream("GET", url) as r:
        r.raise_for_status()
        with open(path, 'wb') as f:
            async for chunk in r.aiter_bytes(chunk_size=8192):
                f.write(chunk)


async def parse_documents(client: httpx.AsyncClient):
    def _fix_encoded_text(text):
        return urllib.parse.unquote(text)
    
    local_dir = Documents.LOCAL_PATH
    os.makedirs(local_dir, exist_ok=True)

    pbar = tqdm(range(1, 11), desc="[STEP 6/6] Documents", unit="cat", leave=False)

    try:
        resp = await client.get(f"{BASE_URL}/documents/")
        soup = BeautifulSoup(resp.text, 'html.parser')
        items = soup.find_all('div', class_='item')
        if items:
            link = items[0].find('a', class_='title')
            if link:
                path = os.path.join(local_dir, Documents.STATUTE_FILENAME)
                await download_file(client, BASE_URL + link.get('href'), path)
                pbar.write(f"[FILE] Statute downloaded")
    except:
        pass

    for cat_id in pbar:
        try:
            resp = await client.get(f"{BASE_URL}/documents/category/{cat_id}/")
            soup = BeautifulSoup(resp.text, 'html.parser')
            cat_tag = soup.find('h2')
            if not cat_tag: continue

            cat_name = cat_tag.get_text(strip=True).replace("Dokumenty-", "").replace("Dokumenty", "").strip()
            if cat_name.startswith("-"): cat_name = cat_name[1:].strip()
            if not cat_name: continue

            pbar.set_postfix_str(cat_name[:20])

            try:
                await DocumentsGroupsDB.add_group(DocumentsGroup(id=cat_id, name=cat_name), session=None)
                pbar.write(f"[DB] + Category: {cat_name}")
            except:
                pass

            for item in soup.find_all('div', class_='item'):
                link = item.find('a', class_='title')
                if not link: continue

                f_url = link.get('href')
                f_title = link.get_text(strip=True)
                filename = f_url.split('/')[-1]
                filename = _fix_encoded_text(filename)
                local_name = await process_filename(filename)
                
                await download_file(client, BASE_URL + f_url, os.path.join(local_dir, local_name))
                await DocumentsDB.add_document(Document(name=f_title, filename=local_name, group_id=cat_id), session=None)
                pbar.write(f"[FILE] + {local_name}")
        except Exception as e:
            pbar.write(f"[ERR] Doc Cat {cat_id}: {str(e)}")

    pbar.close()


async def drop_tables():
    await TeacherDB.drop_all(session=None)
    await RoomDB.drop_all(session=None)
    await ClassDB.drop_all(session=None)
    await GroupDB.drop_all(session=None)
    await SubjectDB.drop_all(session=None)
    await TimetableDB.drop_all(session=None)
    await DocumentsGroupsDB.drop_all(session=None)
    await DocumentsDB.drop_all(session=None)
    shutil.rmtree(Documents.LOCAL_PATH, ignore_errors=True)


async def parse_all():
    await drop_tables()
    
    steps = [
        ("Teachers", parse_teachers),
        ("Rooms", parse_rooms),
        ("Classes", add_classes),
        ("Groups", parse_all_groups),
        ("Timetable", parse_timetable),
        ("Documents", parse_documents)
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for name, func in steps:
            if func == add_classes or func == parse_all_groups:
                await func() if func == add_classes else await func(client)
            else:
                await func(client)

    print("\n[DONE] All tasks completed successfully")


def parse_substitutions_html(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    results = []

    months_pl = {
        'stycznia': 1, 'lutego': 2, 'marca': 3, 'kwietnia': 4,
        'maja': 5, 'czerwca': 6, 'lipca': 7, 'sierpnia': 8,
        'września': 9, 'października': 10, 'listopada': 11, 'grudnia': 12
    }

    tables = soup.find_all('table', class_='substitution')

    for table in tables:
        caption = table.find('caption')
        if not caption:
            continue

        orig_teacher_tag = caption.find('a')
        orig_teacher_name = orig_teacher_tag.get_text(strip=True) if orig_teacher_tag else "Unknown"

        caption_text = caption.get_text(strip=True)
        date_part = caption_text.split('(')[0].strip()
        day_str, month_pl_str = date_part.split()

        day = int(day_str)
        month = months_pl.get(month_pl_str.lower(), 1)
        year = datetime.now().year

        dt_object = datetime(year, month, day)

        rows = table.find_all('tr')
        for row in rows:
            cols = row.find_all('td')
            if len(cols) < 3: 
                continue

            lesson_number = cols[0].get_text(strip=True)
            sub_teacher_name = cols[2].get_text(strip=True)

            results.append({
                "orig_teacher_name": orig_teacher_name,
                "sub_teacher_name": sub_teacher_name,
                "lesson_number": int(lesson_number) if lesson_number.isdigit() else lesson_number,
                "date": dt_object
            })

    return results

async def parse_substitutions():
    try:
        await init_sqlalchemy()
        await SubstitutionDB.delete_outdated()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{BASE_URL}/timetable/class/1/")
            substitutions = parse_substitutions_html(resp.text)
            for sub in substitutions:
                try:
                    canceled = sub['sub_teacher_name'].lower() == "odwołane"
                    
                    orig_teacher = await TeacherDB.get_teacher_by_name(sub['orig_teacher_name'], session=None)
                    sub_teacher = await TeacherDB.get_teacher_by_name(sub['sub_teacher_name'], session=None)
                    if not orig_teacher:
                        print(f"[WARN] Original teacher '{sub['orig_teacher_name']}' not found in DB.")
                        continue
                    
                    if not sub_teacher and not canceled:
                        print(f"[WARN] Substitute teacher '{sub['sub_teacher_name']}' not found in DB.")
                        continue
    
                    lesson = await TimetableDB.get_lesson_by_teacher_time(teacher_id=orig_teacher.id, lesson_number=sub["lesson_number"], day_of_week=sub["date"].weekday(), session=None)
    
                    if not lesson:
                        continue
    
                    timetable_obj, subject_name = lesson
                    
                    if not canceled:
                        new_sub = Substitution(
                            date=sub['date'],
                            lesson_id=timetable_obj.id,
                            lesson_name=subject_name,
                            teacher_id=int(str(sub_teacher.id)), 
                            room_id=timetable_obj.room_id
                        )
                        
                        print(f"[DB] Upserted substitution for {sub['date'].strftime('%Y-%m-%d')} - {subject_name} ({orig_teacher.first_name} {orig_teacher.second_name} -> {sub_teacher.first_name} {sub_teacher.second_name})")
                    else:
                        new_sub = Substitution(
                            date=sub['date'],
                            lesson_id=timetable_obj.id,
                            lesson_name="Odwołane",
                            teacher_id=orig_teacher.id,
                            room_id=None # type: ignore
                        )
                        print(f"[DB] Upserted cancellation for {sub['date'].strftime('%Y-%m-%d')} - {subject_name} ({orig_teacher.first_name} {orig_teacher.second_name} -> Odwołane)")

                    await SubstitutionDB.upsert_substitution(new_sub, session=None)
                    
                except Exception as e:
                    print(f"[ERR] Processing substitution entry: {str(e).splitlines()[0]}")
            
    except Exception as e:
        print(f"[ERR] Fetching substitutions: {str(e).splitlines()[0]}")
        return
        


async def main():
    await init_sqlalchemy()
    await parse_all()


if __name__ == "__main__":
    asyncio.run(parse_substitutions())