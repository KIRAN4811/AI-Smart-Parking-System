/**
 * Admin Authentication Controller
 * Handles frontend login submission, FastAPI /api/v1/auth/login authentication,
 * token storage in localStorage, error notifications, and dashboard redirection.
 */

document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('admin-login-form') || document.getElementById('login-form');
    if (!loginForm) return;

    const errorContainer = document.getElementById('login-error-message');
    const submitBtn = document.getElementById('btn-login-submit') || loginForm.querySelector('button[type="submit"]');

    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Clear previous error messages
        if (errorContainer) {
            errorContainer.style.display = 'none';
            errorContainer.textContent = '';
        }

        const usernameInput = document.getElementById('username');
        const passwordInput = document.getElementById('password');

        const username = usernameInput ? usernameInput.value.trim() : '';
        const password = passwordInput ? passwordInput.value : '';

        if (!username || !password) {
            showError("Please enter both username and password.");
            return;
        }

        // Set Loading State
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = 'Signing In...';
        }

        try {
            // Attempt primary API v1 endpoint with fallback
            let response;
            try {
                response = await fetch('/api/v1/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });
            } catch (networkErr) {
                // Fallback attempt
                response = await fetch('/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });
            }

            const data = await response.json();

            if (response.ok && data.access_token) {
                // Successful Authentication: Store Token & Redirect
                localStorage.setItem('admin_token', data.access_token);
                if (data.token_type) {
                    localStorage.setItem('admin_token_type', data.token_type);
                }
                
                // Redirect to Admin Dashboard
                window.location.href = '/admin/dashboard';
            } else {
                // Authentication Error Response (HTTP 401 / 400)
                const errorMsg = data.message || data.detail || 'Invalid username or password. Please try again.';
                showError(errorMsg);
            }
        } catch (err) {
            console.error('Authentication request failed:', err);
            showError('Unable to connect to authentication server. Please try again.');
        } finally {
            // Restore Submit Button
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = 'Sign In';
            }
        }
    });

    function showError(message) {
        if (errorContainer) {
            errorContainer.textContent = message;
            errorContainer.style.display = 'block';
        } else {
            alert(message);
        }
    }
});
