const API_URL = '/api/public/interclass_matches/get_all';
const API_SUGGEST = '/api/public/interclass_matches/suggest_match';
const API_CLASSES = '/api/public/classes/get_all';

const DAY_NAMES = ['Niedziela', 'Poniedziałek', 'Wtorek', 'Środa', 'Czwartek', 'Piątek', 'Sobota'];
const MONTH_NAMES = [
    'stycznia','lutego','marca','kwietnia','maja','czerwca',
    'lipca','sierpnia','września','października','listopada','grudnia'
];

function formatTime(dateStr) {
    const d = new Date(dateStr);
    return `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
}

function dateKey(dateStr) {
    const d = new Date(dateStr);
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
}

function formatDateHeader(dateStr) {
    const d = new Date(dateStr);
    return `${DAY_NAMES[d.getDay()]}, ${d.getDate()} ${MONTH_NAMES[d.getMonth()]} ${d.getFullYear()}`;
}

function sortClasses(a, b) {
    return a.localeCompare(b, 'pl', { numeric: true, sensitivity: 'base' });
}

async function init() {
    const container = document.getElementById('matches-container');
    const emptyState = document.getElementById('empty-state');

    let matches;
    try {
        matches = await fetch(API_URL).then(r => r.json());
    } catch {
        container.innerHTML = '<p class="error-text">Błąd ładowania danych.</p>';
        return;
    }

    if (!matches.length) {
        emptyState.style.display = 'block';
        return;
    }

    const grouped = {};
    for (const m of matches) {
        const key = dateKey(m.date);
        if (!grouped[key]) grouped[key] = [];
        grouped[key].push(m);
    }

    const sortedDays = Object.keys(grouped).sort();

    for (const day of sortedDays) {
        const dayMatches = grouped[day].sort((a, b) => new Date(a.date) - new Date(b.date));

        const section = document.createElement('div');
        section.className = 'day-section';

        const header = document.createElement('div');
        header.className = 'day-header';
        header.textContent = formatDateHeader(dayMatches[0].date);
        section.appendChild(header);

        const table = document.createElement('div');
        table.className = 'matches-table';

        const thead = document.createElement('div');
        thead.className = 'matches-row matches-head';
        thead.innerHTML = `<span>Czas</span><span>Klasy</span><span>Typ</span>`;
        table.appendChild(thead);

        for (const m of dayMatches) {
            const classes = [m.class_one, m.class_two].sort(sortClasses);
            const row = document.createElement('div');
            row.className = 'matches-row';
            row.innerHTML = `
                <span class="col-time">${formatTime(m.date)}</span>
                <span class="col-classes">${classes[0]} <span class="vs">vs</span> ${classes[1]}</span>
                <span class="col-type">${m.type}</span>
            `;
            table.appendChild(row);
        }

        section.appendChild(table);
        container.appendChild(section);
    }
}

async function loadClasses() {
    try {
        const classes = await fetch(API_CLASSES).then(r => r.json());
        const options = classes.map(c => `<option value="${c.name}">${c.name}</option>`).join('');
        document.getElementById('s-class1').innerHTML = options;
        document.getElementById('s-class2').innerHTML = options;
    } catch {}
}

function openSuggestModal() {
    const overlay = document.getElementById('suggest-overlay');
    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
    hideFeedback();
}

function closeSuggestModal() {
    document.getElementById('suggest-overlay').classList.remove('active');
    document.body.style.overflow = '';
}

function handleOverlayClick(e) {
    if (e.target === document.getElementById('suggest-overlay')) closeSuggestModal();
}

function showFeedback(msg, type) {
    const el = document.getElementById('suggest-feedback');
    el.textContent = msg;
    el.className = `suggest-feedback ${type}`;
    el.style.display = 'block';
}

function hideFeedback() {
    const el = document.getElementById('suggest-feedback');
    el.style.display = 'none';
    el.className = 'suggest-feedback';
}

function parseTime(input) {
    const cleaned = input.trim().replace('.', ':');
    const parts = cleaned.split(':');
    if (parts.length !== 2) return null;
    const h = parseInt(parts[0], 10);
    const m = parseInt(parts[1], 10);
    if (isNaN(h) || isNaN(m) || h < 0 || h > 23 || m < 0 || m > 59) return null;
    return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

document.addEventListener('DOMContentLoaded', () => {
    init();
    loadClasses();

    document.getElementById('suggest-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        hideFeedback();

        const dateVal = document.getElementById('s-date').value;
        const timeVal = parseTime(document.getElementById('s-time').value);
        const typeVal = document.getElementById('s-type').value.trim();
        const class1 = document.getElementById('s-class1').value;
        const class2 = document.getElementById('s-class2').value;

        if (!timeVal) {
            showFeedback('Nieprawidłowy format godziny. Użyj np. 08:55', 'error');
            return;
        }
        if (class1 === class2) {
            showFeedback('Obie klasy muszą być różne.', 'error');
            return;
        }

        const submitBtn = document.getElementById('suggest-submit');
        submitBtn.disabled = true;
        submitBtn.textContent = 'Wysyłanie…';

        try {
            const res = await fetch(API_SUGGEST, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    date: `${dateVal}T${timeVal}:00`,
                    type: typeVal,
                    class_one: class1,
                    class_two: class2,
                }),
            });

            if (res.ok) {
                showFeedback('Zgłoszenie wysłane! Czeka na zatwierdzenie przez administratora.', 'success');
                document.getElementById('suggest-form').reset();
                setTimeout(closeSuggestModal, 100);
            } else {
                const responseData = await res.json().catch(() => ({}));
                
                const serverMessage = responseData.message || responseData.detail || '';
            
                if (res.status === 429) {
                    showFeedback('Przekroczono limit zgłoszeń. Spróbuj później.', 'error');
                } else if (res.status === 400) {
                    showFeedback(`Nieprawidłowe dane. ${serverMessage}`, 'error');
                } else if (res.status === 422) {
                    showFeedback(`Błąd walidacji: ${serverMessage}`, 'error');
                } else {
                    showFeedback(serverMessage || 'Błąd wysyłania zgłoszenia.', 'error');
                }
            }
        } catch {
            showFeedback('Błąd połączenia. Spróbuj ponownie.', 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Wyślij zgłoszenie';
        }
    });
});