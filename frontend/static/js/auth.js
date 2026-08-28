async function loginUser(payload) {
    return apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

async function registerUser(payload) {
    return apiRequest("/auth/register", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

async function fetchRoles() {
    return apiRequest("/auth/roles", {
        method: "GET"
    });
}

async function forgotPassword(payload) {
    return apiRequest("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

async function resetPassword(payload) {
    return apiRequest("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

function saveToken(token) {
    localStorage.setItem("access_token", token);
}

function getToken() {
    return localStorage.getItem("access_token");
}

// Expose a global logout helper so any part of the UI can call it.
function logout() {
    try {
        localStorage.removeItem("access_token");
        localStorage.removeItem("token");
    } catch (e) {
        console.warn('logout: could not clear localStorage', e);
    }
    // Always navigate to the landing page and force a full reload
    // Use replace so user can't navigate back to an authenticated page
    try {
        window.location.replace("/");
    } catch (e) {
        // Fallback to simple href assignment
        window.location.href = "/";
    }
}

// Ensure the function is globally available on the window object
window.logout = logout;