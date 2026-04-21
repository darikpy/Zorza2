const API_CLASSES = '/api/classes';
const API_GROUPS = '/api/groups';

const listContainer = document.getElementById('data-list');
const modal = document.getElementById('add-modal');
const form = document.getElementById('add-form');
const openModalBtn = document.getElementById('open-modal-btn');
const closeModalBtn = document.getElementById('close-modal-btn');
const submitBtn = document.getElementById('submit-btn');

let allGroups = []; 


async function fetchData() {
    try {
        const [classesRes, groupsRes] = await Promise.all([
            fetch(`${API_CLASSES}/get_all`),
            fetch(`${API_GROUPS}/get_all`)
        ]);

        if (!classesRes.ok || !groupsRes.ok) throw new Error('Błąd sieci');
        
        let classes = await classesRes.json();
        allGroups = await groupsRes.json();
        
        renderData(classes);
    } catch (error) {
        listContainer.innerHTML = `<div class="loading-text" style="color: #ef4444;">Błąd ładowania danych.</div>`;
    }
}

function renderData(classes) {
    listContainer.innerHTML = ''; 
    
    if (classes.length === 0) {
        listContainer.innerHTML = `<div class="loading-text">Nie znaleziono żadnych klas.</div>`;
        return;
    }

    classes.forEach((classObj, index) => {
        const card = document.createElement('div');
        card.className = 'teacher-card'; 
        card.style.animationDelay = `${(index * 0.05).toFixed(2)}s`; 
        card.dataset.id = classObj.id;
        
        
        const groupTagsHTML = allGroups.map(group => {
            const isActive = classObj.group_ids.includes(group.id);
            return `
                <div class="group-tag ${isActive ? 'active' : ''}" 
                     onclick="toggleGroup(event, ${classObj.id}, ${group.id}, this)">
                    <span class="checkmark">✓</span>
                    ${group.name}
                </div>
            `;
        }).join('');

        card.innerHTML = `
            <div class="card-header" onclick="toggleCard(this.parentElement)">
                <div class="teacher-info">
                    <span class="icon">🏫</span>
                    <span class="text">Klasa ${classObj.name}</span>
                </div>
                <button class="btn btn-danger" onclick="deleteData(event, ${classObj.id})">Usuń</button>
            </div>
            <div class="groups-wrapper">
                <div class="groups-content">
                    <div class="groups-list">
                        ${groupTagsHTML || '<span style="color: #6b7280; font-size: 0.9rem;">Brak dostępnych grup w bazie danych</span>'}
                    </div>
                </div>
            </div>
        `;
        listContainer.appendChild(card);
    });
}


function toggleCard(cardElement) {
    const isExpanded = cardElement.classList.contains('expanded');
    
    document.querySelectorAll('.teacher-card').forEach(c => c.classList.remove('expanded'));
    
    if (!isExpanded) {
        cardElement.classList.add('expanded');
    }
}


async function toggleGroup(event, classId, groupId, tagElement) {
    event.stopPropagation(); 
    
    
    tagElement.classList.toggle('active');

    try {
        const response = await fetch(`${API_CLASSES}/${classId}/toggle_group/${groupId}`, { 
            method: 'POST' 
        });
        
        if (!response.ok) {
            
            tagElement.classList.toggle('active');
            alert('Nie udało się zmienić statusu grupy');
        }
    } catch (error) {
        
        tagElement.classList.toggle('active');
        console.error('Error toggling group:', error);
    }
}

async function handleAddSubmit(e) {
    e.preventDefault();
    submitBtn.disabled = true;

    const payload = {
        name: document.getElementById('name').value.trim(),
        group_ids: []
    };

    try {
        const response = await fetch(`${API_CLASSES}/add`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (response.ok) {
            closeModal();
            await fetchData();
        }
    } finally {
        submitBtn.disabled = false;
    }
}

async function deleteData(event, id) {
    event.stopPropagation(); 
    if (!confirm('Czy na pewno chcesz usunąć tę klasę?')) return; 

    try {
        const response = await fetch(`${API_CLASSES}/delete/${id}`, { method: 'DELETE' });
        if (response.ok) await fetchData();
    } catch (error) {
        console.error('Error:', error);
    }
}

function openModal() {
    modal.classList.add('active');
    document.getElementById('name').focus();
}

function closeModal() {
    modal.classList.remove('active');
    form.reset();
}

openModalBtn.addEventListener('click', openModal);
closeModalBtn.addEventListener('click', closeModal);
form.addEventListener('submit', handleAddSubmit);
modal.addEventListener('click', (e) => { if (e.target === modal) closeModal(); });

document.addEventListener('DOMContentLoaded', fetchData);