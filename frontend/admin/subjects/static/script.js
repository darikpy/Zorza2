const API_BASE = '/api/subjects';

const listContainer = document.getElementById('data-list');
const modal = document.getElementById('add-modal');
const modalTitle = document.getElementById('modal-title');
const form = document.getElementById('add-form');
const openModalBtn = document.getElementById('open-modal-btn');
const closeModalBtn = document.getElementById('close-modal-btn');
const submitBtn = document.getElementById('submit-btn');

let allItems = [];
let editingId = null;

async function fetchData() {
    try {
        const response = await fetch(`${API_BASE}/get_all`);
        if (!response.ok) throw new Error('Błąd sieci');

        let items = await response.json();
        allItems = items;
        renderData(items);
    } catch (error) {
        listContainer.innerHTML = `<div class="loading-text" style="color: #ef4444;">Błąd ładowania danych.</div>`;
    }
}

function renderData(items) {
    listContainer.innerHTML = '';

    if (items.length === 0) {
        listContainer.innerHTML = `<div class="loading-text">Nie znaleziono żadnych przedmiotów.</div>`;
        return;
    }

    items.forEach((item, index) => {
        const card = document.createElement('div');
        card.className = 'teacher-card';
        card.style.animationDelay = `${(index * 0.05).toFixed(2)}s`;

        card.innerHTML = `
            <div class="teacher-info">
                <span class="icon">📚</span>
                <span class="text">${item.name} <span class="initials">${item.short_name}</span></span>
            </div>
            <div class="card-actions">
                <button class="btn btn-secondary" onclick="openEditModal(${item.id})">Edytuj</button>
                <button class="btn btn-danger" onclick="deleteData(${item.id})">Usuń</button>
            </div>
        `;
        listContainer.appendChild(card);
    });
}

async function handleAddSubmit(e) {
    e.preventDefault();
    submitBtn.disabled = true;

    const nameValue = document.getElementById('name').value.trim();
    let shortNameValue = document.getElementById('short_name').value.trim();
    if (!shortNameValue) shortNameValue = nameValue;

    const payload = { name: nameValue, short_name: shortNameValue };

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
            await fetchData();
        }
    } catch (error) {
        console.error('Error:', error);
    } finally {
        submitBtn.disabled = false;
    }
}

async function deleteData(id) {
    if (!confirm('Czy na pewno chcesz usunąć ten przedmiot?')) return;

    try {
        const response = await fetch(`${API_BASE}/delete/${id}`, { method: 'DELETE' });
        if (response.ok) await fetchData();
    } catch (error) {
        console.error('Error:', error);
    }
}

function openEditModal(id) {
    const item = allItems.find(i => i.id === id);
    if (!item) return;

    editingId = id;
    document.getElementById('name').value = item.name;
    document.getElementById('short_name').value = item.short_name || '';
    modalTitle.textContent = 'Edytuj przedmiot';
    modal.classList.add('active');
    document.getElementById('name').focus();
}

function openModal() {
    editingId = null;
    form.reset();
    modalTitle.textContent = 'Dodaj nowy przedmiot';
    modal.classList.add('active');
    document.getElementById('name').focus();
}

function closeModal() {
    modal.classList.remove('active');
    form.reset();
    editingId = null;
    modalTitle.textContent = 'Dodaj nowy przedmiot';
}

openModalBtn.addEventListener('click', openModal);
closeModalBtn.addEventListener('click', closeModal);
form.addEventListener('submit', handleAddSubmit);
modal.addEventListener('click', (e) => { if (e.target === modal) closeModal(); });

document.addEventListener('DOMContentLoaded', fetchData);