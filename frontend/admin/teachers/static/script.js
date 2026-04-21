const API_BASE = '/api/teachers';

const listContainer = document.getElementById('teachers-list');
const modal = document.getElementById('add-modal');
const modalTitle = document.getElementById('modal-title');
const form = document.getElementById('add-form');
const openModalBtn = document.getElementById('open-modal-btn');
const closeModalBtn = document.getElementById('close-modal-btn');
const submitBtn = document.getElementById('submit-btn');

let allTeachers = [];
let editingId = null;

async function fetchTeachers() {
    try {
        const response = await fetch(`${API_BASE}/get_all`);
        if (!response.ok) throw new Error('Odpowiedź sieciowa nie była poprawna');

        let teachers = await response.json();
        allTeachers = teachers;
        renderTeachers(teachers);
    } catch (error) {
        console.error('Błąd pobierania nauczycieli:', error);
        listContainer.innerHTML = `<div class="loading-text" style="color: #ef4444;">Nie udało się załadować danych. Czy API działa?</div>`;
    }
}

function renderTeachers(teachers) {
    listContainer.innerHTML = '';

    if (teachers.length === 0) {
        listContainer.innerHTML = `<div class="loading-text">Nie znaleziono nauczycieli.</div>`;
        return;
    }

    teachers.forEach((teacher, index) => {
        const card = document.createElement('div');
        card.className = 'teacher-card';
        card.style.animationDelay = `${(index * 0.05).toFixed(2)}s`;

        card.innerHTML = `
            <div class="teacher-info">
                <span class="icon">👤</span>
                <span class="text">${teacher.first_name} ${teacher.second_name} <span class="initials">${teacher.initials}</span></span>
            </div>
            <div class="card-actions">
                <button class="btn btn-secondary" onclick="openEditModal(${teacher.id})">Edytuj</button>
                <button class="btn btn-danger" onclick="deleteTeacher(${teacher.id})">Usuń</button>
            </div>
        `;

        listContainer.appendChild(card);
    });
}

async function handleAddSubmit(e) {
    e.preventDefault();
    submitBtn.disabled = true;
    submitBtn.innerText = 'Zapisywanie...';

    const payload = {
        first_name: document.getElementById('first_name').value.trim(),
        second_name: document.getElementById('second_name').value.trim(),
        initials: document.getElementById('initials').value.trim()
    };

    try {
        let response;
        if (editingId !== null) {
            response = await fetch(`${API_BASE}/update/${editingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        } else {
            response = await fetch(`${API_BASE}/add`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        }

        if (response.ok) {
            closeModal();
            await fetchTeachers();
        } else {
            alert(editingId !== null ? 'Błąd podczas aktualizacji nauczyciela' : 'Błąd podczas dodawania nauczyciela');
        }
    } catch (error) {
        console.error('Błąd:', error);
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerText = 'Zapisz';
    }
}

async function deleteTeacher(id) {
    if (id === undefined) {
        alert("ID nauczyciela jest niezdefiniowane.");
        return;
    }
    if (!confirm('Czy na pewno chcesz usunąć tego nauczyciela?')) return;

    try {
        const response = await fetch(`${API_BASE}/delete/${id}`, { method: 'DELETE' });
        if (response.ok) {
            await fetchTeachers();
        } else {
            alert('Nie udało się usunąć nauczyciela.');
        }
    } catch (error) {
        console.error('Błąd:', error);
    }
}

function openEditModal(id) {
    const teacher = allTeachers.find(t => t.id === id);
    if (!teacher) return;

    editingId = id;
    document.getElementById('first_name').value = teacher.first_name;
    document.getElementById('second_name').value = teacher.second_name;
    document.getElementById('initials').value = teacher.initials;
    modalTitle.textContent = 'Edytuj Nauczyciela';
    modal.classList.add('active');
    document.getElementById('first_name').focus();
}

function openModal() {
    editingId = null;
    form.reset();
    modalTitle.textContent = 'Dodaj Nowego Nauczyciela';
    modal.classList.add('active');
    document.getElementById('first_name').focus();
}

function closeModal() {
    modal.classList.remove('active');
    form.reset();
    editingId = null;
    modalTitle.textContent = 'Dodaj Nowego Nauczyciela';
}

openModalBtn.addEventListener('click', openModal);
closeModalBtn.addEventListener('click', closeModal);
form.addEventListener('submit', handleAddSubmit);

modal.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
});

document.addEventListener('DOMContentLoaded', fetchTeachers);