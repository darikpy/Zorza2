const API_BASE = '/api/public/documents';

const DOM = {
    viewGroups: document.getElementById('view-groups'),
    viewDocuments: document.getElementById('view-documents'),
    groupsContainer: document.getElementById('groups-container'),
    documentsContainer: document.getElementById('documents-container'),
    dynamicHeader: document.getElementById('dynamic-header'),
    loadingOverlay: document.getElementById('loading-overlay')
};

async function init() {
    window.addEventListener('popstate', handleRoute);
    await handleRoute();
}

async function handleRoute() {
    const params = new URLSearchParams(window.location.search);
    const categoryId = params.get('category');

    if (categoryId) {
        await loadCategoryView(categoryId);
    } else {
        await loadGroupsView();
    }
}

function updateURL(categoryId) {
    const newUrl = categoryId ? `?category=${categoryId}` : window.location.pathname;
    window.history.pushState({ categoryId }, '', newUrl);
    handleRoute();
}

function goBack() {
    updateURL(null);
}

function showLoading() {
    DOM.loadingOverlay.classList.add('active');
}

function hideLoading() {
    DOM.loadingOverlay.classList.remove('active');
}

function formatDate(isoString) {
    if (!isoString) return 'Brak danych';
    const date = new Date(isoString);
    return date.toLocaleDateString('pl-PL', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function setHeader(title, subtitle) {
    DOM.dynamicHeader.querySelector('.page-title').textContent = title;
    DOM.dynamicHeader.querySelector('.page-subtitle').textContent = subtitle;
}

async function loadGroupsView(loading = false) {
    if (loading) {showLoading();}
    DOM.viewDocuments.classList.remove('active');
    
    try {
        const res = await fetch(`${API_BASE}/groups/get_all`);
        if (!res.ok) throw new Error('Network response was not ok');
        const data = await res.json();
        
        DOM.groupsContainer.innerHTML = '';
        
        data.groups.forEach(group => {
            const card = document.createElement('a');
            card.className = 'group-card';
            card.href = `javascript:void(0)`;
            card.onclick = () => updateURL(group.id);
            
            card.innerHTML = `
                <div class="group-icon">📂</div>
                <div class="group-info">
                    <h3>${group.name}</h3>
                    <p>Zobacz dokumenty</p>
                </div>
            `;
            DOM.groupsContainer.appendChild(card);
        });

        setHeader('Dokumenty', 'Wybierz kategorię, aby przeglądać pliki');
        DOM.viewGroups.classList.add('active');
        
    } catch (error) {
        DOM.groupsContainer.innerHTML = '<div class="empty-state">Nie udało się załadować kategorii.</div>';
    } finally {
        if (loading) {hideLoading();}
    }
}

async function loadCategoryView(categoryId, loading = false) {
    if (loading) {showLoading();}
    DOM.viewGroups.classList.remove('active');
    
    try {
        const [groupRes, docsRes] = await Promise.all([
            fetch(`${API_BASE}/groups/get_by_id?group_id=${categoryId}`),
            fetch(`${API_BASE}/get_by_group?group_id=${categoryId}`)
        ]);

        if (!groupRes.ok || !docsRes.ok) throw new Error('Network response was not ok');

        const groupData = await groupRes.json();
        const docsData = await docsRes.json();
        
        setHeader(groupData.group.name, 'Lista dokumentów w tej kategorii');
        DOM.documentsContainer.innerHTML = '';

        if (docsData.length === 0) {
            DOM.documentsContainer.innerHTML = '<div class="empty-state">Brak dokumentów w tej kategorii.</div>';
        } else {
            docsData.forEach(doc => {
                const row = document.createElement('a');
                row.className = 'doc-row';
                row.href = doc.file_path;
                row.target = '_blank';
                
                row.innerHTML = `
                    <div class="col-name doc-name">
                        <span class="doc-icon">📄</span>
                        ${doc.name}
                    </div>
                    <div class="col-date doc-date">
                        ${formatDate(doc.updated_at)}
                    </div>
                    <div class="col-action doc-action">
                        <span class="btn-download">Otwórz</span>
                    </div>
                `;
                DOM.documentsContainer.appendChild(row);
            });
        }

        DOM.viewDocuments.classList.add('active');
    } catch (error) {
        DOM.documentsContainer.innerHTML = '<div class="empty-state">Nie udało się załadować dokumentów.</div>';
    } finally {
        if (loading) {hideLoading();}
    }
}

document.addEventListener('DOMContentLoaded', init);