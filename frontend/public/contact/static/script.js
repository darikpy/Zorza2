const form = document.getElementById('contactForm');
const submitBtn = document.getElementById('submitBtn');
const statusMessage = document.getElementById('statusMessage');

function showStatus(type, text) {
    statusMessage.className = `status-message ${type} visible`;
    statusMessage.textContent = text;
}

function hideStatus() {
    statusMessage.className = 'status-message';
    statusMessage.textContent = '';
}

function setFieldError(fieldId, errorId, message) {
    const field = document.getElementById(fieldId);
    const error = document.getElementById(errorId);
    if (message) {
        field.classList.add('invalid');
        error.textContent = message;
    } else {
        field.classList.remove('invalid');
        error.textContent = '';
    }
}

function validateEmail(email) {
    return /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/.test(email);
}

function validate() {
    let valid = true;
    const email = document.getElementById('email').value.trim();
    const subject = document.getElementById('subject').value.trim();
    const message = document.getElementById('message').value.trim();

    if (!email) {
        setFieldError('email', 'emailError', 'Podaj adres e-mail.');
        valid = false;
    } else if (!validateEmail(email)) {
        setFieldError('email', 'emailError', 'Nieprawidłowy format adresu e-mail.');
        valid = false;
    } else {
        setFieldError('email', 'emailError', '');
    }

    if (!subject) {
        setFieldError('subject', 'subjectError', 'Podaj temat wiadomości.');
        valid = false;
    } else {
        setFieldError('subject', 'subjectError', '');
    }

    if (!message) {
        setFieldError('message', 'messageError', 'Treść wiadomości nie może być pusta.');
        valid = false;
    } else {
        setFieldError('message', 'messageError', '');
    }

    return valid;
}

['email', 'subject', 'message'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
        const errorId = id + 'Error';
        setFieldError(id, errorId, '');
        hideStatus();
    });
});

form.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideStatus();

    if (!validate()) return;

    const email = document.getElementById('email').value.trim();
    const subject = document.getElementById('subject').value.trim();
    const message = document.getElementById('message').value.trim();

    submitBtn.disabled = true;
    submitBtn.querySelector('.btn-text').textContent = 'Wysyłanie…';

    try {
        const res = await fetch('/api/public/contact/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, subject, message })
        });

        const data = await res.json();

        if (res.ok && data.status === 'success') {
            showStatus('success', 'Wiadomość została wysłana. Dziękujemy!');
            form.reset();
        } else if (res.status === 429) {
            showStatus('error', 'Przekroczono limit wiadomości. Spróbuj jutro.');
        } else {
            showStatus('error', data.message || 'Wystąpił błąd. Spróbuj ponownie.');
        }
    } catch {
        showStatus('error', 'Błąd sieci. Sprawdź połączenie i spróbuj ponownie.');
    } finally {
        submitBtn.disabled = false;
        submitBtn.querySelector('.btn-text').textContent = 'Wyślij wiadomość';
    }
});