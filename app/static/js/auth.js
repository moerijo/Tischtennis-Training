/**
 * Shared authentication helpers: token storage, page guard, and a fetch
 * wrapper that attaches the Authorization header to same-origin requests
 * and logs the trainer out on an expired/invalid session.
 */
(function () {
    const TOKEN_KEY = 'tt_access_token';

    function getToken() {
        return localStorage.getItem(TOKEN_KEY);
    }

    function setToken(token) {
        localStorage.setItem(TOKEN_KEY, token);
    }

    function clearToken() {
        localStorage.removeItem(TOKEN_KEY);
    }

    function guardPage() {
        if (!getToken()) {
            window.location.href = '/login';
        }
    }

    function logout() {
        clearToken();
        window.location.href = '/login';
    }

    const originalFetch = window.fetch.bind(window);

    window.fetch = async function (input, init) {
        const url = typeof input === 'string' ? input : input.url;
        const isSameOrigin = url.startsWith('/') || url.startsWith(window.location.origin);
        const isAuthEndpoint = url.startsWith('/api/auth/');
        const token = getToken();

        let finalInit = init;
        if (token && isSameOrigin) {
            finalInit = Object.assign({}, init);
            finalInit.headers = Object.assign(
                {},
                init && init.headers,
                { Authorization: `Bearer ${token}` }
            );
        }

        const response = await originalFetch(input, finalInit);

        if (response.status === 401 && isSameOrigin && !isAuthEndpoint) {
            clearToken();
            window.location.href = '/login';
        }

        return response;
    };

    window.TTAuth = { getToken, setToken, clearToken, guardPage, logout };
})();
