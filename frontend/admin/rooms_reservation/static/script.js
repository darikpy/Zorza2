const API_RESERVATIONS = '/api/room_reservations';
const API_TEACHERS = '/api/public/teachers/get_all';
const API_ROOMS = '/api/public/rooms/get_all';

let teachers = [];
let rooms = [];
let allReservations = [];
let selectedDate = null;
let currentCal = new Date();

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year'),
    dateBadge: document.getElementById('date-badge'),
    placeholder: document.getElementById('placeholder'),
    reservationsPanel: document.getElementById('reservations-panel'),
    panelDateTitle: document.getElementById('panel-date-title'),
    reservationsList: document.getElementById('reservations-list'),
    modalOverlay: document.getElementById('modal-overlay'),
    addBtn: document.getElementById('add-btn'),
    closeModal: document.getElementById('close-modal'),
    addForm: document.getElementById('add-form'),
    fLesson: document.getElementById('f-lesson'),
    fTeacher: document.getElementById('f-teacher'),
    fRoom: document.getElementById('f-room'),
};

const MONTH_NAMES = [
    'Styczeń','Luty','Marzec','Kwiecień','Maj','Czerwiec',
    'Lipiec','Sierpień','Wrzesień','Październik','Listopad','Grudzień'
];

async function init() {
    [teachers, rooms, allReservations] = await Promise.all([
        fetch(API_TEACHERS).then(r => r.json()),
        fetch(API_ROOMS).then(r => r.json()),
        fetch(`${API_RESERVATIONS}/get_all`).then(r => r.json()),
    ]);

    // Populate lesson selector (0–10)
    for (let i = 0; i <= 10; i++) {
        DOM.fLesson.add(new Option(`Lekcja ${i}`, i));
    }
    DOM.fLesson.value = 1;

    DOM.fTeacher.innerHTML = teachers
        .map(t => `<option value="${t.id}">${t.second_name} ${t.first_name}</option>`)
        .join('');

    DOM.fRoom.innerHTML = rooms
        .map(r => `<option value="${r.id}">${r.short_name}</option>`)
        .join('');

    renderCalendar(currentCal);

    document.getElementById('prev-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() - 1);
        renderCalendar(currentCal);
    });
    document.getElementById('next-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() + 1);
        renderCalendar(currentCal);
    });

    DOM.addBtn.addEventListener('click', openModal);
    DOM.closeModal.addEventListener('click', closeModal);
    DOM.modalOverlay.addEventListener('click', e => { if (e.target === DOM.modalOverlay) closeModal(); });
    DOM.addForm.addEventListener('submit', handleAdd);
}

function renderCalendar(date) {
    DOM.calDays.innerHTML = '';
    const year = date.getFullYear();
    const month = date.getMonth();
    DOM.monthYear.textContent = `${MONTH_NAMES[month]} ${year}`;

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const emptySlots = firstDay === 0 ? 6 : firstDay - 1;

    for (let i = 0; i < emptySlots; i++) DOM.calDays.appendChild(document.createElement('div'));

    for (let day = 1; day <= daysInMonth; day++) {
        const cellDate = new Date(year, month, day);
        const dow = cellDate.getDay();
        const cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.textContent = day;

        const hasReservations = allReservations.some(r => {
            const d = new Date(r.date);
            return d.getFullYear() === year && d.getMonth() === month && d.getDate() === day;
        });
        if (hasReservations) cell.classList.add('has-reservations');

        if (selectedDate && cellDate.getTime() === selectedDate.getTime()) cell.classList.add('selected');

        if (dow === 0 || dow === 6) {
            cell.classList.add('weekend', 'disabled');
        } else if (cellDate < today) {
            cell.classList.add('disabled');
        } else {
            cell.addEventListener('click', () => selectDate(cellDate, cell));
        }

        DOM.calDays.appendChild(cell);
    }
}

function selectDate(dateObj, cell) {
    document.querySelectorAll('.cal-day').forEach(c => c.classList.remove('selected'));
    cell.classList.add('selected');
    selectedDate = dateObj;

    DOM.dateBadge.textContent = dateObj.toLocaleDateString('pl-PL');

    const label = dateObj.toLocaleDateString('pl-PL', {
        weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
    });
    DOM.panelDateTitle.textContent = label.charAt(0).toUpperCase() + label.slice(1);

    DOM.placeholder.style.display = 'none';
    DOM.reservationsPanel.style.display = 'block';
    renderReservations();
}

function renderReservations() {
    const y = selectedDate.getFullYear();
    const m = selectedDate.getMonth();
    const d = selectedDate.getDate();

    const dayReservations = allReservations
        .filter(r => {
            const dt = new Date(r.date);
            return dt.getFullYear() === y && dt.getMonth() === m && dt.getDate() === d;
        });

    DOM.reservationsList.innerHTML = '';

    if (dayReservations.length === 0) {
        DOM.reservationsList.innerHTML = '<p class="empty-text">Brak rezerwacji w tym dniu.</p>';
        return;
    }

    dayReservations.forEach((res, idx) => {
        const teacher = teachers.find(t => t.id === res.teacher_id);
        const room = rooms.find(r => r.id === res.room_id);
        const teacherName = teacher ? `${teacher.second_name} ${teacher.first_name}` : `Nauczyciel #${res.teacher_id}`;
        const roomName = room ? room.short_name : `Sala #${res.room_id}`;

        const card = document.createElement('div');
        card.className = 'reservation-card';
        card.style.animationDelay = `${idx * 0.05}s`;

        card.innerHTML = `
            <div class="reservation-info">
                <span class="reservation-lesson">Lekcja ${res.lesson_number}</span>
                <div class="reservation-meta">
                    <span class="meta-teacher">${teacherName}</span>
                    <span class="meta-sep">·</span>
                    <span class="meta-room">${roomName}</span>
                </div>
            </div>
            <button class="btn btn-danger" onclick="deleteReservation(${res.id})">Usuń</button>
        `;
        DOM.reservationsList.appendChild(card);
    });
}

function openModal() {
    DOM.fLesson.value = 1;
    DOM.modalOverlay.classList.add('active');
}

function closeModal() {
    DOM.modalOverlay.classList.remove('active');
}

function getIsoDate() {
    const y = selectedDate.getFullYear();
    const m = String(selectedDate.getMonth() + 1).padStart(2, '0');
    const d = String(selectedDate.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}T00:00:00`;
}

async function handleAdd(e) {
    e.preventDefault();
    const payload = {
        room_id: parseInt(DOM.fRoom.value),
        teacher_id: parseInt(DOM.fTeacher.value),
        lesson_number: parseInt(DOM.fLesson.value),
        date: getIsoDate(),
    };

    try {
        const res = await fetch(`${API_RESERVATIONS}/add`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });

        if (res.ok) {
            closeModal();
            allReservations = await fetch(`${API_RESERVATIONS}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderReservations();
        } else {
            const err = await res.json().catch(() => ({}));
            alert(err.detail || 'Błąd zapisu.');
        }
    } catch {
        alert('Błąd połączenia.');
    }
}

async function deleteReservation(id) {
    try {
        const res = await fetch(`${API_RESERVATIONS}/${id}`, { method: 'DELETE' });
        if (res.ok) {
            allReservations = await fetch(`${API_RESERVATIONS}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderReservations();
        }
    } catch {}
}

document.addEventListener('DOMContentLoaded', init);