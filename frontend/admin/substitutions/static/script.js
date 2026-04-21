const API_BASE = '/api/substitutions';
const API_TEACHERS = '/api/teachers/get_all';
const API_ROOMS = '/api/rooms/get_all';
const API_GROUPS = '/api/groups/get_all';
const API_SUBJECTS = '/api/subjects/get_all';

let globals = { teachers: [], rooms: [], groups: [], subjects: [] };
let state = { date: null, dayOfWeek: null, teacherId: null };

const DOM = {
    calDays: document.getElementById('calendar-days'),
    monthYear: document.getElementById('month-year-display'),
    teachersPanel: document.getElementById('teachers-panel'),
    teachersList: document.getElementById('teachers-list'),
    lessonsContainer: document.getElementById('lessons-container'),
    lessonsPlaceholder: document.getElementById('lessons-placeholder'),
    dateBadge: document.getElementById('selected-date-display')
};

let currentDate = new Date();
const maxDate = new Date();
maxDate.setMonth(maxDate.getMonth() + 2);
maxDate.setDate(0); 

async function init() {
    const [t, r, g, s] = await Promise.all([
        fetch(API_TEACHERS).then(res => res.json()),
        fetch(API_ROOMS).then(res => res.json()),
        fetch(API_GROUPS).then(res => res.json()),
        fetch(API_SUBJECTS).then(res => res.json())
    ]);
    
    globals.teachers = t;
    globals.rooms = r;
    globals.groups = g;
    globals.subjects = s;
    
    globals.teachers.sort((a, b) => {
      return a.second_name.localeCompare(b.second_name);
    });
    
    renderCalendar(currentDate);
    
    document.getElementById('prev-month').addEventListener('click', () => {
        currentDate = new Date(currentDate.getFullYear(), currentDate.getMonth() - 1, 1);
        renderCalendar(currentDate);
    });

    document.getElementById('next-month').addEventListener('click', () => {
        const nextM = new Date(currentDate.getFullYear(), currentDate.getMonth() + 1, 1);
        if (nextM <= maxDate) {
            currentDate = nextM;
            renderCalendar(currentDate);
        }
    });
}

function renderCalendar(date) {
    DOM.calDays.innerHTML = '';
    const year = date.getFullYear();
    const month = date.getMonth();
    
    const monthNames = ["Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec", "Lipiec", "Sierpień", "Wrzesień", "Październik", "Listopad", "Grudzień"];
    DOM.monthYear.textContent = `${monthNames[month]} ${year}`;
    
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    
    const emptySlots = firstDay === 0 ? 6 : firstDay - 1;
    
    for (let i = 0; i < emptySlots; i++) {
        DOM.calDays.appendChild(document.createElement('div'));
    }
    
    const today = new Date();
    today.setHours(0,0,0,0);
    
    for (let day = 1; day <= daysInMonth; day++) {
        const cellDate = new Date(year, month, day);
        const dayOfWeek = cellDate.getDay();
        const cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.textContent = day;
        
        if (dayOfWeek === 0 || dayOfWeek === 6) {
            cell.classList.add('weekend', 'disabled');
        } else if (cellDate < today || cellDate > maxDate) {
            cell.classList.add('disabled');
        } else {
            cell.addEventListener('click', () => selectDate(cellDate, cell));
        }
        
        if (state.date && cellDate.getTime() === state.date.getTime()) cell.classList.add('selected');
        
        DOM.calDays.appendChild(cell);
    }
}

async function selectDate(dateObj, cellElement) {
    document.querySelectorAll('.cal-day').forEach(c => c.classList.remove('selected'));
    cellElement.classList.add('selected');
    
    state.date = dateObj;
    state.dayOfWeek = dateObj.getDay() - 1; 
    
    DOM.dateBadge.textContent = dateObj.toLocaleDateString('pl-PL');
    
    DOM.lessonsContainer.style.display = 'none';
    DOM.lessonsPlaceholder.style.display = 'block';
    
    await loadActiveTeachers();
}

async function loadActiveTeachers() {
    DOM.teachersPanel.style.display = 'block';
    DOM.teachersList.innerHTML = '<div style="color:#8b949e; text-align:center;">Ładowanie...</div>';
    
    try {
        const res = await fetch(`${API_BASE}/active_teachers/${state.dayOfWeek}`);
        let teachers = await res.json();

        DOM.teachersList.innerHTML = '';
        if (teachers.length === 0) {
            DOM.teachersList.innerHTML = '<div style="color:#8b949e;">Brak lekcji w tym dniu.</div>';
            return;
        }
        
        teachers.sort((a, b) => {
          return a.second_name.localeCompare(b.second_name);
        });

        teachers.forEach(t => {
            const pill = document.createElement('div');
            pill.className = 'teacher-pill';
            pill.innerHTML = `<span>${t.second_name} ${t.first_name}</span> <strong>${t.initials}</strong>`;
            pill.addEventListener('click', () => {
                document.querySelectorAll('.teacher-pill').forEach(p => p.classList.remove('active'));
                pill.classList.add('active');
                state.teacherId = t.id;
                loadLessons();
            });
            DOM.teachersList.appendChild(pill);
        });
    } catch (e) {
        DOM.teachersList.innerHTML = '<div style="color:#da3633;">Błąd serwera.</div>';
    }
}

function getObjName(arr, id, fallback) {
    const obj = arr.find(x => x.id === id);
    return obj ? (obj.short_name || obj.name || obj.initials) : fallback;
}

function getObjFullName(arr, id, fallback) {
    const obj = arr.find(x => x.id === id);
    return obj ? (obj.name || obj.initials) : fallback;
}

async function loadLessons() {
    DOM.lessonsPlaceholder.style.display = 'none';
    DOM.lessonsContainer.style.display = 'flex';
    DOM.lessonsContainer.innerHTML = '<div class="placeholder-text">Ładowanie lekcji...</div>';
    
    const isoDate = new Date(state.date.getTime() - (state.date.getTimezoneOffset() * 60000)).toISOString().split('T')[0] + 'T00:00:00';

    try {
        const res = await fetch(`${API_BASE}/daily_lessons/${state.teacherId}/${state.dayOfWeek}?date=${isoDate}`);
        const lessons = await res.json();
        
        DOM.lessonsContainer.innerHTML = '';
        if(lessons.length === 0) return DOM.lessonsContainer.innerHTML = '<div class="placeholder-text">Brak lekcji.</div>';
        
        lessons.forEach(l => {
            const groupName = getObjName(globals.groups, l.group_id, 'Grupa');
            const origSub = getObjName(globals.subjects, l.original_subject_id, 'Przedmiot');
            const origSubFull = getObjFullName(globals.subjects, l.original_subject_id, 'Przedmiot');
            const origRoom = getObjName(globals.rooms, l.original_room_id, 'Sala');
            
            const isSubbed = l.sub_id !== null;
            const isCancelled = isSubbed && l.sub_lesson_name === 'Odwołane';
            
            let currentStatus = '';
            if (isCancelled) currentStatus = '';
            else if (isSubbed) {
                const newT = globals.teachers.find(x=>x.id===l.sub_teacher_id);
                const tName = newT ? newT.initials : '';
                const newR = getObjName(globals.rooms, l.sub_room_id, origRoom);
                currentStatus = `<div class="sub-badge">Zastępstwo: ${l.sub_lesson_name || origSub} | ${tName} | Sala ${newR}</div>`;
            }

            const card = document.createElement('div');
            card.className = `lesson-card ${isSubbed ? 'is-subbed' : ''} ${isCancelled ? 'is-canceled' : ''}`;
            
            const teacherOptions = globals.teachers
                .filter(t => t.id !== l.original_teacher_id) 
                .map(t => 
                    `<option value="${t.id}">${t.second_name} ${t.first_name}</option>`
                ).join('');

            const roomOptions = globals.rooms.map(r => 
                `<option value="${r.id}" ${r.id === l.original_room_id ? 'selected':''}>${r.short_name}</option>`
            ).join('');
            
            const subjectOptions = globals.subjects
                .filter(s => s.id !== l.original_subject_id) 
                .map(s => `<option value="${s.id}">${s.name}</option>`)
                .join('');

            card.innerHTML = `
                <div class="lesson-header">
                    <div class="lesson-info">
                        <div class="lesson-num">${l.lesson_number}</div>
                        <div class="lesson-details">
                            <h4>Grupa: ${groupName}</h4>
                            <p>Planowo: ${origSub} | Sala ${origRoom}</p>
                            ${currentStatus}
                        </div>
                    </div>
                    <div>
                        ${isSubbed 
                            ? `<button class="btn btn-warning" onclick="revertSub(${l.timetable_id})">Cofnij zmianę</button>` 
                            : ``
                        }
                    </div>
                </div>
                
                ${!isSubbed ? `
                <div class="lesson-editor">
                    <div class="editor-header">
                        <span class="editor-title">Zarządzaj tą lekcją</span>
                        <button class="btn btn-danger" onclick="cancelLesson(${l.timetable_id}, ${l.original_teacher_id})">Odwołaj Lekcję</button>
                    </div>
                    <div class="editor-form">
                        <div class="form-group">
                            <label>Nauczyciel</label>
                            <select id="new-t-${l.timetable_id}" class="form-control">
                                ${teacherOptions}
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Sala</label>
                            <select id="new-r-${l.timetable_id}" class="form-control">
                                ${roomOptions}
                            </select>
                        </div>
                        <div class="form-group editor-full">
                            <label>Przedmiot</label>
                            <select id="new-s-${l.timetable_id}" class="form-control">
                                    <option value="">${origSubFull}</option>
                                ${subjectOptions}
                            </select>
                        </div>
                        <button class="btn btn-primary editor-full" onclick="saveSub(${l.timetable_id}, ${l.original_subject_id})">Zapisz Zmiany</button>
                    </div>
                </div>
                ` : ''}
            `;
            DOM.lessonsContainer.appendChild(card);
        });
    } catch (e) {
        DOM.lessonsContainer.innerHTML = '<div class="placeholder-text" style="color:#da3633;">Błąd wczytywania.</div>';
    }
}

function getIsoDate() {
    return new Date(state.date.getTime() - (state.date.getTimezoneOffset() * 60000)).toISOString().split('T')[0] + 'T00:00:00';
}

async function cancelLesson(lessonId, teacherId) {
    // if (!confirm('Czy na pewno chcesz odwołać tę lekcję?')) return;
    await sendSaveRequest({
        date: getIsoDate(), 
        lesson_id: lessonId, 
        lesson_name: "Odwołane",
        teacher_id: teacherId, 
        room_id: null
    });
}

async function saveSub(lessonId, originalSubjectId) {
    const tId = parseInt(document.getElementById(`new-t-${lessonId}`).value);
    const rId = parseInt(document.getElementById(`new-r-${lessonId}`).value);
    const sSelect = document.getElementById(`new-s-${lessonId}`);

    let sName;
    if (sSelect.value === '') {
        const origSubject = globals.subjects.find(s => s.id === originalSubjectId);
        sName = origSubject ? origSubject.short_name : null;
    } else {
        const subjectObj = globals.subjects.find(s => s.id === parseInt(sSelect.value));
        sName = subjectObj ? subjectObj.short_name : null;
    }
    
    let payload = { 
        date: getIsoDate(), 
        lesson_id: lessonId,
        teacher_id: tId,
        room_id: rId,
        lesson_name: sName
    };

    await sendSaveRequest(payload);
}

async function sendSaveRequest(payload) {
    try {
        const res = await fetch(`${API_BASE}/save`, {
            method: 'POST', 
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if(res.ok) loadLessons();
        else alert("Błąd zapisu.");
    } catch(e) { alert("Błąd połączenia."); }
}

async function revertSub(lessonId) {
        // if (!confirm('Czy na pewno chcesz cofnąć zmiany dla tej lekcji?')) return;
    try {
        const res = await fetch(`${API_BASE}/delete/${lessonId}?date=${getIsoDate()}`, { method: 'DELETE' });
        if(res.ok) loadLessons();
    } catch(e) { alert("Błąd połączenia."); }
}

document.addEventListener('DOMContentLoaded', init);

// --- CSV Import Modal ---

const csvModal = document.getElementById('csv-modal');
const csvDropzone = document.getElementById('csv-dropzone');
const csvFileInput = document.getElementById('csv-file-input');
const csvStatus = document.getElementById('csv-status');
const csvImportBtn = document.getElementById('csv-import-btn');

csvImportBtn.addEventListener('click', () => {
    csvStatus.style.display = 'none';
    csvStatus.className = 'csv-status';
    csvModal.style.display = 'flex';
});

csvImportBtn.addEventListener('dragover', (e) => {
    e.preventDefault();
    csvImportBtn.classList.add('drag-over');
});

csvImportBtn.addEventListener('dragleave', () => {
    csvImportBtn.classList.remove('drag-over');
});

csvImportBtn.addEventListener('drop', (e) => {
    e.preventDefault();
    csvImportBtn.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) uploadCsvFile(file);
});

document.getElementById('csv-modal-close').addEventListener('click', closeCsvModal);

csvModal.addEventListener('click', (e) => {
    if (e.target === csvModal) closeCsvModal();
});

function closeCsvModal() {
    csvModal.style.display = 'none';
}

document.getElementById('csv-browse-btn').addEventListener('click', (e) => {
    e.stopPropagation();
    csvFileInput.click();
});

csvDropzone.addEventListener('click', () => csvFileInput.click());

csvFileInput.addEventListener('change', () => {
    if (csvFileInput.files.length > 0) uploadCsvFile(csvFileInput.files[0]);
});

csvDropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    csvDropzone.classList.add('drag-over');
});

csvDropzone.addEventListener('dragleave', () => {
    csvDropzone.classList.remove('drag-over');
});

csvDropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    csvDropzone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) uploadCsvFile(file);
});

async function uploadCsvFile(file) {
    if (!file.name.endsWith('.csv')) {
        showCsvStatus('error', 'Błąd: wybierz plik w formacie .csv');
        return;
    }

    showCsvStatus('loading', 'Importowanie...');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch('/api/substitutions/import_csv', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (res.ok && data.status === 'success') {
            showCsvStatus('success', 'Zastępstwa zaimportowane pomyślnie!');
            csvFileInput.value = '';
        } else {
            showCsvStatus('error', `Błąd: ${data.message || 'Nieznany błąd'}`);
        }
    } catch (e) {
        showCsvStatus('error', 'Błąd połączenia z serwerem.');
    }
}

function showCsvStatus(type, message) {
    csvStatus.className = `csv-status ${type}`;
    csvStatus.textContent = message;
    csvStatus.style.display = 'block';
}