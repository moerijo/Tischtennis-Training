/**
 * Alpine.js component for the login/registration page.
 *
 * Registered inside alpine:init because Alpine's CDN bundle starts
 * scanning the DOM synchronously as soon as its own (deferred) script
 * runs — a sibling script tag placed after it, even with defer, can
 * still execute too late for Alpine.data() to take effect.
 */
document.addEventListener('alpine:init', () => {
    Alpine.data('authPage', () => ({
        mode: 'login',
        name: '',
        email: '',
        password: '',
        isLoading: false,
        errorMessage: '',

        toggleMode() {
            this.mode = this.mode === 'login' ? 'register' : 'login';
            this.errorMessage = '';
        },

        async submit() {
            this.errorMessage = '';
            this.isLoading = true;

            const endpoint = this.mode === 'login' ? '/api/auth/login' : '/api/auth/register';
            const body = this.mode === 'login'
                ? { email: this.email, password: this.password }
                : { email: this.email, password: this.password, name: this.name };

            try {
                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(body)
                });
                const data = await response.json();

                if (!response.ok) {
                    this.errorMessage = data.error || 'Etwas ist schiefgelaufen.';
                    return;
                }

                if (this.mode === 'login') {
                    TTAuth.setToken(data.access_token);
                    window.location.href = '/dashboard';
                } else {
                    this.mode = 'login';
                    this.errorMessage = '';
                    this.password = '';
                }
            } catch (e) {
                this.errorMessage = 'Verbindung zum Server fehlgeschlagen.';
            } finally {
                this.isLoading = false;
            }
        }
    }));
});
