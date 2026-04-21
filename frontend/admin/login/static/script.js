const form = document.getElementById('login-form');
const loginCard = document.getElementById('login-card');
const errorMessage = document.getElementById('error-message');
const submitBtn = document.getElementById('submit-btn');
const btnText = document.getElementById('btn-text');
const btnSpinner = document.getElementById('btn-spinner');

const LOGIN_API_URL = '/login';

const nextUrl = new URLSearchParams(window.location.search).get('next');

form.addEventListener('submit', async (e) => {
    e.preventDefault();

    errorMessage.classList.add('hidden');
    loginCard.classList.remove('error-shake');

    const loginValue = document.getElementById('login').value.trim();
    const passwordValue = document.getElementById('password').value.trim();

    setLoading(true);

    try {
        const response = await fetch(LOGIN_API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ login: loginValue, password: passwordValue })
        });

        if (response.ok) {
            const data = await response.json();
            const role = data.role;

            if (nextUrl && nextUrl.startsWith('/admin')) {
                window.location.href = nextUrl;
            } else if (role === 'teacher') {
                window.location.href = '/admin/teacher_menu';
            } else {
                window.location.href = '/admin';
            }
        } else {
            const errorData = await response.json();
            showError(errorData.detail || 'Nieprawidłowe dane logowania. Spróbuj ponownie.');
        }
    } catch (error) {
        console.error('Login error:', error);
        showError('Błędny login lub hasło.');
    } finally {
        setLoading(false);
    }
});

function setLoading(isLoading) {
    if (isLoading) {
        submitBtn.disabled = true;
        btnText.innerText = 'Logowanie...';
        btnSpinner.classList.remove('hidden');
    } else {
        submitBtn.disabled = false;
        btnText.innerText = 'Zaloguj się';
        btnSpinner.classList.add('hidden');
    }
}

function showError(message) {
    errorMessage.innerText = message;
    errorMessage.classList.remove('hidden');

    loginCard.classList.remove('error-shake');

    void loginCard.offsetWidth;
    loginCard.classList.add('error-shake');

    document.getElementById('password').value = '';
    document.getElementById('password').focus();
}