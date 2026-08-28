document.addEventListener("DOMContentLoaded", () => {
    initDashboardUI();
    initAddAnimalModal();
    loadDashboard();
});

// Safe DOM helpers to avoid "Cannot set properties of null" errors
function el(id) { return document.getElementById(id); }
function setText(id, value) { const e = el(id); if (e) e.textContent = value; }
function setDisplay(id, value) { const e = el(id); if (e) e.style && (e.style.display = value); }

// Chart instance for trend visualization
let trendChart = null;

/* ============================================================
   UI wiring (menu toggle, profile dropdown)
============================================================ */
function initDashboardUI() {
    const menuBtn = document.getElementById("dashMenuBtn");
    const sidebar = document.querySelector(".dash-sidebar");
    if (menuBtn && sidebar) {
        menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
    }

    const profile = document.getElementById("dashProfile");
    const profileMenu = document.getElementById("dashProfileMenu");
    if (profile && profileMenu) {
        profile.addEventListener("click", (e) => {
            e.stopPropagation();
            profileMenu.classList.toggle("open");
        });
        document.addEventListener("click", () => profileMenu.classList.remove("open"));
    }
}

/* ============================================================
   Add Animal modal wiring
============================================================ */
function initAddAnimalModal() {
    const openBtn = document.getElementById('openAddAnimal');
    const modal = document.getElementById('addAnimalModal');
    const closeBtn = document.getElementById('closeAddAnimal');
    const cancelBtn = document.getElementById('cancelAddAnimal');
    const form = document.getElementById('addAnimalForm');
    const msg = document.getElementById('addAnimalMsg');

    function open() { if (modal) modal.style.display = 'grid'; }
    function close() { if (modal) modal.style.display = 'none'; if (msg) msg.style.display = 'none'; if (form) form.reset(); }

    if (openBtn) openBtn.addEventListener('click', (e) => { e.preventDefault(); open(); });
    if (closeBtn) closeBtn.addEventListener('click', close);
    if (cancelBtn) cancelBtn.addEventListener('click', close);

    if (form) {
        form.addEventListener('submit', async (ev) => {
            ev.preventDefault();
            if (msg) msg.style.display = 'none';
        const data = Object.fromEntries(new FormData(form));
        // sanitize/convert
        if (data.age_months === '') delete data.age_months;
        else if (data.age_months) data.age_months = parseInt(data.age_months, 10);

            try {
            const created = await apiRequest('/animals', { method: 'POST', body: JSON.stringify(data) });
            if (msg) { msg.textContent = 'Created ✓'; msg.style.display = 'block'; }
            // refresh dashboard
            close();
            // slight delay to let DB commit
            setTimeout(() => loadDashboard(), 300);
        } catch (err) {
            if (msg) { msg.textContent = err.message || 'Could not create animal'; msg.style.display = 'block'; }
        }
    });
    }
}

/* ============================================================
   Auth helpers — pull user_id out of the JWT payload
============================================================ */
function getCurrentUserId() {
    const token = getToken();
    if (!token) return null;

    try {
        // Backend issues tokens via create_access_token(subject=str(user.user_id)),
        // so the id always lives in the standard JWT "sub" claim.
        const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
        const raw = payload.sub ?? payload.user_id ?? payload.id ?? null;
        return raw !== null ? parseInt(raw, 10) : null;
    } catch (err) {
        console.warn("Could not decode token payload", err);
        return null;
    }
}

/* ============================================================
   Main dashboard loader
============================================================ */
async function loadDashboard() {
    const loadingEl = document.getElementById("dashLoading");
    const errorEl = document.getElementById("dashError");
    const contentEl = document.getElementById("dashContent");

    const userId = getCurrentUserId();
    if (!userId) {
        window.location.href = "/auth/login";
        return;
    }

    try {
        // 1) User + their animals in a single call
        const summary = await apiRequest(`/auth/user/${userId}?include_tags=false`, { method: "GET" });
        const user = summary.user || {};
        const animals = summary.animals || [];

        renderUserHeader(user);

        // 2) Per-animal detail (treatments / withdrawal / safety) fetched in parallel
        const details = await Promise.all(
            animals.map(async (animal) => {
                const [treatments, withdrawal, safety] = await Promise.all([
                    apiRequest(`/animals/${animal.animal_id}/treatments`, { method: "GET" }).catch(() => []),
                    apiRequest(`/animals/${animal.animal_id}/withdrawal-status`, { method: "GET" }).catch(() => null),
                    apiRequest(`/lab-tests/animals/${animal.animal_id}/safety-status`, { method: "GET" }).catch(() => null),
                ]);
                return { animal, treatments, withdrawal, safety };
            })
        );

        renderKPIs(details);
        renderAnimalOverview(details);
        renderSafetyOverview(details);
        renderRecentTreatments(details);
        renderWithdrawalAlerts(details);
        renderTrendChart(details);

        loadingEl.style.display = "none";
        contentEl.style.display = "block";
    } catch (err) {
        console.error("Dashboard load failed", err);
        if (loadingEl && loadingEl.style) loadingEl.style.display = "none";
        if (errorEl) { errorEl.textContent = err.message || "Could not load dashboard. Please try again."; errorEl.style.display = "block"; }
    }
}

/* ============================================================
   Header / greeting
============================================================ */
function renderUserHeader(user) {
    const name = user.name || "Farmer";
    const firstName = name.split(" ")[0];
    const role = (user.role_name || "farmer").replace(/_/g, " ");
    setText("dashGreeting", `${getGreeting()}, ${firstName} 👋`);
    setText("dashUserName", firstName);
    setText("dashUserRole", capitalize(role));
    const avatar = el("dashAvatarInitial"); if (avatar && firstName) avatar.textContent = firstName.charAt(0).toUpperCase();

    setText("dashMenuName", name);
    setText("dashMenuFarm", user.farm_name || capitalize(role));
    // Show vet dashboard link only to veterinarians
    try {
        if ((user.role_name || '').toLowerCase().includes('veterinarian')) {
            const vetLink = document.getElementById('vetDashboardLink'); if (vetLink) vetLink.style.display = 'block';
        }
    } catch (e) { /* ignore */ }
}

function getGreeting() {
    const hour = new Date().getHours();
    if (hour < 12) return "Good Morning";
    if (hour < 17) return "Good Afternoon";
    return "Good Evening";
}

function capitalize(str) {
    return (str || "").replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ============================================================
   KPI cards
============================================================ */
function renderKPIs(details) {
    const totalAnimals = details.length;

    const activeTreatments = details.reduce((sum, d) => {
        const active = (d.treatments || []).filter((t) => isTreatmentActive(t));
        return sum + active.length;
    }, 0);

    const withdrawalAlerts = details.filter(
        (d) => d.withdrawal && d.withdrawal.status && d.withdrawal.status.toLowerCase() === "active"
    ).length;

    const safetyAlerts = details.filter(
        (d) => d.safety && d.safety.status === "UNSAFE_RESIDUE"
    ).length;

    setText("kpiTotalAnimals", totalAnimals);
    setText("kpiActiveTreatments", activeTreatments);
    setText("kpiWithdrawalAlerts", withdrawalAlerts);
    setText("kpiSafetyAlerts", safetyAlerts);

    const badge = el("notifBadge");
    const totalAlerts = withdrawalAlerts + safetyAlerts;
    if (badge) {
        if (totalAlerts > 0) {
            badge.textContent = totalAlerts > 9 ? "9+" : totalAlerts;
            badge.style.display = "grid";
        } else {
            badge.style.display = "none";
        }
    }
}

function isTreatmentActive(treatment) {
    if (!treatment.withdrawal_end_date) return false;
    return new Date(treatment.withdrawal_end_date).getTime() > Date.now();
}

/* ============================================================
   Animal overview table
============================================================ */
function renderAnimalOverview(details) {
    const body = el("animalOverviewBody");
    const emptyEl = el("animalOverviewEmpty");
    const countEl = el("animalOverviewCount");

    if (countEl) countEl.textContent = `${details.length} Animal${details.length === 1 ? "" : "s"}`;
    if (body) body.innerHTML = "";

    if (details.length === 0) {
        if (emptyEl && emptyEl.style) emptyEl.style.display = "block";
        return;
    }
    if (emptyEl && emptyEl.style) emptyEl.style.display = "none";

    details.forEach(({ animal, safety }) => {
        const status = deriveAnimalStatus(animal, safety);
        const row = document.createElement("tr");
        row.style.cursor = "default";

        const idCell = `#${String(animal.animal_id).padStart(3, "0")}`;
        const animalName = escapeHtml(animal.tag_number || "—");
        const animalType = escapeHtml(animal.breed?.animal_category || "—");
        const ageDisplay = (animal.age_months !== undefined && animal.age_months !== null) ? `${animal.age_months} mo` : "—";
        const breedName = escapeHtml(animal.breed?.breed_name || "—");

        row.innerHTML = `
            <td>${idCell}</td>
            <td>${animalName}</td>
            <td>${animalType}</td>
            <td>${ageDisplay}</td>
            <td>${breedName}</td>
            <td>${statusPill(status)}</td>
        `;
        body.appendChild(row);
    });
}

function deriveAnimalStatus(animal, safety) {
    if (safety && safety.status === "UNSAFE_RESIDUE") return "unsafe";
    if (safety && safety.status === "WITHDRAWAL_ACTIVE") return "warning";
    if (animal.status) return animal.status.toLowerCase(); // backend: "healthy" | "sick"
    return "healthy";
}

function statusPill(status) {
    const map = {
        healthy: { cls: "healthy", icon: "●", label: "Healthy" },
        safe: { cls: "safe", icon: "●", label: "Safe" },
        warning: { cls: "warning", icon: "⚠", label: "Warning" },
        unsafe: { cls: "unsafe", icon: "●", label: "Unsafe" },
        sick: { cls: "sick", icon: "●", label: "Sick" },
    };
    const s = map[status] || { cls: "healthy", icon: "●", label: capitalize(status || "Healthy") };
    return `<span class="dash-status-pill ${s.cls}">${s.icon} ${s.label}</span>`;
}

/* ============================================================
   Safety overview
============================================================ */
// Maps SafetyStatusResponse.status (backend enum) -> UI bucket
const SAFETY_STATUS_MAP = {
    SAFE: "safe",
    NO_LAB_RESULT: "safe",          // no result yet = nothing to flag, treated as neutral/safe
    WITHDRAWAL_ACTIVE: "warning",
    UNSAFE_RESIDUE: "unsafe",
};

function renderSafetyOverview(details) {
    let safe = 0, warning = 0, unsafe = 0;
    const rows = [];

    details.forEach(({ animal, safety }) => {
        if (!safety || !safety.status) return;

        const bucket = SAFETY_STATUS_MAP[safety.status] || "safe";

        if (bucket === "safe") safe++;
        else if (bucket === "warning") warning++;
        else if (bucket === "unsafe") unsafe++;

        if (bucket !== "safe") {
            rows.push({ animal, kind: bucket, reason: safety.reason });
        }
    });

    setText("safetySafeCount", safe);
    setText("safetyWarningCount", warning);
    setText("safetyUnsafeCount", unsafe);

    const list = el("safetyDetailList"); if (list) list.innerHTML = "";

    if (rows.length === 0) {
        list.innerHTML = `<div class="dash-empty">No safety concerns right now. ✅</div>`;
        return;
    }

    rows.slice(0, 5).forEach(({ animal, kind, reason }) => {
        const row = document.createElement("div");
        row.className = "dash-safety-row";
        row.innerHTML = `
            <div>
                <strong>${escapeHtml(animal.tag_number || "Animal #" + animal.animal_id)}</strong>
                <small>${escapeHtml(reason || "Needs attention")}</small>
            </div>
            ${statusPill(kind)}
        `;
        list.appendChild(row);
    });
}

/* ============================================================
   Recent treatments
============================================================ */
function renderRecentTreatments(details) {
    const body = el("recentTreatmentsBody");
    const emptyEl = el("recentTreatmentsEmpty");
    if (body) body.innerHTML = "";

    const allTreatments = [];
    details.forEach(({ animal, treatments }) => {
        (treatments || []).forEach((t) => allTreatments.push({ animal, treatment: t }));
    });

    if (allTreatments.length === 0) {
        emptyEl.style.display = "block";
        return;
    }
    emptyEl.style.display = "none";

    allTreatments
        .sort((a, b) => new Date(b.treatment.treatment_date) - new Date(a.treatment.treatment_date))
        .slice(0, 6)
        .forEach(({ animal, treatment }) => {
            const active = isTreatmentActive(treatment);
            const row = document.createElement("tr");
            row.style.cursor = "default";

            row.innerHTML = `
                <td>${escapeHtml(animal.tag_number || "Animal #" + animal.animal_id)}</td>
                <td>${escapeHtml(treatment.medicine?.medicine_name || "—")}</td>
                <td>${formatDate(treatment.treatment_date)}</td>
                <td>${active ? statusPill("warning").replace("Warning", "Withdrawal") : statusPill("safe")}</td>
            `;
            body.appendChild(row);
        });
}

/* ============================================================
   Trend chart (line) — treatments per day for last 7 days
============================================================ */
function renderTrendChart(details) {
    if (typeof Chart === "undefined") return;
    const canvas = document.getElementById("dashboardTrendChart");
    if (!canvas) return;

    const allTreatments = [];
    details.forEach(({ treatments }) => {
        (treatments || []).forEach((t) => allTreatments.push(t));
    });

    const days = 7;
    const labels = [];
    const dateObjs = [];
    for (let i = days - 1; i >= 0; i--) {
        const d = new Date();
        d.setHours(0, 0, 0, 0);
        d.setDate(d.getDate() - i);
        labels.push(d.toLocaleDateString("en-IN", { day: "2-digit", month: "short" }));
        dateObjs.push(d);
    }

    const counts = new Array(days).fill(0);
    allTreatments.forEach((t) => {
        if (!t || !t.treatment_date) return;
        const td = new Date(t.treatment_date);
        if (isNaN(td.getTime())) return;
        td.setHours(0, 0, 0, 0);
        for (let i = 0; i < dateObjs.length; i++) {
            if (td.getTime() === dateObjs[i].getTime()) {
                counts[i]++;
                break;
            }
        }
    });

    if (trendChart) {
        try { trendChart.destroy(); } catch (e) { /* ignore */ }
    }

    const ctx = canvas.getContext("2d");
    trendChart = new Chart(ctx, {
        type: "line",
        data: {
            labels,
            datasets: [
                {
                    label: "Treatments",
                    data: counts,
                    borderColor: "#3b82f6",
                    backgroundColor: "rgba(59,130,246,0.15)",
                    fill: true,
                    tension: 0.2,
                    pointRadius: 3,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, precision: 0 } },
        },
    });
}

/* ============================================================
   Withdrawal alerts
============================================================ */
function renderWithdrawalAlerts(details) {
    const grid = el("withdrawalList");
    const emptyEl = el("withdrawalEmpty");
    if (grid) grid.innerHTML = "";

    const active = details.filter(
        (d) => d.withdrawal && d.withdrawal.status && d.withdrawal.status.toLowerCase() === "active"
    );

    if (active.length === 0) {
        emptyEl.style.display = "block";
        return;
    }
    emptyEl.style.display = "none";

    active.forEach(({ animal, withdrawal }) => {
        const card = document.createElement("div");
        card.className = "dash-withdrawal-card";
        const days = withdrawal.remaining_days !== undefined ? Math.max(0, Math.round(withdrawal.remaining_days)) : null;

        card.innerHTML = `
            <strong>${escapeHtml(animal.tag_number || "Animal #" + animal.animal_id)}</strong>
            <span>Milk & meat withdrawal ${days !== null ? `· ${days} day${days === 1 ? "" : "s"} left` : ""}</span>
            <time>Until ${formatDate(withdrawal.withdrawal_end_date)}</time>
        `;
        grid.appendChild(card);
    });
}

/* ============================================================
   Utils
============================================================ */
function formatDate(dateStr) {
    if (!dateStr) return "—";
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return "—";
    return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}