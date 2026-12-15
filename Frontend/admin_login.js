const ADMIN_TOKEN_KEY = 'sahl_admin_token';

async function copyAdminPassword() {
    const passwordInput = document.getElementById('admin-password');
    const status = document.getElementById('copy-admin-password-status');
    const copyButton = document.getElementById('copy-admin-password');
    const password = passwordInput.value;

    if (!password) {
        status.textContent = 'Enter a password before copying.';
        status.className = 'text-[11px] text-amber-700 mt-1';
        status.classList.remove('hidden');
        passwordInput.focus();
        return;
    }

    try {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(password);
        } else {
            passwordInput.removeAttribute('readonly');
            passwordInput.select();
            if (!document.execCommand('copy')) throw new Error('Copy failed');
            window.getSelection()?.removeAllRanges();
        }
        status.textContent = 'Password copied.';
        status.className = 'text-[11px] text-emerald-700 mt-1';
        status.classList.remove('hidden');
        copyButton.textContent = 'Copied';
        window.setTimeout(() => {
            copyButton.textContent = 'Copy Password';
        }, 1500);
    } catch (err) {
        status.textContent = 'Could not copy the password.';
        status.className = 'text-[11px] text-rose-700 mt-1';
        status.classList.remove('hidden');
    }
}

document.getElementById('admin-login-form').addEventListener('submit', async event => {
    event.preventDefault();
    const button = document.getElementById('admin-login-button');
    const error = document.getElementById('admin-login-error');
    error.classList.add('hidden');
    button.disabled = true;
    button.textContent = 'Logging in...';

    const body = {
        username: document.getElementById('admin-username').value.trim(),
        password: document.getElementById('admin-password').value,
    };

    try {
        const response = await fetch('/api/admin/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(body),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok || !data.token) {
            error.textContent = data.message || 'Invalid administrator credentials.';
            error.classList.remove('hidden');
            return;
        }
        localStorage.setItem(ADMIN_TOKEN_KEY, data.token);
        window.location.href = '/admin/dashboard';
    } catch (err) {
        error.textContent = 'Unable to reach the server.';
        error.classList.remove('hidden');
    } finally {
        button.disabled = false;
        button.textContent = 'Login';
    }
});
