const API_MATCHES = '/api/interclass_matches';
const API_CLASSES = '/api/public/classes/get_all';

let classes = [];
let allMatches = [];
let pendingMatches = [];
let selectedDate = null;
let currentCal = new Date();
let editingId = null;

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year'),
    dateBadge: document.getElementById('date-badge'),
    placeholder: document.getElementById('placeholder'),
    matchesPanel: document.getElementById('matches-panel'),
    panelDateTitle: document.getElementById('panel-date-title'),
    matchesList: document.getElementById('matches-list'),
    modalOverlay: document.getElementById('modal-overlay'),
    modalTitle: document.getElementById('modal-title'),
    addBtn: document.getElementById('add-btn'),
    closeModalBtn: document.getElementById('close-modal'),
    matchForm: document.getElementById('match-form'),
    fTime: document.getElementById('f-time'),
    fType: document.getElementById('f-type'),
    fClass1: document.getElementById('f-class1'),
    fClass2: document.getElementById('f-class2'),
};

const MONTH_NAMES = [
    'Styczeń','Luty','Marzec','Kwiecień','Maj','Czerwiec',
    'Lipiec','Sierpień','Wrzesień','Październik','Listopad','Grudzień'
];

async function init() {
    [classes, allMatches, pendingMatches] = await Promise.all([
        fetch(API_CLASSES).then(r => r.json()),
        fetch(`${API_MATCHES}/get_all`).then(r => r.json()),
        fetch(`${API_MATCHES}/get_pending`).then(r => r.json()),
    ]);

    const options = classes.map(c => `<option value="${c.name}">${c.name}</option>`).join('');
    DOM.fClass1.innerHTML = options;
    DOM.fClass2.innerHTML = options;

    updatePendingBadge();
    renderCalendar(currentCal);

    document.getElementById('prev-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() - 1);
        renderCalendar(currentCal);
    });
    document.getElementById('next-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() + 1);
        renderCalendar(currentCal);
    });

    DOM.addBtn.addEventListener('click', openAddModal);
    DOM.closeModalBtn.addEventListener('click', closeModal);
    DOM.modalOverlay.addEventListener('click', e => { if (e.target === DOM.modalOverlay) closeModal(); });
    DOM.matchForm.addEventListener('submit', handleSubmit);
}

function renderCalendar(date) {
    DOM.calDays.innerHTML = '';
    const year = date.getFullYear();
    const month = date.getMonth();
    DOM.monthYear.textContent = `${MONTH_NAMES[month]} ${year}`;

    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const emptySlots = firstDay === 0 ? 6 : firstDay - 1;

    for (let i = 0; i < emptySlots; i++) {
        DOM.calDays.appendChild(document.createElement('div'));
    }

    for (let day = 1; day <= daysInMonth; day++) {
        const cellDate = new Date(year, month, day);
        const dow = cellDate.getDay();
        const isPast = cellDate < today;

        const cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.textContent = day;

        if (isPast) {
            cell.classList.add('disabled');
            cell.style.opacity = '0.5';
            cell.style.cursor = 'not-allowed';
        }

        if (dow === 0 || dow === 6) {
            cell.classList.add('weekend');
        }

        const hasMatches = allMatches.some(m => {
            const d = new Date(m.date);
            return d.getFullYear() === year && d.getMonth() === month && d.getDate() === day;
        });
        
        if (hasMatches) {
            cell.classList.add('has-reservations');
        }

        if (selectedDate && cellDate.getTime() === selectedDate.getTime()) {
            cell.classList.add('selected');
        }

        if (!isPast) {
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
    DOM.matchesPanel.style.display = 'block';
    renderMatches();
}

function renderMatches() {
    const y = selectedDate.getFullYear();
    const m = selectedDate.getMonth();
    const d = selectedDate.getDate();

    const dayMatches = allMatches
        .filter(r => {
            const dt = new Date(r.date);
            return dt.getFullYear() === y && dt.getMonth() === m && dt.getDate() === d;
        })
        .sort((a, b) => new Date(a.date) - new Date(b.date));

    DOM.matchesList.innerHTML = '';

    if (dayMatches.length === 0) {
        DOM.matchesList.innerHTML = '<p class="empty-text">Brak meczów w tym dniu.</p>';
        return;
    }

    dayMatches.forEach((match, idx) => {
        const dt = new Date(match.date);
        const timeStr = `${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}`;

        const card = document.createElement('div');
        card.className = 'reservation-card';
        card.style.animationDelay = `${idx * 0.05}s`;
        card.innerHTML = `
            <div class="reservation-info">
                <span class="reservation-lesson">${timeStr} · ${match.class_one} vs ${match.class_two}</span>
                <div class="reservation-meta">
                    <span class="meta-room">${match.type}</span>
                </div>
            </div>
            <div class="card-actions">
                <button class="btn btn-secondary btn-sm" onclick="openEditModal(${match.id})">Edytuj</button>
                <button class="btn btn-danger" onclick="deleteMatch(${match.id})">Usuń</button>
            </div>
        `;
        DOM.matchesList.appendChild(card);
    });
}

function openAddModal() {
    editingId = null;
    DOM.modalTitle.textContent = 'Dodaj mecz';
    DOM.fTime.value = '';
    DOM.fType.value = '';
    DOM.fClass1.selectedIndex = 0;
    DOM.fClass2.selectedIndex = 0;
    DOM.modalOverlay.classList.add('active');
}

function openEditModal(id) {
    const match = allMatches.find(m => m.id === id);
    if (!match) return;
    editingId = id;
    DOM.modalTitle.textContent = 'Edytuj mecz';
    const dt = new Date(match.date);
    DOM.fTime.value = `${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}`;
    DOM.fType.value = match.type;
    DOM.fClass1.value = match.class_one;
    DOM.fClass2.value = match.class_two;
    DOM.modalOverlay.classList.add('active');
}

function closeModal() {
    DOM.modalOverlay.classList.remove('active');
}

function parseTime(input) {
    const cleaned = input.trim().replace('.', ':');
    const parts = cleaned.split(':');
    if (parts.length !== 2) return null;
    const h = parseInt(parts[0], 10);
    const m = parseInt(parts[1], 10);
    if (isNaN(h) || isNaN(m) || h < 0 || h > 23 || m < 0 || m > 59) return null;
    return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

function buildIsoDate(timeStr) {
    const y = selectedDate.getFullYear();
    const mo = String(selectedDate.getMonth() + 1).padStart(2, '0');
    const d = String(selectedDate.getDate()).padStart(2, '0');
    return `${y}-${mo}-${d}T${timeStr}:00`;
}

async function handleSubmit(e) {
    e.preventDefault();
    const timeStr = parseTime(DOM.fTime.value);
    if (!timeStr) { alert('Nieprawidłowy format czasu. Użyj np. 8:55 lub 08.55'); return; }
    
    if (DOM.fClass1.value === DOM.fClass2.value) { alert("Wybrane klasy muszą się od siebie różnić"); return; }

    const payload = {
        date: buildIsoDate(timeStr),
        type: DOM.fType.value.trim(),
        class_one: DOM.fClass1.value,
        class_two: DOM.fClass2.value,
    };

    try {
        let res;
        if (editingId !== null) {
            res = await fetch(`${API_MATCHES}/edit`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: editingId, ...payload }),
            });
        } else {
            res = await fetch(`${API_MATCHES}/add`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
        }

        if (res.ok) {
            closeModal();
            allMatches = await fetch(`${API_MATCHES}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderMatches();
        } else {
            const err = await res.json().catch(() => ({}));
            alert(err.detail || 'Błąd zapisu.');
        }
    } catch {
        alert('Błąd połączenia.');
    }
}

async function deleteMatch(id) {
    // if (!confirm('Czy na pewno chcesz usunąć ten mecz?')) return;
    try {
        const res = await fetch(`${API_MATCHES}/${id}`, { method: 'DELETE' });
        if (res.ok) {
            allMatches = await fetch(`${API_MATCHES}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderMatches();
        }
    } catch {}
}

function updatePendingBadge() {
    const wrapper = document.getElementById('pending-wrapper');
    const countEl = document.getElementById('pending-count');
    countEl.textContent = pendingMatches.length;
    wrapper.style.display = pendingMatches.length > 0 ? 'block' : 'none';
}

function togglePendingPanel() {
    const panel = document.getElementById('pending-panel');
    const backdrop = document.getElementById('pending-backdrop');
    const isOpen = panel.classList.contains('open');
    if (isOpen) {
        closePendingPanel();
    } else {
        renderPendingList();
        panel.classList.add('open');
        backdrop.classList.add('active');
    }
}

function closePendingPanel() {
    document.getElementById('pending-panel').classList.remove('open');
    document.getElementById('pending-backdrop').classList.remove('active');
}

function renderPendingList() {
    const list = document.getElementById('pending-list');
    if (pendingMatches.length === 0) {
        list.innerHTML = '<div class="pending-empty">Brak oczekujących zgłoszeń.</div>';
        return;
    }

    list.innerHTML = '';
    pendingMatches.forEach((match, idx) => {
        const dt = new Date(match.date);
        const dateStr = dt.toLocaleDateString('pl-PL', { day: 'numeric', month: 'long', year: 'numeric' });
        const timeStr = `${String(dt.getHours()).padStart(2,'0')}:${String(dt.getMinutes()).padStart(2,'0')}`;

        const item = document.createElement('div');
        item.className = 'pending-item';
        item.style.animationDelay = `${idx * 0.05}s`;
        item.id = `pending-item-${match.id}`;
        item.innerHTML = `
            <div class="pending-item-info">${match.class_one} vs ${match.class_two}</div>
            <div class="pending-item-meta">${dateStr}, ${timeStr} · ${match.type}</div>
            <div class="pending-item-actions">
                <button class="btn-approve" onclick="approveMatch(${match.id})">Zatwierdź</button>
                <button class="btn-reject" onclick="rejectMatch(${match.id})">Odrzuć</button>
            </div>
        `;
        list.appendChild(item);
    });
}

async function approveMatch(id) {
    try {
        const res = await fetch(`${API_MATCHES}/approve?match_id=${id}`, { method: 'PUT' });
        if (res.ok) {
            pendingMatches = pendingMatches.filter(m => m.id !== id);
            allMatches = await fetch(`${API_MATCHES}/get_all`).then(r => r.json());
            updatePendingBadge();
            renderPendingList();
            if (selectedDate) renderMatches();
            renderCalendar(currentCal);
        }
    } catch {}
}

async function rejectMatch(id) {
    try {
        const res = await fetch(`${API_MATCHES}/${id}`, { method: 'DELETE' });
        if (res.ok) {
            pendingMatches = pendingMatches.filter(m => m.id !== id);
            updatePendingBadge();
            renderPendingList();
        }
    } catch {}
}

document.addEventListener('DOMContentLoaded', init);