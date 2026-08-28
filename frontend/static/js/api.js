async function apiRequest(url, options = {}) {
    const token = localStorage.getItem("access_token");

    const headers = {
        "Content-Type": "application/json",
        ...options.headers
    };

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(url, {
        ...options,
        headers
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        // Global session-expiry handling: any protected endpoint returning 401
        // means the token is missing/expired/invalid — clear it and bounce to
        // login instead of leaving the page in a broken/half-loaded state.
        if (response.status === 401) {
            localStorage.removeItem("access_token");
            const onAuthPage = window.location.pathname.toLowerCase().startsWith("/auth/");
            if (!onAuthPage) {
                window.location.href = "/auth/login";
            }
        }

        const err = new Error(data.detail || "Something went wrong. Please try again.");
        err.status = response.status;
        throw err;
    }

    return data;
}

function isLoggedIn() {
    return !!localStorage.getItem("access_token");
}

// Call at the top of any page that requires auth (dashboard, animals, etc.)
// Redirects to login immediately if no token exists, so we never fire a
// protected request without credentials in the first place.
function requireAuth() {
    if (!isLoggedIn()) {
        window.location.href = "/auth/login";
        return false;
    }
    return true;
}