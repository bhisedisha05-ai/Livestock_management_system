requireAuth();

const state = {
    animals: [],
    safetyCache: new Map(),
    testsCache: new Map()
};

function createEl(tag, cls = '') { const e = document.createElement(tag); if (cls) e.className = cls; return e; }

function formatDate(dateValue) {
    if (!dateValue) return '—';
    try { const dt = new Date(dateValue); if (Number.isNaN(dt.getTime())) return String(dateValue); return new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(dt); } catch (e) { return String(dateValue); }
}

function setLoadingState(containerId, message) {
    const c = document.getElementById(containerId);
    if (!c) return;
    c.innerHTML = `<p class="loading-state">${message}</p>`;
}

function setErrorState(containerId, message) {
    const c = document.getElementById(containerId);
    if (!c) return;
    c.innerHTML = `
        <div class="empty-state">
            <div class="empty-state-title">${message}</div>
            <button type="button" class="dash-btn dash-btn-primary retry-btn">Retry</button>
        </div>
    `;
    c.querySelector('.retry-btn')?.addEventListener('click', initPage);
}

async function fetchAnimals() {
    return apiRequest('/animals', { method: 'GET' });
}

async function fetchSafety(animalId) {
    if (state.safetyCache.has(animalId)) return state.safetyCache.get(animalId);
    try {
        const res = await apiRequest(`/lab-tests/animals/${animalId}/safety-status`, { method: 'GET' });
        state.safetyCache.set(animalId, res);
        return res;
    } catch (e) {
        console.error('safety load failed', e);
        state.safetyCache.set(animalId, null);
        return null;
    }
}

async function fetchLabTests(animalId) {
    if (state.testsCache.has(animalId)) return state.testsCache.get(animalId);
    try {
        const res = await apiRequest(`/lab-tests/animals/${animalId}/lab-tests`, { method: 'GET' });
        state.testsCache.set(animalId, res || []);
        return res || [];
    } catch (e) {
        console.error('lab tests load failed', e);
        state.testsCache.set(animalId, []);
        return [];
    }
}

function statusConfigFromSafety(safety) {
    if (!safety || !safety.status) return { cls: '', label: 'No result', desc: 'No lab test result available.' };
    switch (safety.status) {
        case 'SAFE':
            return { cls: 'safe', label: 'SAFE', desc: 'Residue level is within the allowed limit.' };
        case 'UNSAFE_RESIDUE':
            return { cls: 'unsafe', label: 'UNSAFE', desc: 'Residue level is above the allowed limit. Do not use animal products until cleared.' };
        case 'WITHDRAWAL_ACTIVE':
            return { cls: 'withdrawal', label: 'WITHDRAWAL', desc: 'Withdrawal period active. Do not use products.' };
        case 'NO_LAB_RESULT':
        default:
            return { cls: '', label: 'NO RESULT', desc: 'No lab test result available.' };
    }
}

function renderStatusPill(cfg) {
    const cls = `dash-status-pill ${cfg.cls}`.trim();
    return `<span class="${cls}">${cfg.label}</span>`;
}

function renderAnimals(animals) {
    const container = document.getElementById('lab-tests-container');
    if (!container) return;
    container.innerHTML = '';

    const intro = createEl('div', 'dash-welcome');
    intro.innerHTML = `
        <div>
            <h1>Lab Tests & Food Safety</h1>
            <p>Check your animals' latest residue test results and whether their milk, meat or eggs are safe for production.</p>
        </div>
    `;
    container.appendChild(intro);

    if (!Array.isArray(animals) || animals.length === 0) {
        const empty = createEl('div', 'empty-state');
        empty.innerHTML = `<div class="empty-state-title">You have no animals registered yet.</div>`;
        container.appendChild(empty);
        return;
    }

    const list = createEl('div', 'card-list');

    animals.forEach(async (animal) => {
        const card = createEl('div', 'treatment-card');
        card.style.cursor = 'pointer';

        const header = createEl('div', 'treatment-card-header');
        const left = createEl('div', 'treatment-card-title');
        left.textContent = `${animal.tag_number || 'Animal #' + animal.animal_id}`;
        const subtitle = createEl('div', 'treatment-card-subtitle');
        subtitle.textContent = `${animal.breed?.breed_name || animal.breed?.animal_category || ''}`;
        header.appendChild(left);
        header.appendChild(subtitle);
        card.appendChild(header);

        const body = createEl('div', 'treatment-card-body');

        const statusRow = createEl('div', 'treatment-row');
        const statusKey = createEl('div', 'treatment-key'); statusKey.textContent = 'Status';
        const statusValue = createEl('div', 'treatment-value'); statusValue.textContent = 'Checking...';
        statusRow.appendChild(statusKey); statusRow.appendChild(statusValue);
        body.appendChild(statusRow);

        const residueRow = createEl('div', 'treatment-row');
        const residueKey = createEl('div', 'treatment-key'); residueKey.textContent = 'Residue';
        const residueValue = createEl('div', 'treatment-value'); residueValue.textContent = '—';
        residueRow.appendChild(residueKey); residueRow.appendChild(residueValue);
        body.appendChild(residueRow);

        const mrlRow = createEl('div', 'treatment-row');
        const mrlKey = createEl('div', 'treatment-key'); mrlKey.textContent = 'Allowed MRL';
        const mrlValue = createEl('div', 'treatment-value'); mrlValue.textContent = '—';
        mrlRow.appendChild(mrlKey); mrlRow.appendChild(mrlValue);
        body.appendChild(mrlRow);

        const withdrawalRow = createEl('div', 'treatment-row');
        const withdrawalKey = createEl('div', 'treatment-key'); withdrawalKey.textContent = 'Withdrawal';
        const withdrawalValue = createEl('div', 'treatment-value'); withdrawalValue.textContent = '—';
        withdrawalRow.appendChild(withdrawalKey); withdrawalRow.appendChild(withdrawalValue);
        body.appendChild(withdrawalRow);

        const lastTestRow = createEl('div', 'treatment-row');
        const lastKey = createEl('div', 'treatment-key'); lastKey.textContent = 'Last tested';
        const lastValue = createEl('div', 'treatment-value'); lastValue.textContent = '—';
        lastTestRow.appendChild(lastKey); lastTestRow.appendChild(lastValue);
        body.appendChild(lastTestRow);

        card.appendChild(body);
        list.appendChild(card);

        // load safety and update UI
        const safety = await fetchSafety(animal.animal_id);
        const cfg = statusConfigFromSafety(safety || {});
        statusValue.innerHTML = renderStatusPill(cfg);
        residueValue.textContent = safety?.measured_residue_level ?? '—';
        mrlValue.textContent = safety?.applicable_mrl_limit ?? '—';
        lastValue.textContent = safety?.latest_test_date ? formatDate(safety.latest_test_date) : '—';
        if (safety?.withdrawal_active) {
            withdrawalValue.innerHTML = `<span class="dash-status-pill withdrawal">Withdrawal active</span>`;
            if (safety.withdrawal_end_date) {
                const detail = createEl('div', 'withdrawal-details');
                detail.textContent = `${formatDate(safety.withdrawal_end_date)}`;
                withdrawalValue.appendChild(detail);
            }
        } else {
            withdrawalValue.innerHTML = `<span class="dash-status-pill safe">No active withdrawal</span>`;
        }

        card.addEventListener('click', async () => {
            await showAnimalDetail(animal.animal_id);
            // scroll into view the detail container
            const d = document.getElementById('lab-test-detail'); if (d) d.scrollIntoView({ behavior: 'smooth' });
        });
    });

    container.appendChild(list);

    // add placeholder for details
    const detail = createEl('div', 'card-list');
    detail.id = 'lab-test-detail';
    container.appendChild(detail);
}

async function showAnimalDetail(animalId) {
    const container = document.getElementById('lab-test-detail');
    if (!container) return;
    container.innerHTML = '';
    setLoadingState('lab-test-detail', 'Loading animal test details...');

    try {
        const [safety, tests] = await Promise.all([fetchSafety(animalId), fetchLabTests(animalId)]);
        container.innerHTML = '';

        const summary = createEl('div', 'dash-safety-summary');
        const cfg = statusConfigFromSafety(safety || {});

        const left = createEl('div', 'dash-safety-stat');
        left.innerHTML = `<div class="dash-dot ${cfg.label === 'SAFE' ? 'dash-dot--safe' : cfg.label === 'UNSAFE' ? 'dash-dot--unsafe' : 'dash-dot--warning'}"></div><strong>${cfg.label}</strong><small>${cfg.desc}</small>`;
        summary.appendChild(left);

        const mid = createEl('div', 'dash-safety-stat');
        mid.innerHTML = `<strong>${safety?.measured_residue_level ?? '—'}</strong><small>Measured (mg/kg)</small>`;
        summary.appendChild(mid);

        const right = createEl('div', 'dash-safety-stat');
        right.innerHTML = `<strong>${safety?.applicable_mrl_limit ?? '—'}</strong><small>Allowed MRL (mg/kg)</small>`;
        summary.appendChild(right);

        container.appendChild(summary);

        const historyWrap = createEl('div');
        historyWrap.innerHTML = `<h3>Lab Test History</h3>`;
        if (!Array.isArray(tests) || tests.length === 0) {
            historyWrap.innerHTML += `<div class="empty-state"><div class="empty-state-title">No lab tests found for this animal.</div></div>`;
        } else {
            const table = createEl('table', 'dash-table');
            table.innerHTML = `<thead><tr><th>Date</th><th>Residue (mg/kg)</th><th>Result</th><th>Tested by</th></tr></thead>`;
            const tbody = createEl('tbody');
            tests.forEach((t) => {
                const tr = createEl('tr');
                tr.innerHTML = `
                    <td>${formatDate(t.test_date)}</td>
                    <td>${t.measured_residue_level}</td>
                    <td>${t.is_safe ? '<span class="dash-status-pill safe">Safe</span>' : '<span class="dash-status-pill unsafe">Unsafe</span>'}</td>
                    <td>${t.tested_by_user_id ?? '—'}</td>
                `;
                tbody.appendChild(tr);
            });
            table.appendChild(tbody);
            historyWrap.appendChild(table);
        }

        container.appendChild(historyWrap);
    } catch (e) {
        console.error('Unable to load detail', e);
        setErrorState('lab-test-detail', 'Unable to load animal details. Please try again.');
    }
}

async function initPage() {
    if (!requireAuth()) return;

    setLoadingState('lab-tests-container', 'Loading lab tests...');

    try {
        const animals = await fetchAnimals();
        state.animals = Array.isArray(animals) ? animals : [];
        renderAnimals(state.animals);
    } catch (e) {
        console.error('Page load failed', e);
        setErrorState('lab-tests-container', 'Unable to load lab tests. Please refresh and try again.');
    }
}

document.addEventListener('DOMContentLoaded', initPage);
