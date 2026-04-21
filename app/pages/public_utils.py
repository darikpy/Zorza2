# Utility functions for timetable rendering and data processing
# All comments and function names must be in English.

from collections import OrderedDict
from datetime import datetime, timedelta


def get_target_date() -> datetime:
    """Return the next school day (skip weekends)."""
    target_date = datetime.today()
    current_day = target_date.weekday()
    if current_day == 4:
        target_date += timedelta(days=3)
    elif current_day == 5:
        target_date += timedelta(days=2)
    elif current_day == 6:
        target_date += timedelta(days=1)
    return target_date


def build_schedule_grid(schedule_data: list) -> dict:
    """Build grid map for efficient Jinja2 rendering (lesson_number-day_of_week → lessons)."""
    schedule_grid = {}
    for lesson in schedule_data:
        key = f"{lesson['lesson_number']}-{lesson['day_of_week']}"
        if key not in schedule_grid:
            schedule_grid[key] = []
        schedule_grid[key].append(lesson)
    for key in schedule_grid:
        schedule_grid[key].sort(key=lambda l: l.get('group_id') or 0)
    return schedule_grid


def parse_selected_group_ids(entity_type: str, groups: str) -> list:
    """Parse selected group IDs from URL param (class view only)."""
    selected_group_ids = []
    if entity_type == 'class' and groups:
        try:
            selected_group_ids = [int(g.strip()) for g in groups.split(',') if g.strip()]
        except ValueError:
            selected_group_ids = []
    return selected_group_ids


def filter_schedule_grid(schedule_grid: dict, selected_group_ids: list, entity_type: str) -> dict:
    """Build a filtered grid for SSR — only render the groups the user pre-selected."""
    if selected_group_ids and entity_type == 'class':
        selected_set = set(selected_group_ids)
        return {
            key: [l for l in lessons if l.get('group_id') in selected_set]
            for key, lessons in schedule_grid.items()
        }
    return schedule_grid


def get_today_weekday() -> int:
    today_weekday = datetime.today().weekday()
    if today_weekday >= 5:
        today_weekday = -1
    return today_weekday


def get_today_date_display() -> str:
    _DAYS_PL = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
    _MONTHS_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
                  "września", "października", "listopada", "grudnia"]
    _now = datetime.today()
    return f"{_DAYS_PL[_now.weekday()]}, {_now.day} {_MONTHS_PL[_now.month - 1]} {_now.year}"


def preprocess_substitutions(substitutions_data, selected_group_ids, entity_type, _now, _DAYS_PL, _MONTHS_PL, entity_id=None):
    """Filter, deduplicate, compute dates, group by date+teacher for substitutions."""
    _seen_sk = set()
    _subs_filtered = []
    for sub in substitutions_data:
        if not sub.get('is_canceled') and not sub.get('sub_subject_name'):
            continue
        sk = f"{sub['day_of_week']}-{sub['lesson_number']}-{sub.get('group_id')}"
        if sk in _seen_sk:
            continue
        _seen_sk.add(sk)
        _subs_filtered.append(sub)
    _cur_wday = _now.weekday()
    subs_grouped = OrderedDict()
    for sub in _subs_filtered:
        if sub.get('sub_date'):
            sd = sub['sub_date']
            if isinstance(sd, str):
                sd = datetime.fromisoformat(sd)
        else:
            diff = sub['day_of_week'] - _cur_wday
            if _cur_wday >= 4 and sub['day_of_week'] == 0:
                diff = 7 - _cur_wday
            sd = _now + timedelta(days=diff)
        day_name = _DAYS_PL[sd.weekday()] if sd.weekday() < len(_DAYS_PL) else ''
        date_str = f"{sd.day} {_MONTHS_PL[sd.month - 1]} ({day_name})"
        t_name = sub.get('teacher_full_name') or sub.get('teacher_initials') or ''
        gk = f"{date_str}||{sub.get('teacher_id', '')}||{t_name}"
        if gk not in subs_grouped:
            subs_grouped[gk] = {
                'date_str': date_str,
                'teacher_id': sub.get('teacher_id'),
                'teacher_name': t_name,
                'teacher_full_name': sub.get('teacher_full_name', ''),
                'items': []
            }
        highlight = False
        if entity_type == 'class':
            if selected_group_ids:
                highlight = sub.get('group_id') in set(selected_group_ids)
            else:
                highlight = sub.get('group_id') is not None
        elif entity_type == 'group' and entity_id is not None:
            highlight = sub.get('group_id') == entity_id
        elif entity_type == 'teacher' and entity_id is not None:
            highlight = not sub.get('is_canceled') and sub.get('sub_teacher_id') == entity_id
        subs_grouped[gk]['items'].append({**sub, '_highlight': highlight})
    for g in subs_grouped.values():
        g['items'].sort(key=lambda s: s.get('lesson_number', 0))
    return list(subs_grouped.values())


def preprocess_absences(absences_data, groups_list, _DAYS_PL, _MONTHS_PL):
    """Group absences by date, resolve group names."""
    _groups_dict = {g.id: g for g in groups_list}
    absences_grouped = OrderedDict()
    for ab in absences_data:
        ad = ab.get('date', '')
        ad_dt = datetime.fromisoformat(ad) if isinstance(ad, str) else ad
        day_name = _DAYS_PL[ad_dt.weekday()] if ad_dt.weekday() < len(_DAYS_PL) else ''
        date_str = f"{ad_dt.day} {_MONTHS_PL[ad_dt.month - 1]} ({day_name})"
        if date_str not in absences_grouped:
            absences_grouped[date_str] = []
        grp = _groups_dict.get(ab['group_id'])
        fl, tl = ab['from_lesson_id'], ab['to_lesson_id']
        lekcje = "Cały dzień" if fl == 0 and tl == 10 else (str(fl) if fl == tl else f"{fl}-{tl}")
        absences_grouped[date_str].append({
            'group_name': grp.name if grp else f"ID: {ab['group_id']}",
            'lekcje': lekcje,
            'reason': ab.get('reason') or '',
        })
    return [{'date_str': k, 'items': v} for k, v in absences_grouped.items()]


def preprocess_reservations(reservations_data, _DAYS_PL, _MONTHS_PL):
    """Group room reservations by date."""
    reservations_grouped = OrderedDict()
    _res_dicts = [r.dict() if hasattr(r, 'dict') else r for r in reservations_data] if reservations_data else []
    for rd in _res_dicts:
        rd_date = rd.get('date')
        if isinstance(rd_date, str):
            rd_date = datetime.fromisoformat(rd_date)
        day_name = _DAYS_PL[rd_date.weekday()] if rd_date.weekday() < len(_DAYS_PL) else ''
        date_str = f"{rd_date.day} {_MONTHS_PL[rd_date.month - 1]} ({day_name})"
        if date_str not in reservations_grouped:
            reservations_grouped[date_str] = []
        reservations_grouped[date_str].append(rd)
    for items in reservations_grouped.values():
        items.sort(key=lambda r: r.get('lesson_number', 0))
    return [{'date_str': k, 'items': v} for k, v in reservations_grouped.items()]
