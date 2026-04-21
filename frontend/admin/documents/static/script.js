const API_URL = '/api/documents';
const groupsContainer = document.getElementById('groups-container');
const loadingOverlay = document.getElementById('loading-overlay');

const modalAddGroup = document.getElementById('modal-add-group');
const formAddGroup = document.getElementById('form-add-group');
const inputGroupName = document.getElementById('input-group-name');

const modalDoc = document.getElementById('modal-doc');
const formDoc = document.getElementById('form-doc');
const inputDocId = document.getElementById('input-doc-id');
const inputDocGroupId = document.getElementById('input-doc-group-id');
const inputDocName = document.getElementById('input-doc-name');
const inputDocFile = document.getElementById('input-doc-file');
const docFileHelp = document.getElementById('doc-file-help');
const modalDocTitle = document.getElementById('modal-doc-title');

let currentOpenGroupId = null;

async function init() {
    setupEventListeners();
    await loadGroups();
}

function setupEventListeners() {
    document.getElementById('btn-add-group').addEventListener('click', () => {
        inputGroupName.value = '';
        openModal(modalAddGroup);
    });

    document.querySelectorAll('.close-modal').forEach(btn => {
        btn.addEventListener('click', (e) => {
            closeModal(e.target.closest('.modal-overlay'));
        });
    });

    formAddGroup.addEventListener('submit', async (e) => {
        e.preventDefault();
        await addGroup();
    });

    formDoc.addEventListener('submit', async (e) => {
        e.preventDefault();
        await saveDocument();
    });
    
    const docModalContent = modalDoc.querySelector('.modal-content');
    const dropArea = document.getElementById('drop-area');
    const filePreview = document.getElementById('file-name-preview');
    
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        modalDoc.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
        }, false);
    });
    
    ['dragenter', 'dragover'].forEach(eventName => {
        modalDoc.addEventListener(eventName, () => {
            docModalContent.classList.add('drag-active');
            dropArea.classList.add('drag-over');
        }, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        modalDoc.addEventListener(eventName, () => {
            docModalContent.classList.remove('drag-active');
            dropArea.classList.remove('drag-over');
        }, false);
    });
    
    modalDoc.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
    
        if (files.length > 0) {
            inputDocFile.files = files;
            updateFileLabel(files[0].name);
        }
    }, false);
    
    inputDocFile.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            updateFileLabel(e.target.files[0].name);
        }
    });
    
    function updateFileLabel(name) {
        filePreview.textContent = `Wybrany plik: ${name}`;
    }
}

function openModal(modal) {
    modal.classList.add('active');
}

function closeModal(modal) {
    modal.classList.remove('active');
}

function showLoading() {
    loadingOverlay.classList.add('active');
}

function hideLoading() {
    loadingOverlay.classList.remove('active');
}

async function loadGroups() {
    showLoading();
    try {
        const response = await fetch(`${API_URL}/groups/get_all`);
        const data = await response.json();
        renderGroups(data.groups);
    } catch (error) {
    } finally {
        hideLoading();
    }
}

function renderGroups(groups) {
    groupsContainer.innerHTML = '';
    groups.forEach(group => {
        const card = document.createElement('div');
        card.className = 'group-card';
        card.dataset.id = group.id;

        const isExpanded = currentOpenGroupId === group.id;
        if (isExpanded) card.classList.add('expanded');

        card.innerHTML = `
            <div class="group-header" onclick="toggleGroup(${group.id})">
                <span class="group-title">${group.name}</span>
                <div class="group-actions">
                    <button class="btn btn-danger btn-small" onclick="deleteGroup(event, ${group.id})">Usuń</button>
                </div>
            </div>
            <div class="group-body">
                <div class="docs-list-container">
                    <div class="docs-header-actions">
                        <button class="btn btn-primary btn-small" onclick="openAddDocModal(event, ${group.id})">Dodaj dokument</button>
                    </div>
                    <div class="docs-list" id="docs-list-${group.id}">
                        <div class="empty-state">Ładowanie...</div>
                    </div>
                </div>
            </div>
        `;
        groupsContainer.appendChild(card);

        if (isExpanded) {
            loadDocuments(group.id);
        }
    });
}

async function toggleGroup(groupId) {
    const card = document.querySelector(`.group-card[data-id="${groupId}"]`);
    
    if (card.classList.contains('expanded')) {
        card.classList.remove('expanded');
        currentOpenGroupId = null;
    } else {
        document.querySelectorAll('.group-card').forEach(c => c.classList.remove('expanded'));
        card.classList.add('expanded');
        currentOpenGroupId = groupId;
        await loadDocuments(groupId);
    }
}

async function addGroup() {
    const name = inputGroupName.value.trim();
    if (!name) return;

    try {
        const response = await fetch(`${API_URL}/groups/add`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name })
        });
        if (response.ok) {
            closeModal(modalAddGroup);
            await loadGroups();
        }
    } catch (error) {
    }
}

async function deleteGroup(event, groupId) {
    event.stopPropagation();
    if (!confirm('Czy na pewno chcesz usunąć tę grupę?')) return;

    try {
        const response = await fetch(`${API_URL}/groups/delete_by_id?group_id=${groupId}`, {
            method: 'DELETE'
        });
        if (response.ok) {
            if (currentOpenGroupId === groupId) currentOpenGroupId = null;
            await loadGroups();
        }
    } catch (error) {
    }
}

async function loadDocuments(groupId) {
    const listContainer = document.getElementById(`docs-list-${groupId}`);
    try {
        const response = await fetch(`${API_URL}/documents/get_by_group?group_id=${groupId}`);
        const docs = await response.json();
        
        listContainer.innerHTML = '';
        if (docs.length === 0) {
            listContainer.innerHTML = '<div class="empty-state">Brak dokumentów w tej grupie.</div>';
            return;
        }

        docs.forEach(doc => {
            const docEl = document.createElement('div');
            docEl.className = 'doc-item';
            docEl.innerHTML = `
                <a href="${doc.file_path}" target="_blank" class="doc-link">
                    📄 ${doc.name}
                </a>
                <div class="doc-actions">
                    <button class="btn btn-secondary btn-small" onclick="openEditDocModal(${doc.id}, '${doc.name}', ${doc.group_id})">Edytuj</button>
                    <button class="btn btn-danger btn-small" onclick="deleteDocument(${doc.id}, ${groupId})">Usuń</button>
                </div>
            `;
            listContainer.appendChild(docEl);
        });
    } catch (error) {
        listContainer.innerHTML = '<div class="empty-state">Błąd podczas ładowania dokumentów.</div>';
    }
}

function openAddDocModal(event, groupId) {
    event.stopPropagation();
    inputDocId.value = '';
    inputDocGroupId.value = groupId;
    inputDocName.value = '';
    inputDocFile.value = '';
    inputDocFile.required = true;
    docFileHelp.textContent = '';
    modalDocTitle.textContent = 'Dodaj dokument';
    openModal(modalDoc);
}

function openEditDocModal(docId, docName, groupId) {
    inputDocId.value = docId;
    inputDocGroupId.value = groupId;
    inputDocName.value = docName;
    inputDocFile.value = '';
    inputDocFile.required = false;
    docFileHelp.textContent = 'Pozostaw puste, aby zachować obecny plik.';
    modalDocTitle.textContent = 'Edytuj dokument';
    openModal(modalDoc);
}

async function saveDocument() {
    const docId = inputDocId.value;
    const groupId = inputDocGroupId.value;
    const name = inputDocName.value.trim();
    const file = inputDocFile.files[0];

    showLoading();
    try {
        if (!docId) {
            const formData = new FormData();
            formData.append('file', file);
            formData.append('description_str', JSON.stringify({ name: name, group_id: parseInt(groupId) }));

            const res = await fetch(`${API_URL}/documents/add`, {
                method: 'POST',
                body: formData
            });

            if (res.ok) {
                closeModal(modalDoc);
                await loadDocuments(groupId);
            }
        } else {
            if (file) {
                const formData = new FormData();
                formData.append('file', file);
                formData.append('description_str', JSON.stringify({ id: parseInt(docId), name: name }));

                const res = await fetch(`${API_URL}/documents/update`, {
                    method: 'PUT',
                    body: formData
                });

                if (res.ok) {
                    closeModal(modalDoc);
                    await loadDocuments(groupId);
                }
            } else {
                const res = await fetch(`${API_URL}/documents/update_info`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: parseInt(docId), name: name })
                });

                if (res.ok) {
                    closeModal(modalDoc);
                    await loadDocuments(groupId);
                }
            }
        }
    } catch (error) {
    } finally {
        hideLoading();
    }
}

async function deleteDocument(docId, groupId) {
    if (!confirm('Czy na pewno chcesz usunąć ten dokument?')) return;

    try {
        const response = await fetch(`${API_URL}/documents/delete?document_id=${docId}`, {
            method: 'DELETE'
        });
        if (response.ok) {
            await loadDocuments(groupId);
        }
    } catch (error) {
    }
}

document.addEventListener('DOMContentLoaded', init);