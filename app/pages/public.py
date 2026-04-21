from collections import Counter
from datetime import timedelta, datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request, Depends
from fastapi import status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.public.timetable import get_classes_by_groups, get_room_reservations, get_public_week_timetable, \
    get_bells_handler, get_groups_handler, get_all_rooms_handler, get_all_teachers_handler, get_all_classes_handler, \
    get_public_week_substitutions
from app.core import cache_response
from app.core.config import Timings
from app.db import get_session
from app.pages.public_utils import (
    get_target_date, build_schedule_grid, parse_selected_group_ids, filter_schedule_grid,
    get_today_weekday, get_today_date_display, preprocess_substitutions, preprocess_absences, preprocess_reservations
)
from app.services import ClassDB, GroupAbsenceDB, BellsDB, ShortenLessonsDB

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT.parent / "frontend"

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(directory="frontend/public")

@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    path = BASE_DIR / "favicon.ico"
    if path.exists():
        return FileResponse(path)
    return {"detail": "Favicon not found"}


@router.get("/")
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def serve_index(request: Request, session: AsyncSession = Depends(get_session)):
    classes = await ClassDB.get_all_classes(session)
    sorted_classes = sorted(classes, key=lambda c: c.name)

    grouped_classes = {}
    for c in sorted_classes:
        grade = c.name[0]
        if grade not in grouped_classes:
            grouped_classes[grade] = []
        grouped_classes[grade].append(c)

    return templates.TemplateResponse(
        request=request,
        name="home/index.html",
        context={"grouped_classes": grouped_classes}
    )


@router.get("/home", include_in_schema=False, response_class=RedirectResponse)
async def redirect_to_home():
    return RedirectResponse(url="/")


@router.get("/menu", include_in_schema=False, response_class=RedirectResponse)
async def redirect_to_menu():
    return RedirectResponse(url="/")


@router.get("/manage", include_in_schema=False, response_class=RedirectResponse)
async def serve_manage():
    return RedirectResponse(status_code=status.HTTP_303_SEE_OTHER, url="/admin")


@router.get("/timetable", response_class=RedirectResponse)
async def redirect_to_default_timetable(
        request: Request,
        type: Optional[str] = Query(None, description="Type of timetable", examples=["class", "teacher", "room"]),
        id: Optional[str] = Query(None, description="ID of the entity (class, teacher, or room)", examples=[1, 2, 3])
):
    saved_url = request.cookies.get("defaultTimetable")
    if type and id:
        url = f"/timetable/{type}/{id}"
    elif saved_url:
        url = saved_url
    else:
        url = "/timetable/class/1"

    return RedirectResponse(url=url)


@router.get("/timetable/groups/{group_ids}", include_in_schema=False, response_class=RedirectResponse)
async def redirect_groups(
        group_ids: str,
        session: AsyncSession = Depends(get_session)
):
    try:
        try:
            target_ids = [int(id_.strip()) for id_ in group_ids.split(",") if id_.strip()]
        except ValueError:
            return RedirectResponse(url="/timetable")

        if not target_ids:
            return RedirectResponse(url="/timetable")

        classes_by_groups = await get_classes_by_groups(session=session)

        class_counts = Counter()
        for g_id in target_ids:
            for class_obj in classes_by_groups.get(g_id, []):
                class_counts[class_obj.id] += 1

        if not class_counts:
            return RedirectResponse(url="/timetable")

        most_common_class_id, _ = class_counts.most_common(1)[0]

        found_class = await ClassDB.get_class_by_id(most_common_class_id, session=session)
        if not found_class:
            return RedirectResponse(url="/timetable")

        valid_class_groups = set(found_class.group_ids)
        final_groups = [str(g_id) for g_id in target_ids if g_id in valid_class_groups]

        final_url = f"/timetable/class/{most_common_class_id}"
        if final_groups:
            final_url += f"?groups={','.join(final_groups)}"

        return RedirectResponse(url=final_url, status_code=307) 

    except Exception:
        return RedirectResponse(url="/timetable")


@router.get("/timetable/{entity_type}/{entity_id}")
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def render_timetable_page(
        request: Request,
        entity_type: str = None,
        entity_id: int = None,
        groups: Optional[str] = Query(None, description="Comma-separated group IDs to pre-filter (class view only)"),
        session: AsyncSession = Depends(get_session)
):
    classes_list = await get_all_classes_handler(session)
    teachers_list = await get_all_teachers_handler(session)
    rooms_list = await get_all_rooms_handler(session)
    groups_list = await get_groups_handler(session)

    bells_info = await get_bells_handler(session)

    target_date = get_target_date()
    date_str = target_date.strftime('%Y-%m-%d')

    schedule_data = []
    substitutions_data = []
    absences_data = []
    reservations_data = []

    if entity_type and entity_id:
        schedule_resp = await get_public_week_timetable(
            entity_type=entity_type,
            entity_id=entity_id,
            date=date_str,
            session=session
        )
        schedule_data = [r if isinstance(r, dict) else r.dict() for r in schedule_resp]

        subs_resp = await get_public_week_substitutions(date=date_str, session=session)
        substitutions_data = [r if isinstance(r, dict) else r.dict() for r in subs_resp]

        today_d = target_date.date()
        absences_resp = await GroupAbsenceDB.get_all(session)
        absences_data = [
            {
                "id": r.id,
                "group_id": r.group_id,
                "date": r.date.isoformat(),
                "from_lesson_id": r.from_lesson_id,
                "to_lesson_id": r.to_lesson_id,
                "reason": r.reason or "brak"
            }
            for r in absences_resp if r.date.date() >= today_d
        ]

        reservations_data = await get_room_reservations(session)

    schedule_grid = build_schedule_grid(schedule_data)
    selected_group_ids = parse_selected_group_ids(entity_type, groups)
    schedule_grid_filtered = filter_schedule_grid(schedule_grid, selected_group_ids, entity_type)
    today_weekday = get_today_weekday()
    today_date_display = get_today_date_display()

    # ── Teacher/Room SSR: add fake substitutions and group-absence marks to the grid ──
    if entity_type in ('teacher', 'room') and entity_id and substitutions_data:
        _now = datetime.today()

        # Build lookups for expanding "Cała klasa" absences to all sibling groups
        _group_name_map = {g.id: g.name for g in groups_list}
        _group_to_class_groups: dict[int, list[int]] = {}
        for cls in classes_list:
            for gid in (cls.group_ids or []):
                _group_to_class_groups[gid] = cls.group_ids or []

        _absent_keys = set()
        for ab in absences_data:
            ad = ab.get('date', '')
            ad = datetime.fromisoformat(ad).date() if isinstance(ad, str) else (ad.date() if hasattr(ad, 'date') else ad)
            day_idx = ad.weekday()
            if day_idx > 4:
                continue
            # Expand whole-class absences to cover all sibling groups in the same class
            affected_gids = {ab['group_id']}
            if 'Cała' in _group_name_map.get(ab['group_id'], ''):
                affected_gids.update(_group_to_class_groups.get(ab['group_id'], []))
            for ln in range(ab['from_lesson_id'], ab['to_lesson_id'] + 1):
                for gid in affected_gids:
                    _absent_keys.add(f"{gid}-{day_idx}-{ln}")

        def _make_fake(s):
            return {
                'is_fake_sub': True,
                'lesson_number': s['lesson_number'], 'day_of_week': s['day_of_week'],
                'subject_short': s.get('sub_subject_name') or s.get('subject_short', ''),
                'subject_name': s.get('sub_subject_name') or s.get('subject_name', ''),
                'group_name': s.get('group_name', ''), 'group_id': s.get('group_id'),
                'class_ids': s.get('class_ids', []),
                'teacher_id': s.get('sub_teacher_id'),
                'teacher_initials': s.get('sub_teacher_initials', ''),
                'teacher_full_name': s.get('sub_teacher_full_name', ''),
                'room_id': s.get('sub_room_id') or s.get('room_id'),
                'room_short': s.get('sub_room_short') or s.get('room_short', ''),
                'room_full': s.get('sub_room_full') or s.get('room_full', ''),
            }

        def _is_my_sub(s):
            if entity_type == 'teacher':
                return s.get('sub_teacher_id') == entity_id
            return s.get('sub_room_id') == entity_id or (not s.get('sub_room_id') and s.get('room_id') == entity_id)

        _used = set()
        for key, lessons in schedule_grid_filtered.items():
            for idx, lesson in enumerate(lessons):
                if lesson.get('is_fake_sub'):
                    continue
                gid, ln, dow = lesson.get('group_id'), lesson.get('lesson_number'), lesson.get('day_of_week')
                if f"{gid}-{dow}-{ln}" in _absent_keys:
                    lesson['is_group_absent'] = True
                # Only substitute-canceled lessons are replaced by a fake sub.
                # Group-absent lessons stay struck-through; any covering substitution is added below.
                if lesson.get('is_canceled'):
                    for s in substitutions_data:
                        if s.get('is_canceled') or not s.get('sub_subject_name'):
                            continue
                        if s['lesson_number'] != ln or s['day_of_week'] != dow or not _is_my_sub(s):
                            continue
                        sk = f"{s.get('id')}-{ln}-{dow}-{s.get('group_id')}"
                        if sk in _used:
                            continue
                        lessons[idx] = _make_fake(s)
                        _used.add(sk)
                        break
        for s in substitutions_data:
            if s.get('is_canceled') or not s.get('sub_subject_name'):
                continue
            if s['day_of_week'] < 0 or s['day_of_week'] > 4 or not _is_my_sub(s):
                continue
            sk = f"{s.get('id')}-{s['lesson_number']}-{s['day_of_week']}-{s.get('group_id')}"
            if sk in _used:
                continue
            gk = f"{s['lesson_number']}-{s['day_of_week']}"
            if gk not in schedule_grid_filtered:
                schedule_grid_filtered[gk] = []
            cell = schedule_grid_filtered[gk]
            if not any(l.get('group_id') == s.get('group_id') for l in cell):
                cell.append(_make_fake(s))
        for key in schedule_grid_filtered:
            schedule_grid_filtered[key].sort(key=lambda l: l.get('group_id') or 0)

    bells_dict = {b.number: {'start': b.start, 'end': b.end} for b in bells_info.bells}
    _DAYS_PL = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
    _MONTHS_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
                  "września", "października", "listopada", "grudnia"]
    _now = datetime.today()
    subs_grouped_list = preprocess_substitutions(substitutions_data, selected_group_ids, entity_type, _now, _DAYS_PL, _MONTHS_PL, entity_id=entity_id)
    absences_grouped_list = preprocess_absences(absences_data, groups_list, _DAYS_PL, _MONTHS_PL)
    reservations_grouped_list = preprocess_reservations(reservations_data, _DAYS_PL, _MONTHS_PL)

    initial_data = {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "classes": [c.dict() for c in classes_list],
        "teachers": [t.dict() for t in teachers_list],
        "rooms": [r.dict() for r in rooms_list],
        "groups": [g.dict() for g in groups_list],
        "bells_data": {
            "today_lessons_type": bells_info.today_lessons_type,
            "tomorrow_lessons_type": bells_info.tomorrow_lessons_type,
            "bells": [b.dict() for b in bells_info.bells]
        },
        "schedule": schedule_data,
        "substitutions": substitutions_data,
        "group_absences": absences_data,
        "room_reservations": reservations_data,
        "selected_groups": selected_group_ids,
        "refresh_interval": Timings.FRONTEND_REFRESH_INTERVAL_SECONDS * 1000 # Convert to milliseconds
    }

    safe_initial_data = jsonable_encoder(initial_data)

    return templates.TemplateResponse(
        request=request,
        name="timetable/index.html", 
        context={
            "request": request,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "classes": classes_list,
            "teachers": teachers_list,
            "rooms": rooms_list,
            "bells": bells_info.bells,
            "bells_today_type": bells_info.today_lessons_type,
            "schedule": schedule_data,
            "schedule_grid": schedule_grid_filtered,
            "today_weekday": today_weekday,
            "today_str": datetime.today().strftime('%Y-%m-%d'),
            "today_date_display": today_date_display,
            "day_names": ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek"],
            "bells_dict": bells_dict,
            "subs_grouped": subs_grouped_list,
            "absences_grouped": absences_grouped_list,
            "reservations_grouped": reservations_grouped_list,
            "initial_data": safe_initial_data
        }
    )


@router.get("/documents", response_class=HTMLResponse)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def documents_page():
    path = BASE_DIR / "public" / "documents" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")


@router.get("/about", response_class=HTMLResponse)
async def about_page():
    path = BASE_DIR / "public" / "about" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")


@router.get("/contact", response_class=HTMLResponse)
async def contact_page():
    path = BASE_DIR / "public" / "contact" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")


@router.get("/interclass_matches", response_class=HTMLResponse)
@cache_response(expire=Timings.CACHE_RESPONSE_SECONDS)
async def interclass_matches_page():
    path = BASE_DIR / "public" / "interclass_matches" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")


def _bells_status(now_time, bells_raw, today_type: str | None) -> str:
    if today_type == "canceled":
        return "Dzisiaj lekcje odwołane"

    use_shorten = today_type == "shorten"
    for bell in bells_raw:
        start = bell.shorten_start_time if use_shorten else bell.start_time
        end = bell.shorten_end_time if use_shorten else bell.end_time
        if start and end and start <= now_time <= end:
            return f"Trwa lekcja {bell.number}"

    first_start = (bells_raw[0].shorten_start_time if use_shorten else bells_raw[0].start_time) if bells_raw else None
    last_end = (bells_raw[-1].shorten_end_time if use_shorten else bells_raw[-1].end_time) if bells_raw else None

    if first_start and now_time < first_start:
        return "Lekcje jeszcze się nie zaczęły"
    if last_end and now_time > last_end:
        return "Lekcje się już skończyły"
    return "Przerwa"


@router.get("/timetable/display")
async def display_page(request: Request, session: AsyncSession = Depends(get_session)):
    bells_info = await get_bells_handler(session)
    groups_list = await get_groups_handler(session)

    target_date = datetime.today()
    current_day = target_date.weekday()
    if current_day == 4:
        target_date += timedelta(days=3)
    elif current_day == 5:
        target_date += timedelta(days=2)
    elif current_day == 6:
        target_date += timedelta(days=1)

    date_str = target_date.strftime('%Y-%m-%d')

    subs_resp = await get_public_week_substitutions(date=date_str, session=session)
    substitutions_data = [r if isinstance(r, dict) else r.dict() for r in subs_resp]

    today_d = datetime.today().date()
    absences_resp = await GroupAbsenceDB.get_all(session)
    absences_data = [
        {
            "id": r.id,
            "group_id": r.group_id,
            "date": r.date.isoformat(),
            "from_lesson_id": r.from_lesson_id,
            "to_lesson_id": r.to_lesson_id,
            "reason": r.reason or "brak"
        }
        for r in absences_resp if r.date.date() >= today_d
    ]

    reservations_data = await get_room_reservations(session)

    initial_data = jsonable_encoder({
        "substitutions": substitutions_data,
        "group_absences": absences_data,
        "room_reservations": reservations_data,
        "groups": [g.dict() for g in groups_list],
        "bells_data": {
            "today_lessons_type": bells_info.today_lessons_type,
            "bells": [b.dict() for b in bells_info.bells]
        },
        "refresh_interval": Timings.FRONTEND_REFRESH_INTERVAL_SECONDS * 1000
    })

    return templates.TemplateResponse(
        request=request,
        name="display/index.html", 
        context={
            "request": request,
            "initial_data": initial_data
        }
    )


@router.get("/timetable/schedules", response_class=HTMLResponse)
async def bells_page(request: Request, session: AsyncSession = Depends(get_session)):
    def _fmt_time(t) -> str:
        return f"{t.hour:02d}:{t.minute:02d}"

    DAYS_PL = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
    MONTHS_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]

    now = datetime.today()
    bells_raw = await BellsDB.get_bells(session=session)
    today_shorten = await ShortenLessonsDB.get_shorten_lessons(now, session=session)
    tomorrow_shorten = await ShortenLessonsDB.get_shorten_lessons(now + timedelta(days=1), session=session)

    today_type = today_shorten.type if today_shorten else None
    tomorrow_type = tomorrow_shorten.type if tomorrow_shorten else None

    is_weekend = now.weekday() >= 5
    date_str = f"{DAYS_PL[now.weekday()]}, {now.day} {MONTHS_PL[now.month - 1]} {now.year}"
    status = "" if is_weekend else _bells_status(now.time(), bells_raw, today_type)

    bells = [
        {
            "number": b.number,
            "start": _fmt_time(b.start_time),
            "end": _fmt_time(b.end_time),
            "shorten_start": _fmt_time(b.shorten_start_time) if b.shorten_start_time else None,
            "shorten_end": _fmt_time(b.shorten_end_time) if b.shorten_end_time else None,
            "is_active": (not is_weekend) and _is_bell_active(now.time(), b, today_type),
        }
        for b in bells_raw
    ]

    return templates.TemplateResponse(
        request=request,
        name="bells/index.html", 
        context={
            "request": request,
            "bells": bells,
            "today_type": today_type,
            "tomorrow_type": tomorrow_type,
            "date_str": date_str,
            "status": status,
            "is_weekend": is_weekend,
        }
    )


def _is_bell_active(now_time, bell, today_type: str | None) -> bool:
    if today_type == "canceled":
        return False
    use_shorten = today_type == "shorten"
    start = bell.shorten_start_time if use_shorten else bell.start_time
    end = bell.shorten_end_time if use_shorten else bell.end_time
    return bool(start and end and start <= now_time <= end)
