const SCROLL_SPEED_PX_PER_SEC = 40;
const WAIT_TOP_MS             = 8000;
const WAIT_BOTTOM_MS          = 12000;
const FAST_SCROLL_MS          = 500;

const DAY_ABBREV  = ['Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'So', 'Nd'];
const DAY_NAMES   = ['Poniedziałek', 'Wtorek', 'Środa', 'Czwartek', 'Piątek'];
const MONTH_NAMES = [
    'stycznia','lutego','marca','kwietnia','maja','czerwca',
    'lipca','sierpnia','września','października','listopada','grudnia'
];

const state = {
    substitutions:    [],
    groupAbsences:    [],
    roomReservations: [],
    groups:           [],
    bells:            {},
    refreshInterval:  60000,
};

function updateClock() {
    const now    = new Date();
    const jsDay  = now.getDay();
    const dayIdx = jsDay === 0 ? 6 : jsDay - 1; 

    const pad = n => String(n).padStart(2, '0');
    document.getElementById('clock-display').textContent =
        `${DAY_ABBREV[dayIdx]}, ${pad(now.getDate())}.${pad(now.getMonth() + 1)} ` +
        `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;

    updateTimeStatus(now, dayIdx);
}

function parseTimeSec(str) {
    const [h, m] = str.split(':').map(Number);
    return h * 3600 + m * 60;
}

function formatMinSec(totalSec) {
    const m = Math.floor(totalSec / 60);
    const s = totalSec % 60;
    return `${m}:${String(s).padStart(2, '0')}`;
}

function updateTimeStatus(now, dayIdx) {
    const el = document.getElementById('time-status');
    if (dayIdx >= 5 || !Object.keys(state.bells).length) {
        el.style.display = 'none';
        return;
    }

    const curSec   = now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds();
    const bellNums = Object.keys(state.bells).map(Number).sort((a, b) => a - b);
    const lastEnd  = parseTimeSec(state.bells[bellNums[bellNums.length - 1]].end);

    if (curSec >= lastEnd) { el.style.display = 'none'; return; }

    el.style.display = 'block';

    const firstStart = parseTimeSec(state.bells[bellNums[0]].start);
    if (curSec < firstStart) {
        el.textContent = `Do rozpoczęcia zajęć: ${formatMinSec(firstStart - curSec)}`;
        return;
    }

    for (const num of bellNums) {
        const start = parseTimeSec(state.bells[num].start);
        const end   = parseTimeSec(state.bells[num].end);
        if (curSec >= start && curSec < end) {
            el.textContent = `Do końca ${num} lekcji pozostało: ${formatMinSec(end - curSec)}`;
            return;
        }
        if (curSec < start) {
            el.textContent = `Początek lekcji ${num} za: ${formatMinSec(start - curSec)}`;
            return;
        }
    }
    el.style.display = 'none';
}

function bellTime(num) {
    return state.bells[num] ? `${state.bells[num].start}–${state.bells[num].end}` : '';
}

function renderAll() {
    renderSubstitutions();
    renderGroupAbsences();
    renderRoomReservations();
}

function renderSubstitutions() {
    const container = document.getElementById('display-substitutions');
    container.innerHTML = '';

    const seen  = new Set();
    const items = state.substitutions.filter(s => {
        if (!s.is_canceled && !s.sub_subject_name) return false;
        const key = `${s.day_of_week}-${s.lesson_number}-${s.group_id}`;
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
    });

    if (!items.length) return;

    const grouped = {};
    items.forEach(s => {
        let d;
        if (s.sub_date) {
            d = new Date(s.sub_date);
        } else {
            d = new Date();
            const jsDay   = d.getDay();
            const curWDay = jsDay === 0 ? 6 : jsDay - 1;
            let diff      = s.day_of_week - curWDay;
            if (curWDay >= 4 && s.day_of_week === 0) diff = 7 - curWDay;
            d.setDate(d.getDate() + diff);
        }
        const dayIdx  = d.getDay() === 0 ? 6 : d.getDay() - 1;
        const dateStr = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${DAY_NAMES[dayIdx] || ''})`;
        const tName   = s.teacher_full_name || s.teacher_initials || '';
        const teacher = `<a href="/timetable/teacher/${s.teacher_id}" class="entity-link-big" title="${s.teacher_full_name || ''}">${tName}</a>`;
        const key     = `${dateStr}||${s.teacher_id}`;
        if (!grouped[key]) grouped[key] = { header: `${dateStr} – ${teacher}`, items: [] };
        grouped[key].items.push(s);
    });

    for (const { header, items: cardItems } of Object.values(grouped)) {
        const rows = cardItems
            .sort((a, b) => a.lesson_number - b.lesson_number)
            .map(s => {
                const subName = s.sub_teacher_full_name || s.sub_teacher_initials || '';
                const substitute = s.is_canceled
                    ? '<span style="font-size: 1rem" class="canceled-label">odwołane</span>'
                    : (s.sub_teacher_id
                        ? `<a href="/timetable/teacher/${s.sub_teacher_id}" class="entity-link-big">${subName}</a>`
                        : subName);

                const roomId   = s.is_canceled ? s.room_id : (s.sub_room_id || s.room_id);
                const roomName = s.is_canceled ? (s.room_short || '') : (s.sub_room_short || s.room_short || '');
                const roomLink = roomId
                    ? `<a href="/timetable/room/${roomId}" class="entity-link-big">${roomName}</a>`
                    : roomName;

                const groupLink = s.group_id
                    ? `<a href="/timetable/group/${s.group_id}" class="entity-link-big">${s.group_name || ''}</a>`
                    : (s.group_name || '');

                return `<tr>
                    <td style="font-weight:500 font-size: 1.5rem">${s.lesson_number}</td>
                    <td style="font-size: 1rem">${bellTime(s.lesson_number)}</td>
                    <td>${substitute}</td>
                    <td>${groupLink}</td>
                    <td>${roomLink}</td>
                </tr>`;
            }).join('');

        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `
            <div class="sub-card-header">${header}</div>
            <table class="sub-table">
                <thead><tr><th>Nr</th><th>Godz.</th><th>Zastępca</th><th>Grupa</th><th>Sala</th></tr></thead>
                <tbody>${rows}</tbody>
            </table>`;
        container.appendChild(card);
    }
}

function renderGroupAbsences() {
    const section   = document.getElementById('display-absences-section');
    const container = document.getElementById('display-absences');
    container.innerHTML = '';

    if (!state.groupAbsences.length) { section.style.display = 'none'; return; }
    section.style.display = 'block';

    const grouped = {};
    state.groupAbsences.forEach(abs => {
        const d      = new Date(abs.date);
        const dayIdx = d.getDay() === 0 ? 6 : d.getDay() - 1;
        const key    = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${DAY_NAMES[dayIdx] || ''})`;
        if (!grouped[key]) grouped[key] = [];
        grouped[key].push(abs);
    });

    for (const [dateStr, absItems] of Object.entries(grouped)) {
        const rows = absItems.map(abs => {
            const groupObj  = state.groups.find(g => g.id === abs.group_id);
            const groupName = groupObj ? groupObj.name : `ID: ${abs.group_id}`;
            const groupLink = abs.group_id
                    ? `<a href="/timetable/group/${abs.group_id}" class="entity-link-big">${groupName}</a>`
                    : (groupName);
            let lessons = `${abs.from_lesson_id}–${abs.to_lesson_id}`;
            if (abs.from_lesson_id === 0 && abs.to_lesson_id === 10) lessons = 'Cały dzień';
            else if (abs.from_lesson_id === abs.to_lesson_id) lessons = `${abs.from_lesson_id}`;
            return `<tr><td>${groupLink}</td><td>${lessons}</td><td>${abs.reason || ''}</td></tr>`;
        }).join('');

        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `
            <div class="sub-card-header">${dateStr}</div>
            <table class="sub-table">
                <thead><tr><th>Grupa</th><th>Lekcje</th><th>Powód</th></tr></thead>
                <tbody>${rows}</tbody>
            </table>`;
        container.appendChild(card);
    }
}

function renderRoomReservations() {
    const section   = document.getElementById('display-reservations-section');
    const container = document.getElementById('display-reservations');
    container.innerHTML = '';

    if (!state.roomReservations.length) { section.style.display = 'none'; return; }
    section.style.display = 'block';

    const grouped = {};
    state.roomReservations.forEach(res => {
        const d      = new Date(res.date);
        const dayIdx = d.getDay() === 0 ? 6 : d.getDay() - 1;
        const key    = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${DAY_NAMES[dayIdx] || ''})`;
        if (!grouped[key]) grouped[key] = [];
        grouped[key].push(res);
    });

    for (const [dateStr, resItems] of Object.entries(grouped)) {
        const rows = resItems
            .sort((a, b) => a.lesson_number - b.lesson_number)
            .map(res => {
                const teacherLink = `<a href="/timetable/teacher/${res.teacher_id}" class="entity-link-big">${res.teacher_full_name || res.teacher_initials}</a>`;
                const roomLink    = `<a href="/timetable/room/${res.room_id}" class="entity-link-big">${res.room_short}</a>`;
                return `<tr>
                    <td style="font-weight:500">${res.lesson_number}</td>
                    <td>${bellTime(res.lesson_number)}</td>
                    <td>${teacherLink}</td>
                    <td>${roomLink}</td>
                </tr>`;
            }).join('');

        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `
            <div class="sub-card-header">${dateStr}</div>
            <table class="sub-table">
                <thead><tr><th>Nr</th><th>Godz.</th><th>Nauczyciel</th><th>Sala</th></tr></thead>
                <tbody>${rows}</tbody>
            </table>`;
        container.appendChild(card);
    }
}

let scrollPhase     = 'wait-top';
let scrollPhaseTs   = null; 
let scrollUpStartY  = 0;
let lastFrameTs     = null;
let rafId           = null;

function startScroll() {
    scrollPhase   = 'wait-top';
    scrollPhaseTs = null;
    lastFrameTs   = null;
    window.scrollTo(0, 0);
    if (!rafId) rafId = requestAnimationFrame(scrollFrame);
}

function resetScrollToTop() {
    window.scrollTo(0, 0);
    scrollPhase   = 'wait-top';
    scrollPhaseTs = null;
    lastFrameTs   = null;
}

function scrollFrame(ts) {
    rafId = null;

    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;

    if (!scrollPhaseTs) scrollPhaseTs = ts;
    if (!lastFrameTs)   lastFrameTs   = ts;
    const dt = (ts - lastFrameTs) / 1000;
    lastFrameTs = ts;

    if (maxScroll > 5) {
        if (scrollPhase === 'wait-top') {
            if (ts - scrollPhaseTs >= WAIT_TOP_MS) {
                scrollPhase   = 'down';
                scrollPhaseTs = ts;
            }
        } else if (scrollPhase === 'down') {
            window.scrollBy(0, SCROLL_SPEED_PX_PER_SEC * dt);
            if (window.scrollY >= maxScroll - 1) {
                window.scrollTo(0, maxScroll);
                scrollPhase   = 'wait-bottom';
                scrollPhaseTs = ts;
            }
        } else if (scrollPhase === 'wait-bottom') {
            if (ts - scrollPhaseTs >= WAIT_BOTTOM_MS) {
                scrollPhase   = 'up';
                scrollPhaseTs = ts;
                scrollUpStartY = window.scrollY;
            }
        } else if (scrollPhase === 'up') {
            const progress = Math.min(1, (ts - scrollPhaseTs) / FAST_SCROLL_MS);
            window.scrollTo(0, scrollUpStartY * (1 - progress));
            if (progress >= 1) {
                window.scrollTo(0, 0);
                scrollPhase   = 'wait-top';
                scrollPhaseTs = ts;
            }
        }
    }

    rafId = requestAnimationFrame(scrollFrame);
}

function getIsoTargetDate() {
    const now = new Date();
    const d   = new Date(now);
    const day = now.getDay();
    if (day === 5)      d.setDate(d.getDate() + 3); 
    else if (day === 6) d.setDate(d.getDate() + 2); 
    else if (day === 0) d.setDate(d.getDate() + 1); 
    const pad = n => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

async function fetchData() {
    try {
        const isoDate = getIsoTargetDate();
        const [subs, absences, reservations] = await Promise.all([
            fetch(`/api/public/substitutions/week?date=${isoDate}`).then(r => r.json()),
            fetch('/api/public/group_absences/get_all').then(r => r.json()),
            fetch('/api/public/room_reservations/get_all').then(r => r.json()),
        ]);

        const changed =
            JSON.stringify(subs)         !== JSON.stringify(state.substitutions)    ||
            JSON.stringify(absences)     !== JSON.stringify(state.groupAbsences)    ||
            JSON.stringify(reservations) !== JSON.stringify(state.roomReservations);

        if (changed) {
            state.substitutions    = subs;
            state.groupAbsences    = absences;
            state.roomReservations = reservations;
            renderAll();
            resetScrollToTop();
        }
    } catch (e) {
        console.error('Display refresh error', e);
    }
}

function init() {
    const data = JSON.parse(document.getElementById('initial-data').textContent);

    state.substitutions    = data.substitutions    || [];
    state.groupAbsences    = data.group_absences   || [];
    state.roomReservations = data.room_reservations || [];
    state.groups           = data.groups            || [];
    state.refreshInterval  = data.refresh_interval  || 60000;

    state.bells = (data.bells_data.bells || []).reduce((acc, b) => {
        acc[b.number] = { start: b.start, end: b.end };
        return acc;
    }, {});

    renderAll();
    updateClock();
    setInterval(updateClock, 1000);

    startScroll();

    setInterval(fetchData, state.refreshInterval);

    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') fetchData();
    });
}

document.addEventListener('DOMContentLoaded', init);