const API = {
    groups: '/api/groups/get_all',
    teachers: '/api/teachers/get_all',
    rooms: '/api/rooms/get_all',
    subjects: '/api/subjects/get_all',
    schedule: '/api/timetable'
};

let data = { groups: [], teachers: [], rooms: [], subjects: [] };
let currentGroupId = null;

async function init() {
    const res = await Promise.all([
        fetch(API.groups).then(r => r.json()),
        fetch(API.teachers).then(r => r.json()),
        fetch(API.rooms).then(r => r.json()),
        fetch(API.subjects).then(r => r.json())
    ]);
    
    let [groups, teachers, rooms, subjects] = res;

    data.groups = groups;
    data.teachers = teachers;
    data.rooms = rooms;
    data.subjects = subjects;
    
    populateGroupSelect();
    generateGrid();
}

function populateGroupSelect() {
    const select = document.getElementById('group-select');
    
    select.innerHTML = '<option value="" disabled selected hidden>Wybierz grupę</option>';
    
    data.groups.forEach(g => {
        const opt = document.createElement('option');
        opt.value = g.id; 
        opt.textContent = g.name;
        select.appendChild(opt);
    });

    select.value = ""; 
    
    select.addEventListener('change', (e) => {
        currentGroupId = e.target.value;
        loadSchedule(currentGroupId);
    });
}

function generateGrid() {
    const body = document.getElementById('grid-body');
    body.innerHTML = ''; 
    for (let i = 0; i <= 10; i++) {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td style="text-align:center; font-weight:600; color:#94a3b8; font-size: 0.8rem;">${i}</td>
            <td class="time-col"></td> ${[0,1,2,3,4].map(day => `
                <td data-day="${day}" data-lesson="${i}">
                    <div class="cell-inner">
                        <select class="grid-select s-sub" onchange="onCellChange(${day}, ${i})">
                            <option value="" disabled selected hidden>Przedmiot</option>
                            <option value="clear" class="opt-none">Usuń</option>
                        </select>
                        <select class="grid-select s-tea" onchange="onCellChange(${day}, ${i})">
                            <option value="" disabled selected hidden>Nauczyciel</option>
                            <option value="clear" class="opt-none">Usuń</option>
                        </select>
                        <select class="grid-select s-roo" onchange="onCellChange(${day}, ${i})">
                            <option value="" disabled selected hidden>Sala</option>
                            <option value="clear" class="opt-none">Usuń</option>
                        </select>
                    </div>
                </td>
            `).join('')}
        `;
        body.appendChild(row);
    }
    fillSelects();
}

function fillSelects() {
    document.querySelectorAll('.s-sub').forEach(s => data.subjects.forEach(x => s.add(new Option(x.short_name, x.id))));
    document.querySelectorAll('.s-tea').forEach(s => data.teachers.forEach(x => s.add(new Option(x.first_name + " " + x.second_name, x.id))));
    document.querySelectorAll('.s-roo').forEach(s => data.rooms.forEach(x => s.add(new Option(x.short_name, x.id))));
}

function setStatus(text, className) {
    const ind = document.getElementById('status-indicator');
    ind.textContent = text;
    ind.className = 'status-indicator ' + className;
    if (className === 'saved') {
        setTimeout(() => { if(ind.textContent === text) ind.className = 'status-indicator'; }, 2000);
    }
}

async function loadSchedule(groupId) {
    const resp = await fetch(`${API.schedule}/group/${groupId}`);
    const lessons = await resp.json();
    
    document.querySelectorAll('.timetable-grid td[data-day]').forEach(td => {
        td.querySelectorAll('select').forEach(s => s.value = "");
        td.classList.remove('cell-saved', 'cell-conflict', 'cell-loaded');
    });

    lessons.forEach(l => {
        const cell = document.querySelector(`td[data-day="${l.day_of_week}"][data-lesson="${l.lesson_number}"]`);
        if (cell) {
            cell.querySelector('.s-sub').value = l.subject_id;
            cell.querySelector('.s-tea').value = l.teacher_id;
            cell.querySelector('.s-roo').value = l.room_id;
            cell.classList.add('cell-loaded');    
        }
    });
}

async function onCellChange(day, lesson, force = false) {
    if (!currentGroupId) return;

    const cell = document.querySelector(`td[data-day="${day}"][data-lesson="${lesson}"]`);
    const sSub = cell.querySelector('.s-sub');
    const sTea = cell.querySelector('.s-tea');
    const sRoo = cell.querySelector('.s-roo');

    const subVal = sSub.value;
    const teaVal = sTea.value;
    const rooVal = sRoo.value;

    if (subVal === 'clear' || teaVal === 'clear' || rooVal === 'clear') {
        setStatus("Deleting...", "saving");
        sSub.value = "";
        sTea.value = "";
        sRoo.value = "";

        try {
            await fetch(`${API.schedule}/clear/${day}/${lesson}/${currentGroupId}`, {method: 'DELETE'});
            cell.classList.remove('cell-saved', 'cell-conflict', 'cell-loaded');
            setStatus("Deleted", "saved");
        } catch (e) {
            setStatus("Error", "");
        }
        return;
    }

    if (subVal && teaVal && rooVal) {
        setStatus("Saving...", "saving");

        try {
            const resp = await fetch(`${API.schedule}/save`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    lesson_number: lesson,
                    day_of_week: day,
                    group_id: parseInt(currentGroupId),
                    subject_id: parseInt(subVal),
                    teacher_id: parseInt(teaVal),
                    room_id: parseInt(rooVal),
                    force: force
                })
            });

            if (resp.status === 409) {
                const err = await resp.json();
                alert("KONFLIKT: " + err.detail);
                cell.classList.add('cell-conflict');
                cell.classList.remove('cell-saved', 'cell-loaded');
                setStatus("Conflict", "");
                loadSchedule(currentGroupId); 
            } else if (resp.ok) {
                cell.classList.remove('cell-conflict', 'cell-saved', 'cell-loaded');
                void cell.offsetWidth; 
                cell.classList.add('cell-saved');
                setStatus("Saved", "saved");
            }
        } catch (e) {
            setStatus("Server error", "");
        }
    }
}

// --- XML Import ---

function setupXmlImport() {
    const btn = document.getElementById('import-xml-btn');
    const overlay = document.getElementById('xml-modal-overlay');
    const closeBtn = document.getElementById('xml-modal-close');
    const dropZone = document.getElementById('xml-drop-zone');
    const fileInput = document.getElementById('xml-file-input');
    const progress = document.getElementById('xml-progress');
    const progressText = document.getElementById('xml-progress-text');

    function openModal() { overlay.style.display = 'flex'; }
    function closeModal() {
        overlay.style.display = 'none';
        progress.style.display = 'none';
        dropZone.style.display = '';
        dropZone.classList.remove('dragging', 'xml-drop-success', 'xml-drop-error');
        fileInput.value = '';
    }

    btn.addEventListener('click', openModal);
    closeBtn.addEventListener('click', closeModal);
    overlay.addEventListener('click', e => { if (e.target === overlay) closeModal(); });

    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', e => {
        e.preventDefault();
        dropZone.classList.add('dragging');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragging'));
    dropZone.addEventListener('drop', e => {
        e.preventDefault();
        dropZone.classList.remove('dragging');
        const file = e.dataTransfer.files[0];
        if (file) uploadXml(file);
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files[0]) uploadXml(fileInput.files[0]);
    });

    async function uploadXml(file) {
        if (!file.name.toLowerCase().endsWith('.xml')) {
            showXmlResult(false, 'Only .xml files are accepted');
            return;
        }

        dropZone.style.display = 'none';
        progress.style.display = '';
        progressText.textContent = 'Uploading & parsing...';

        const formData = new FormData();
        formData.append('file', file);

        try {
            const resp = await fetch('/api/timetable/import-xml', {
                method: 'POST',
                body: formData
            });

            if (resp.ok) {
                showXmlResult(true, 'Import successful!');
                setStatus('XML Imported', 'saved');
                if (currentGroupId) loadSchedule(currentGroupId);
            } else {
                const err = await resp.json().catch(() => ({ detail: 'Unknown error' }));
                showXmlResult(false, err.detail || 'Import failed');
            }
        } catch (e) {
            showXmlResult(false, 'Connection error');
        }
    }

    function showXmlResult(success, message) {
        progress.style.display = 'none';
        dropZone.style.display = '';
        dropZone.classList.add(success ? 'xml-drop-success' : 'xml-drop-error');
        dropZone.querySelector('.xml-drop-text').textContent = message;
        dropZone.querySelector('.xml-drop-sub').textContent = success ? 'Click to close' : 'Click to try again';
        dropZone.querySelector('.xml-drop-icon').textContent = success ? '✅' : '❌';

        if (success) {
            setTimeout(closeModal, 2000);
        } else {
            dropZone.onclick = () => {
                dropZone.classList.remove('xml-drop-error');
                dropZone.querySelector('.xml-drop-icon').textContent = '📂';
                dropZone.querySelector('.xml-drop-text').textContent = 'Drag & drop XML file here';
                dropZone.querySelector('.xml-drop-sub').textContent = 'or click to browse';
                dropZone.onclick = () => fileInput.click();
                fileInput.click();
            };
        }
    }
}

init();
setupXmlImport();