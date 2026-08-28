let ALL_ANIMALS = [];
let ALL_BREEDS = [];
let DELETE_TARGET_ID = null;

document.addEventListener("DOMContentLoaded", () => {
    // Bail out to /auth/login immediately if there's no token — this is what
    // stops the "GET /animals 401 Unauthorized" noise: we never fire the
    // request without credentials in the first place.
    if (!requireAuth()) return;

    initAnimalsUI();
    loadBreeds();
    loadAnimals();

    const searchInput = document.getElementById("animalSearchInput");
    if (searchInput) searchInput.addEventListener("input", applyFilters);
});

/* ============================================================
   UI wiring (menu, profile dropdown, modal backdrop clicks)
============================================================ */
function initAnimalsUI() {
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

    // Modal backdrop clicks (defensive: only attach if element exists)
    const animalOverlay = document.getElementById("animalModalOverlay");
    if (animalOverlay) {
        animalOverlay.addEventListener("click", (e) => { if (e.target.id === "animalModalOverlay") closeAnimalModal(); });
    }
    const deleteOverlay = document.getElementById("deleteModalOverlay");
    if (deleteOverlay) {
        deleteOverlay.addEventListener("click", (e) => { if (e.target.id === "deleteModalOverlay") closeDeleteModal(); });
    }

    // Wire modal open/close buttons and actions
    const openAddBtn = document.getElementById("openAddAnimal");
    if (openAddBtn) openAddBtn.addEventListener("click", (e) => { e.preventDefault(); openAnimalModal(); });

    const closeAnimalBtn = document.getElementById("closeAnimalModal");
    if (closeAnimalBtn) closeAnimalBtn.addEventListener("click", closeAnimalModal);

    const cancelAnimalBtn = document.getElementById("cancelAnimalBtn");
    if (cancelAnimalBtn) cancelAnimalBtn.addEventListener("click", closeAnimalModal);

    const closeDeleteBtn = document.getElementById("closeDeleteModal");
    if (closeDeleteBtn) closeDeleteBtn.addEventListener("click", closeDeleteModal);

    const confirmDeleteBtn = document.getElementById("confirmDeleteBtn");
    if (confirmDeleteBtn) confirmDeleteBtn.addEventListener("click", async (e) => { e.preventDefault(); await confirmDeleteAnimal(); });

    // Filter change handlers
    const filterCat = document.getElementById("filterCategory");
    if (filterCat) filterCat.addEventListener("change", applyFilters);
    const filterStatus = document.getElementById("filterStatus");
    if (filterStatus) filterStatus.addEventListener("change", applyFilters);

    loadMiniProfile();
}

async function loadMiniProfile() {
    const userId = getCurrentUserId();
    if (!userId) return;
    try {
        // call get_user_summary endpoint to get user + animals summary
        const summary = await apiRequest(`/auth/user/${userId}?include_tags=false`, { method: "GET" });
        const user = summary.user || {};
        const firstName = (user.name || "Farmer").split(" ")[0];
        document.getElementById("dashUserName").textContent = firstName;
        document.getElementById("dashUserRole").textContent = capitalize((user.role_name || "").replace(/_/g, " "));
        document.getElementById("dashAvatarInitial").textContent = firstName.charAt(0).toUpperCase();
    } catch (err) {
        console.warn("Could not load profile header", err);
    }
}

function getCurrentUserId() {
    const token = getToken();
    if (!token) return null;
    try {
        const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
        const raw = payload.sub ?? payload.user_id ?? payload.id ?? null;
        return raw !== null ? parseInt(raw, 10) : null;
    } catch {
        return null;
    }
}

function capitalize(str) {
    return (str || "").replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ============================================================
   LOAD — GET /animals , GET /animal-breeds
============================================================ */
async function loadAnimals() {
    const loadingEl = document.getElementById("animalsLoading");
    const errorEl = document.getElementById("animalsError");
    const panelEl = document.getElementById("animalsPanelWrap");

    loadingEl.style.display = "block";
    errorEl.style.display = "none";
    panelEl.style.display = "none";

    try {
        ALL_ANIMALS = await apiRequest("/animals", { method: "GET" });
        populateCategoryFilter();
        renderAnimalsTable(ALL_ANIMALS);

        loadingEl.style.display = "none";
        panelEl.style.display = "block";
    } catch (err) {
        loadingEl.style.display = "none";
        // requireAuth + api.js's global 401 handler already redirects on
        // expired sessions, so anything reaching here is a real error.
        errorEl.textContent = err.message || "Could not load animals. Please try again.";
        errorEl.style.display = "block";
    }
}

async function loadBreeds() {
    try {
        ALL_BREEDS = await apiRequest("/animal-breeds", { method: "GET" });

        // Populate the filterCategory select (template uses id `filterCategory`)
        const categorySelect = document.getElementById("filterCategory");
        if (categorySelect) {
            categorySelect.innerHTML = '<option value="">All Categories</option>';
            const categories = [...new Set(ALL_BREEDS.map((b) => b.animal_category).filter(Boolean))];
            categories.forEach((c) => {
                const opt = document.createElement("option");
                opt.value = c;
                opt.textContent = c;
                categorySelect.appendChild(opt);
            });
        }
    } catch (err) {
        console.warn("Could not load breeds", err);
    }
}

function populateCategoryFilter() {
    const select = document.getElementById("filterCategory");
    const current = select.value;
    const categories = [...new Set(ALL_ANIMALS.map((a) => a.breed?.animal_category).filter(Boolean))];

    select.innerHTML = '<option value="">All Categories</option>';
    categories.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        select.appendChild(opt);
    });
    select.value = current;
}

/* ============================================================
   FILTER + RENDER
============================================================ */
function applyFilters() {
    const search = document.getElementById("animalSearchInput").value.trim().toLowerCase();
    const category = document.getElementById("filterCategory").value;
    const status = document.getElementById("filterStatus").value;

    const filtered = ALL_ANIMALS.filter((a) => {
        const matchesSearch = !search || (a.tag_number || "").toLowerCase().includes(search);
        const matchesCategory = !category || a.breed?.animal_category === category;
        const matchesStatus = !status || a.status === status;
        return matchesSearch && matchesCategory && matchesStatus;
    });

    renderAnimalsTable(filtered);
}

function renderAnimalsTable(animals) {
    const body = document.getElementById("animalsTableBody");
    const emptyEl = document.getElementById("animalsEmpty");
    const countEl = document.getElementById("animalCount");

    countEl.textContent = `${animals.length} animal${animals.length === 1 ? "" : "s"}`;
    body.innerHTML = "";

    if (animals.length === 0) {
        emptyEl.style.display = "block";
        return;
    }
    emptyEl.style.display = "none";

    animals.forEach((animal) => {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>#${String(animal.animal_id).padStart(3, "0")}</td>
            <td>${escapeHtml(animal.tag_number)}</td>
            <td>${escapeHtml(animal.breed?.animal_category || "—")}</td>
            <td>${escapeHtml(animal.breed?.breed_name || "—")}</td>
            <td>${animal.age_months != null ? animal.age_months + " mo" : "—"}</td>
            <td>
                <button class="an-status-toggle" title="Click to toggle status"
                    onclick="toggleAnimalStatus(${animal.animal_id}, '${animal.status}')">
                    ${statusPill(animal.status)}
                </button>
            </td>
            <td>${formatDate(animal.created_at)}</td>
            <td>
                <div class="an-row-actions">
                    <button class="an-icon-btn" title="Edit" onclick='openAnimalModal(${JSON.stringify(animal).replace(/'/g, "&apos;")})'>✎</button>
                    <button class="an-icon-btn an-danger" title="Delete" onclick="openDeleteModal(${animal.animal_id}, '${escapeHtml(animal.tag_number)}')">🗑</button>
                </div>
            </td>
        `;
        body.appendChild(row);
    });
}

function statusPill(status) {
    const s = (status || "healthy").toLowerCase();
    const map = {
        healthy: { cls: "healthy", icon: "●", label: "Healthy" },
        sick: { cls: "sick", icon: "●", label: "Sick" },
    };
    const cfg = map[s] || map.healthy;
    return `<span class="dash-status-pill ${cfg.cls}">${cfg.icon} ${cfg.label}</span>`;
}

/* ============================================================
   CREATE / UPDATE — POST /animals , PUT /animals/{id}
============================================================ */
function openAnimalModal(animal = null) {
    const form = document.getElementById("animalForm");
    if (form) form.reset();
    clearFormAlert();

    const overlay = document.getElementById("animalModalOverlay");
    const idEl = document.getElementById("an_animal_id");
    if (idEl) idEl.value = "";
    const statusGroup = document.getElementById("an_status_group");
    if (statusGroup) statusGroup.style.display = "none";

    if (animal && animal.animal_id) {
        document.getElementById("animalModalTitle").textContent = "Edit Animal";
        document.getElementById("animalSubmitBtn").textContent = "Update Animal";

        document.getElementById("an_animal_id").value = animal.animal_id;
        document.getElementById("an_tag_number").value = animal.tag_number || "";
        document.getElementById("an_animal_category").value = animal.breed?.animal_category || "";
        document.getElementById("an_breed_name").value = animal.breed?.breed_name || "";
        document.getElementById("an_age_months").value = animal.age_months ?? "";
        // Note: status cannot be edited from the edit modal. Status is toggled
        // only via the status pill in the table (withdrawal/health flow).
    } else {
        document.getElementById("animalModalTitle").textContent = "Add Animal";
        document.getElementById("animalSubmitBtn").textContent = "Save Animal";
    }

    if (overlay) overlay.style.display = "grid";
}

function closeAnimalModal() {
    const overlay = document.getElementById("animalModalOverlay");
    if (overlay) overlay.style.display = "none";
}

async function handleAnimalSubmit(e) {
    e.preventDefault();
    clearFormAlert();

    const animalId = document.getElementById("an_animal_id").value;
    const ageRaw = document.getElementById("an_age_months").value;

    const payload = {
        tag_number: document.getElementById("an_tag_number").value.trim(),
        animal_category: document.getElementById("an_animal_category").value.trim(),
        breed_name: document.getElementById("an_breed_name").value.trim(),
        age_months: ageRaw === "" ? null : parseInt(ageRaw, 10),
    };

    const submitBtn = document.getElementById("animalSubmitBtn");
    submitBtn.disabled = true;
    submitBtn.textContent = animalId ? "Updating…" : "Saving…";

    try {
        if (animalId) {
            // PUT /animals/{id} — do not include `status` here. Status is
            // controlled only via the table toggle (PATCH /animals/{id}/status).
            await apiRequest(`/animals/${animalId}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
        } else {
            // POST /animals — AnimalCreate has no status field
            await apiRequest("/animals", {
                method: "POST",
                body: JSON.stringify(payload),
            });
        }

        closeAnimalModal();
        await loadAnimals();
        await loadBreeds();
    } catch (err) {
        showFormAlert(err.message || "Could not save animal. Please try again.");
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = animalId ? "Update Animal" : "Save Animal";
    }
}

/* ============================================================
   STATUS TOGGLE — PATCH /animals/{id}/status
============================================================ */
async function toggleAnimalStatus(animalId, currentStatus) {
    const next = currentStatus === "healthy" ? "sick" : "healthy";
    try {
        await apiRequest(`/animals/${animalId}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status: next }),
        });
        await loadAnimals();
    } catch (err) {
        alert(err.message || "Could not update status.");
    }
}

/* ============================================================
   DELETE — DELETE /animals/{id}
============================================================ */
function openDeleteModal(animalId, tagNumber) {
    DELETE_TARGET_ID = animalId;
    document.getElementById("deleteAnimalLabel").textContent = tagNumber || `Animal #${animalId}`;
    const overlay = document.getElementById("deleteModalOverlay");
    if (overlay) overlay.style.display = "grid";
}

function closeDeleteModal() {
    DELETE_TARGET_ID = null;
    const overlay = document.getElementById("deleteModalOverlay");
    if (overlay) overlay.style.display = "none";
}

async function confirmDeleteAnimal() {
    if (!DELETE_TARGET_ID) return;
    const btn = document.getElementById("confirmDeleteBtn");
    btn.disabled = true;
    btn.textContent = "Deleting…";

    try {
        await apiRequest(`/animals/${DELETE_TARGET_ID}`, { method: "DELETE" });
        closeDeleteModal();
        await loadAnimals();
    } catch (err) {
        alert(err.message || "Could not delete animal.");
    } finally {
        btn.disabled = false;
        btn.textContent = "Delete Animal";
    }
}

/* ============================================================
   Utils
============================================================ */
function showFormAlert(message) {
    const el = document.getElementById("animalFormAlert");
    el.textContent = message;
    el.className = "alert-msg alert-error";
    el.style.display = "block";
}

function clearFormAlert() {
    const el = document.getElementById("animalFormAlert");
    el.style.display = "none";
}

function formatDate(dateStr) {
    if (!dateStr) return "—";
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return "—";
    return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

function escapeHtml(str) {
    return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}
