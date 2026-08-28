document.addEventListener("DOMContentLoaded", () => {
    handleHashChange();
    window.addEventListener("hashchange", handleHashChange);
    loadRolesDropdown();
    toggleFarmNameField(document.getElementById("reg_role_select")?.value || "");
});

function switchAuthForm(formName) {
    const validForms = ["login", "register", "forgot-password", "reset-password"];
    if (!validForms.includes(formName)) return;
    window.location.hash = formName;
}

function getActiveAuthForm() {
    const validForms = ["login", "register", "forgot-password", "reset-password"];
    const hash = window.location.hash.replace("#", "").trim();

    if (validForms.includes(hash)) {
        return hash;
    }

    const routeMap = {
        "/auth/login": "login",
        "/auth/register": "register",
        "/auth/forgot-password": "forgot-password",
        "/auth/reset-password": "reset-password",
    };

    return routeMap[window.location.pathname.toLowerCase()] || "login";
}

function handleHashChange() {
    const activeForm = getActiveAuthForm();

    document.querySelectorAll(".auth-card").forEach(el => el.classList.remove("active"));
    clearAlert();

    const targetEl = document.getElementById(`form-${activeForm}`);
    if (targetEl) {
        targetEl.classList.add("active");
    }

    if (activeForm === "reset-password") {
        const urlParams = new URLSearchParams(window.location.search);
        const token = urlParams.get("token");
        if (token) {
            const resetTokenInput = document.getElementById("reset_token_input");
            if (resetTokenInput) resetTokenInput.value = token;
        }
    }
}

function toggleFarmNameField(role) {
    const farmGroup = document.getElementById("farm_name_group");
    const farmInput = document.getElementById("reg_farm_name");
    if (!farmGroup || !farmInput) return;

    const shouldShow = !role || role.toLowerCase() === "farmer" || role.toLowerCase() === "dairy_farmer";
    farmGroup.style.display = shouldShow ? "block" : "none";

    if (!shouldShow) {
        farmInput.value = "";
    }
}

async function loadRolesDropdown() {
    const selectEl = document.getElementById("reg_role_select");
    if (!selectEl) return;

    try {
        const roles = await fetchRoles();
        selectEl.innerHTML = '<option value="">Select Role...</option>';

            roles.forEach(role => {
                const roleName = typeof role === "string"
                    ? role
                    : (role.role_name || role.name || "");

                if (!roleName) return;

                const normalizedRole = roleName.trim().toLowerCase();

                const opt = document.createElement("option");
                opt.value = normalizedRole;
                opt.textContent = roleName
                    .replace(/_/g, " ")
                    .replace(/\b\w/g, ch => ch.toUpperCase());

                selectEl.appendChild(opt);
            });
    } catch (err) {
        console.warn("Roles load failed, fallback roles added", err);
        selectEl.innerHTML = `
            <option value="farmer">Farmer</option>
            <option value="veterinarian">Veterinarian</option>
            <option value="lab_tech">Laboratory Technician</option>
        `;
    }
}

function showAlert(message, isSuccess = false) {
    const alertBox = document.getElementById("auth-alert");
    alertBox.textContent = message;
    alertBox.className = `alert-msg ${isSuccess ? 'alert-success' : 'alert-error'}`;
    alertBox.style.display = "block";
}

function clearAlert() {
    const alertBox = document.getElementById("auth-alert");
    alertBox.style.display = "none";
}

// FORM SUBMISSIONS HANDLERS
async function handleLoginSubmit(e) {
    e.preventDefault();
    clearAlert();
    try {
        const res = await loginUser({
            email: document.getElementById("login_email").value,
            password: document.getElementById("login_password").value
        });
        saveToken(res.access_token);
        showAlert("Login successful! Redirecting...", true);
        // Determine role and redirect accordingly
        try {
            const me = await apiRequest('/auth/me', { method: 'GET' });
            const role = (me.role_name || '').toLowerCase();
            if (role.includes('veterinarian')) {
                setTimeout(() => window.location.href = '/vet-dashboard', 800);
            } else if (role.includes('lab')) {
                // Lab roles redirect to the lab technician portal
                setTimeout(() => window.location.href = '/lab-technician', 800);
            } else {
                setTimeout(() => window.location.href = '/dashboard', 800);
            }
        } catch (err) {
            setTimeout(() => window.location.href = '/dashboard', 800);
        }
    } catch (err) {
        console.error('Login error:', err);
        const msg = err && err.message ? err.message : (err && typeof err === 'object' ? JSON.stringify(err) : String(err));
        showAlert(msg);
    }
}

async function handleRegisterSubmit(e) {
    e.preventDefault();
    clearAlert();
    // Client-side validation to avoid backend 400/422 errors
    const name = document.getElementById("reg_name").value.trim();
    const phone = document.getElementById("reg_phone").value.trim();
    const email = document.getElementById("reg_email").value.trim();
    const password = document.getElementById("reg_password").value;
    const role = document.getElementById("reg_role_select").value.trim().toLowerCase();
    const farm = document.getElementById("reg_farm_name").value.trim();

    if (!name || name.length < 2) {
        showAlert("Please enter your full name (at least 2 characters).");
        return;
    }

    if (!phone || phone.length < 10) {
        showAlert("Please enter a valid phone number (at least 10 digits).");
        return;
    }

    if (!email) {
        showAlert("Please enter a valid email address.");
        return;
    }

    if (!password || password.length < 8) {
        showAlert("Password must be at least 8 characters long.");
        return;
    }

    if (!role) {
        showAlert("Please select a role.");
        return;
    }

    try {
        await registerUser({
            name: name,
            phone_number: phone,
            email: email,
            password: password,
            role_name: role,
            farm_name: farm || null
        });
        showAlert("Registration successful! Please log in.", true);
        setTimeout(() => switchAuthForm("login"), 1500);
    } catch (err) {
        console.error('Register error:', err);
        const msg = err && err.message ? err.message : (err && typeof err === 'object' ? JSON.stringify(err) : String(err));
        showAlert(msg);
    }
}

async function handleForgotSubmit(e) {
    e.preventDefault();
    clearAlert();
    try {
        await forgotPassword({
            email: document.getElementById("forgot_email").value
        });
        showAlert("Reset link sent. Please check your email inbox.", true);
    } catch (err) {
        console.error('Forgot password error:', err);
        const msg = err && err.message ? err.message : (err && typeof err === 'object' ? JSON.stringify(err) : String(err));
        showAlert(msg);
    }
}

async function handleResetSubmit(e) {
    e.preventDefault();
    clearAlert();

    const pass = document.getElementById("reset_new_password").value;
    const confirm = document.getElementById("reset_confirm_password").value;
    const token = document.getElementById("reset_token_input").value;

    if (pass !== confirm) {
        showAlert("Passwords do not match!");
        return;
    }

    try {
        await resetPassword({ token: token, new_password: pass });
        showAlert("Password reset successfully! Please login with your new password.", true);
        setTimeout(() => switchAuthForm("login"), 1500);
    } catch (err) {
        console.error('Reset password error:', err);
        const msg = err && err.message ? err.message : (err && typeof err === 'object' ? JSON.stringify(err) : String(err));
        showAlert(msg);
    }
}