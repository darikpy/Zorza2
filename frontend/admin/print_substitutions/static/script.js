const API_BASE = '/api/substitutions';

let state = { date: null, selectedIds: new Set() };

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year-display'),
    dateBadge: document.getElementById('date-badge'),
    statePlaceholder: document.getElementById('state-placeholder'),
    stateLoading: document.getElementById('state-loading'),
    stateEmpty: document.getElementById('state-empty'),
    teachersPanel: document.getElementById('teachers-panel'),
    teachersList: document.getElementById('teachers-list'),
    selectAll: document.getElementById('select-all'),
    printBtn: document.getElementById('print-btn'),
    pdfModal: document.getElementById('pdf-modal'),
    pdfFrame: document.getElementById('pdf-frame'),
    printFromModal: document.getElementById('print-from-modal'),
    closePdfModal: document.getElementById('close-pdf-modal'),
};

let currentDate = new Date();
const maxDate = new Date();
maxDate.setMonth(maxDate.getMonth() + 2);
maxDate.setDate(0);

function showState(name) {
    DOM.statePlaceholder.style.display = name === 'placeholder' ? 'block' : 'none';
    DOM.stateLoading.style.display = name === 'loading' ? 'block' : 'none';
    DOM.stateEmpty.style.display = name === 'empty' ? 'block' : 'none';
    DOM.teachersPanel.style.display = name === 'teachers' ? 'block' : 'none';
}

function getIsoDate() {
    return new Date(state.date.getTime() - state.date.getTimezoneOffset() * 60000)
        .toISOString().split('T')[0] + 'T00:00:00';
}

function renderCalendar(date) {
    DOM.calDays.innerHTML = '';
    const year = date.getFullYear();
    const month = date.getMonth();
    const monthNames = [
        'Styczeń', 'Luty', 'Marzec', 'Kwiecień', 'Maj', 'Czerwiec',
        'Lipiec', 'Sierpień', 'Wrzesień', 'Październik', 'Listopad', 'Grudzień'
    ];
    DOM.monthYear.textContent = `${monthNames[month]} ${year}`;

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const emptySlots = firstDay === 0 ? 6 : firstDay - 1;

    for (let i = 0; i < emptySlots; i++) {
        DOM.calDays.appendChild(document.createElement('div'));
    }

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    for (let day = 1; day <= daysInMonth; day++) {
        const cellDate = new Date(year, month, day);
        const dow = cellDate.getDay();
        const cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.textContent = day;

        if (dow === 0 || dow === 6) {
            cell.classList.add('weekend', 'disabled');
        } else if (cellDate < today || cellDate > maxDate) {
            cell.classList.add('disabled');
        } else {
            cell.addEventListener('click', () => selectDate(cellDate, cell));
        }

        if (state.date && cellDate.getTime() === state.date.getTime()) {
            cell.classList.add('selected');
        }

        DOM.calDays.appendChild(cell);
    }
}

async function selectDate(dateObj, cellElement) {
    document.querySelectorAll('.cal-day').forEach(c => c.classList.remove('selected'));
    cellElement.classList.add('selected');

    state.date = dateObj;
    state.selectedIds.clear();

    DOM.dateBadge.textContent = dateObj.toLocaleDateString('pl-PL');
    DOM.dateBadge.classList.add('has-date');

    showState('loading');
    await loadTeachers();
}

async function loadTeachers() {
    try {
        const res = await fetch(`${API_BASE}/teachers_with_substitutions?date=${getIsoDate()}`);
        const teachers = await res.json();

        if (!Array.isArray(teachers) || teachers.length === 0) {
            showState('empty');
            return;
        }

        DOM.teachersList.innerHTML = '';
        state.selectedIds = new Set(teachers.map(t => t.id));

        teachers.forEach(t => {
            const label = document.createElement('label');
            label.className = 'check-row';
            label.innerHTML = `
                <span class="custom-check">
                    <input type="checkbox" class="teacher-cb" data-id="${t.id}" checked>
                    <span class="checkmark"></span>
                </span>
                <span class="check-name">${t.second_name} ${t.first_name}</span>
            `;
            label.querySelector('input').addEventListener('change', e => {
                if (e.target.checked) {
                    state.selectedIds.add(t.id);
                } else {
                    state.selectedIds.delete(t.id);
                }
                syncSelectAll();
                DOM.printBtn.disabled = state.selectedIds.size === 0;
            });
            DOM.teachersList.appendChild(label);
        });

        DOM.selectAll.checked = true;
        DOM.printBtn.disabled = false;
        showState('teachers');
    } catch {
        showState('empty');
    }
}

function syncSelectAll() {
    const all = document.querySelectorAll('.teacher-cb');
    const checked = document.querySelectorAll('.teacher-cb:checked');
    DOM.selectAll.indeterminate = checked.length > 0 && checked.length < all.length;
    DOM.selectAll.checked = checked.length === all.length;
}

DOM.selectAll.addEventListener('change', () => {
    const checked = DOM.selectAll.checked;
    document.querySelectorAll('.teacher-cb').forEach(cb => {
        cb.checked = checked;
        const id = parseInt(cb.dataset.id);
        if (checked) {
            state.selectedIds.add(id);
        } else {
            state.selectedIds.delete(id);
        }
    });
    DOM.printBtn.disabled = state.selectedIds.size === 0;
});

DOM.printBtn.addEventListener('click', async () => {
    if (state.selectedIds.size === 0) return;

    DOM.printBtn.disabled = true;
    const originalHtml = DOM.printBtn.innerHTML;
    DOM.printBtn.innerHTML = '<span class="spinner" style="width:18px;height:18px;border-width:2px;margin:0;display:inline-block;vertical-align:middle"></span> Generowanie...';

    try {
        const res = await fetch(`${API_BASE}/generate_pdf`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                date: getIsoDate(),
                teacher_ids: Array.from(state.selectedIds)
            })
        });

        if (!res.ok) throw new Error();

        const blob = await res.blob();
        const url = URL.createObjectURL(blob);

        DOM.pdfFrame.onload = () => {
            try {
                DOM.pdfFrame.contentWindow.focus();
                DOM.pdfFrame.contentWindow.print();
            } catch {}
            DOM.pdfFrame.onload = null;
        };

        DOM.pdfFrame.src = url;
        DOM.pdfModal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    } catch {
        alert('Błąd generowania PDF.');
    } finally {
        DOM.printBtn.disabled = false;
        DOM.printBtn.innerHTML = originalHtml;
    }
});

DOM.printFromModal.addEventListener('click', () => {
    const frame = DOM.pdfFrame;
    try {
        frame.contentWindow.focus();
        frame.contentWindow.print();
    } catch {
        window.open(frame.src, '_blank');
    }
});

function closePdfModal() {
    const prevSrc = DOM.pdfFrame.src;
    DOM.pdfModal.style.display = 'none';
    DOM.pdfFrame.src = '';
    document.body.style.overflow = '';
    if (prevSrc.startsWith('blob:')) URL.revokeObjectURL(prevSrc);
}

DOM.closePdfModal.addEventListener('click', closePdfModal);

DOM.pdfModal.addEventListener('click', e => {
    if (e.target === DOM.pdfModal) closePdfModal();
});

document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && DOM.pdfModal.style.display !== 'none') closePdfModal();
});

document.getElementById('prev-month').addEventListener('click', () => {
    currentDate = new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1);
    renderCalendar(currentDate);
});

document.getElementById('next-month').addEventListener('click', () => {
    const next = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1);
    if (next <= maxDate) {
        currentDate = next;
        renderCalendar(currentDate);
    }
});

renderCalendar(currentDate);