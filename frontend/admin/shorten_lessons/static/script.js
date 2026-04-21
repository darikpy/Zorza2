const API = '/api/shorten_lessons';

let dateTypes = new Map();
let bells = [];
let selectedDate = null;
let currentCal = new Date();

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year'),
    statusBadge: document.getElementById('status-badge'),
    placeholder: document.getElementById('placeholder'),
    bellsPanel: document.getElementById('bells-panel'),
    panelDateTitle: document.getElementById('panel-date-title'),
    typeBadge: document.getElementById('type-badge'),
    bellsTbody: document.getElementById('bells-tbody'),
    radioNormal: document.getElementById('radio-normal'),
    radioShorten: document.getElementById('radio-shorten'),
    radioCanceled: document.getElementById('radio-canceled'),
};

const MONTH_NAMES = [
    'Styczeń','Luty','Marzec','Kwiecień','Maj','Czerwiec',
    'Lipiec','Sierpień','Wrzesień','Październik','Listopad','Grudzień'
];

function toKey(date) {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, '0');
    const d = String(date.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
}

async function init() {
    const [records, bellsData] = await Promise.all([
        fetch(`${API}/get_all`).then(r => r.json()),
        fetch(`${API}/bells`).then(r => r.json()),
    ]);

    dateTypes = new Map(records.map(r => [r.date, r.type]));
    bells = bellsData;

    renderBellsTable();
    renderCalendar(currentCal);

    document.getElementById('prev-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() - 1);
        renderCalendar(currentCal);
    });

    document.getElementById('next-month').addEventListener('click', () => {
        currentCal.setMonth(currentCal.getMonth() + 1);
        renderCalendar(currentCal);
    });

    [DOM.radioNormal, DOM.radioShorten, DOM.radioCanceled].forEach(radio => {
        radio.addEventListener('change', handleRadioChange);
    });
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
        const key = toKey(cellDate);
        const type = dateTypes.get(key) || null;
        const cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.textContent = day;

        if (type === 'shorten') cell.classList.add('shorten');
        if (type === 'canceled') cell.classList.add('canceled');
        if (selectedDate && toKey(cellDate) === toKey(selectedDate)) cell.classList.add('selected');

        if (dow === 0 || dow === 6) {
            cell.classList.add('weekend', 'disabled');
        } else if (cellDate < today) {
            cell.classList.add('disabled');
        } else {
            cell.addEventListener('click', () => handleDayClick(cellDate));
        }

        DOM.calDays.appendChild(cell);
    }
}

function handleDayClick(dateObj) {
    selectedDate = dateObj;
    renderCalendar(currentCal);
    updatePanel(dateObj);
}

async function handleRadioChange() {
    if (!selectedDate) return;
    const key = toKey(selectedDate);
    const isoDate = `${key}T00:00:00`;
    const newType = document.querySelector('input[name="lesson-type"]:checked').value;

    try {
        const res = await fetch(`${API}/toggle`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ date: isoDate, type: newType }),
        });
        if (!res.ok) throw new Error();

        if (newType === 'normal') {
            dateTypes.delete(key);
        } else {
            dateTypes.set(key, newType);
        }

        renderCalendar(currentCal);
        updatePanel(selectedDate);
    } catch {
        alert('Błąd połączenia.');
    }
}

function updatePanel(dateObj) {
    const key = toKey(dateObj);
    const type = dateTypes.get(key) || 'normal';

    const label = dateObj.toLocaleDateString('pl-PL', {
        weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
    });
    DOM.panelDateTitle.textContent = label.charAt(0).toUpperCase() + label.slice(1);

    const radioMap = { normal: DOM.radioNormal, shorten: DOM.radioShorten, canceled: DOM.radioCanceled };
    radioMap[type].checked = true;

    const badgeLabels = { normal: 'Normalne', shorten: 'Skrócone', canceled: 'Odwołane' };
    DOM.typeBadge.textContent = badgeLabels[type];
    DOM.typeBadge.className = `type-status-badge type-${type}`;

    const statusLabels = {
        normal: dateObj.toLocaleDateString('pl-PL'),
        shorten: `Skrócone – ${dateObj.toLocaleDateString('pl-PL')}`,
        canceled: `Odwołane – ${dateObj.toLocaleDateString('pl-PL')}`,
    };
    DOM.statusBadge.textContent = statusLabels[type];
    DOM.statusBadge.className = `status-badge status-${type}`;

    DOM.placeholder.style.display = 'none';
    DOM.bellsPanel.style.display = 'block';
}

function renderBellsTable() {
    DOM.bellsTbody.innerHTML = '';
    bells.forEach((b, idx) => {
        const tr = document.createElement('tr');
        tr.style.animationDelay = `${idx * 0.03}s`;
        const shortenCell = b.shorten_start
            ? `<span class="time-shorten">${b.shorten_start} – ${b.shorten_end}</span>`
            : `<span class="time-none">—</span>`;
        tr.innerHTML = `
            <td><span class="lesson-num">${b.number}</span></td>
            <td><span class="time-normal">${b.start} – ${b.end}</span></td>
            <td>${shortenCell}</td>
        `;
        DOM.bellsTbody.appendChild(tr);
    });
}

document.addEventListener('DOMContentLoaded', init);