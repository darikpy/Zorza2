const API_ABSENCES = '/api/group_absences';
const API_GROUPS = '/api/groups/get_all';

let groups = [];
let allAbsences = [];
let selectedDate = null;
let currentCal = new Date();

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year'),
    dateBadge: document.getElementById('date-badge'),
    placeholder: document.getElementById('placeholder'),
    absencesPanel: document.getElementById('absences-panel'),
    panelDateTitle: document.getElementById('panel-date-title'),
    absencesList: document.getElementById('absences-list'),
    modalOverlay: document.getElementById('modal-overlay'),
    addBtn: document.getElementById('add-btn'),
    closeModal: document.getElementById('close-modal'),
    addForm: document.getElementById('add-form'),
    fGroup: document.getElementById('f-group'),
    fFrom: document.getElementById('f-from'),
    fTo: document.getElementById('f-to'),
    fReason: document.getElementById('f-reason'),
};

const MONTH_NAMES = [
    'Styczeń','Luty','Marzec','Kwiecień','Maj','Czerwiec',
    'Lipiec','Sierpień','Wrzesień','Październik','Listopad','Grudzień'
];

async function init() {
    [groups, allAbsences] = await Promise.all([
        fetch(API_GROUPS).then(r => r.json()),
        fetch(`${API_ABSENCES}/get_all`).then(r => r.json()),
    ]);
    
    

    groups.sort((a, b) => {
        const aCala = a.name.includes('Cała');
        const bCala = b.name.includes('Cała');
        if (aCala && !bCala) return -1;
        if (!aCala && bCala) return 1;
        return a.name.localeCompare(b.name, 'pl-PL');
    });
    
    DOM.fGroup.innerHTML = groups
        .map(g => `<option value="${g.id}">${g.name}</option>`)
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

        const hasAbsences = allAbsences.some(a => {
            const d = new Date(a.date);
            return d.getFullYear() === year && d.getMonth() === month && d.getDate() === day;
        });
        if (hasAbsences) cell.classList.add('has-absences');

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
    DOM.absencesPanel.style.display = 'block';
    renderAbsences();
}

function renderAbsences() {
    const y = selectedDate.getFullYear();
    const m = selectedDate.getMonth();
    const d = selectedDate.getDate();

    const dayAbsences = allAbsences.filter(a => {
        const dt = new Date(a.date);
        return dt.getFullYear() === y && dt.getMonth() === m && dt.getDate() === d;
    });

    DOM.absencesList.innerHTML = '';

    if (dayAbsences.length === 0) {
        DOM.absencesList.innerHTML = '<p class="empty-text">Brak nieobecności w tym dniu.</p>';
        return;
    }

    dayAbsences.forEach((a, idx) => {
        const group = groups.find(g => g.id === a.group_id);
        const groupName = group ? group.name : `Grupa #${a.group_id}`;

        const card = document.createElement('div');
        card.className = 'absence-card';
        card.style.animationDelay = `${idx * 0.05}s`;

        const reasonHtml = (a.reason && a.reason !== 'brak')
            ? `<span class="absence-reason">${a.reason}</span>`
            : '';

        card.innerHTML = `
            <div class="absence-info">
                <span class="absence-group">${groupName}</span>
                <span class="absence-meta">Lekcje ${a.from_lesson_id} – ${a.to_lesson_id}</span>
                ${reasonHtml}
            </div>
            <button class="btn btn-danger" onclick="deleteAbsence(${a.id})">Usuń</button>
        `;
        DOM.absencesList.appendChild(card);
    });
}

function openModal() {
    DOM.fFrom.value = 0;
    DOM.fTo.value = 10;
    DOM.fReason.value = 'brak';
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
        group_id: parseInt(DOM.fGroup.value),
        date: getIsoDate(),
        from_lesson_id: parseInt(DOM.fFrom.value),
        to_lesson_id: parseInt(DOM.fTo.value),
        reason: DOM.fReason.value.trim() || 'brak',
    };

    try {
        const res = await fetch(`${API_ABSENCES}/add`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });

        if (res.ok) {
            closeModal();
            allAbsences = await fetch(`${API_ABSENCES}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderAbsences();
        } else {
            alert('Błąd zapisu.');
        }
    } catch {
        alert('Błąd połączenia.');
    }
}

async function deleteAbsence(id) {
    // if (!confirm('Czy na pewno chcesz usunąć tę nieobecność?')) return;
    try {
        const res = await fetch(`${API_ABSENCES}/${id}`, { method: 'DELETE' });
        if (res.ok) {
            allAbsences = await fetch(`${API_ABSENCES}/get_all`).then(r => r.json());
            renderCalendar(currentCal);
            renderAbsences();
        }
    } catch {}
}

document.addEventListener('DOMContentLoaded', init);