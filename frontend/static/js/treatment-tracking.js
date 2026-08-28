requireAuth();

const state = {
    withdrawalCache: new Map(),
    animals: [],
    vets: [],
    medicines: []
};

function showToast(message, isSuccess = true) {
    const toast = document.createElement('div');
    toast.className = 'toast ' + (isSuccess ? 'toast-success' : 'toast-error');
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 400);
    }, 3500);
}

function createEl(tag, className = '') {
    const el = document.createElement(tag);
    if (className) el.className = className;
    return el;
}

function formatDate(dateValue) {
    if (!dateValue) return '—';
    try {
        const dt = new Date(dateValue);
        if (Number.isNaN(dt.getTime())) return String(dateValue);
        return new Intl.DateTimeFormat('en-GB', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric'
        }).format(dt);
    } catch (error) {
        console.error('Date format error:', error);
        return String(dateValue);
    }
}

function formatStatusLabel(status) {
    if (!status) return 'Pending';
    return status
        .split('_')
        .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
        .join(' ');
}

function getStatusBadgeClass(status) {
    const normalized = String(status || '').toLowerCase();
    if (['accepted', 'active'].includes(normalized)) return 'status-badge status-accepted';
    if (['rejected', 'expired', 'complete', 'complete'].includes(normalized)) return 'status-badge status-rejected';
    if (['pending'].includes(normalized)) return 'status-badge status-pending';
    if (['completed', 'under_treatment'].includes(normalized)) return 'status-badge status-completed';
    return 'status-badge';
}

async function fetchAnimals() {
    return apiRequest('/animals', { method: 'GET' });
}

async function fetchVets() {
    return apiRequest('/auth/veterinarians', { method: 'GET' });
}

async function fetchMedicines() {
    return apiRequest('/medicines', { method: 'GET' });
}

async function fetchTreatments() {
    return apiRequest('/animals/treatments/sick', { method: 'GET' });
}

async function fetchRequests() {
    return apiRequest('/treatment-requests/my', { method: 'GET' });
}

async function fetchWithdrawal(animalId) {
    if (state.withdrawalCache.has(animalId)) {
        return state.withdrawalCache.get(animalId);
    }

    try {
        const result = await apiRequest(`/animals/${animalId}/withdrawal-status`, { method: 'GET' });
        state.withdrawalCache.set(animalId, result);
        return result;
    } catch (error) {
        console.error(`Withdrawal load failed for animal ${animalId}`, error);
        const fallback = { status: 'unknown', withdrawal_end_date: null, remaining_seconds: null, remaining_days: null };
        state.withdrawalCache.set(animalId, fallback);
        return fallback;
    }
}

function setLoadingState(containerId, message) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = `<p class="loading-state">${message}</p>`;
}

function setErrorState(containerId, message) {
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = `
        <div class="empty-state">
            <div class="empty-state-title">${message}</div>
            <button type="button" class="dash-btn dash-btn-primary retry-btn">Retry</button>
        </div>
    `;
    const retryButton = container.querySelector('.retry-btn');
    if (retryButton) {
        retryButton.addEventListener('click', () => initPage());
    }
}

function populateSelectOptions(selectEl, options, valueKey, labelKey, placeholder, includeEmpty = true) {
    if (!selectEl) return;
    selectEl.innerHTML = '';

    if (includeEmpty) {
        const placeholderOption = document.createElement('option');
        placeholderOption.value = '';
        placeholderOption.textContent = placeholder;
        selectEl.appendChild(placeholderOption);
    }

    options.forEach((item) => {
        const option = document.createElement('option');
        option.value = String(item[valueKey]);
        option.textContent = item[labelKey];
        selectEl.appendChild(option);
    });
}

function renderTreatments(treatments) {
    const container = document.getElementById('treatments-container');
    if (!container) return;
    container.innerHTML = '';

    if (!Array.isArray(treatments) || treatments.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-title">No active treatments found for your sick animals.</div>
                <button type="button" id="treatmentEmptyCta" class="dash-btn dash-btn-primary">Request Treatment</button>
            </div>
        `;
        container.querySelector('#treatmentEmptyCta')?.addEventListener('click', openTreatmentModal);
        return;
    }

    const latestByAnimal = new Map();
    treatments.forEach((treatment) => {
        const current = latestByAnimal.get(treatment.animal_id);
        if (!current || new Date(treatment.treatment_date) > new Date(current.treatment_date)) {
            latestByAnimal.set(treatment.animal_id, treatment);
        }
    });

    const grid = createEl('div', 'treatment-cards-grid');

    latestByAnimal.forEach((treatment, animalId) => {
        const card = createEl('div', 'treatment-card');

        const header = createEl('div', 'treatment-card-header');
        const left = createEl('div', 'treatment-card-title');
        left.textContent = `Animal #${treatment.animal_id}`;

        const medicine = createEl('div', 'treatment-card-subtitle');
        medicine.textContent = treatment.medicine?.medicine_name || 'Medicine not specified';
        header.appendChild(left);
        header.appendChild(medicine);
        card.appendChild(header);

        const body = createEl('div', 'treatment-card-body');
        const meta = [
            ['Dosage', treatment.dosage || '—'],
            ['Treatment date', formatDate(treatment.treatment_date)],
            ['Given by', treatment.given_by?.name || 'Veterinarian'],
            ['Notes', treatment.notes || 'No notes provided']
        ];

        meta.forEach(([label, value]) => {
            const row = createEl('div', 'treatment-row');
            const key = createEl('div', 'treatment-key');
            key.textContent = label;
            const valueEl = createEl('div', 'treatment-value');
            valueEl.textContent = value;
            row.appendChild(key);
            row.appendChild(valueEl);
            body.appendChild(row);
        });

        const statusRow = createEl('div', 'treatment-row withdrawal-row');
        const statusKey = createEl('div', 'treatment-key');
        statusKey.textContent = 'Withdrawal';
        const statusValue = createEl('div', 'treatment-value withdrawal-value');
        statusValue.textContent = 'Checking...';
        statusRow.appendChild(statusKey);
        statusRow.appendChild(statusValue);
        body.appendChild(statusRow);

        card.appendChild(body);
        grid.appendChild(card);

        fetchWithdrawal(animalId).then((statusData) => {
            if (!statusData || statusData.status === 'unknown') {
                statusValue.textContent = 'Unavailable';
                return;
            }

            if (statusData.status === 'active') {
                const remainingDays = Number(statusData.remaining_days ?? 0);
                statusValue.innerHTML = '<span class="status-pill status-active">Withdrawal Active</span>';
                const detail = createEl('div', 'withdrawal-details');
                detail.textContent = `${remainingDays.toFixed(1)} days remaining`;
                const endDate = statusData.withdrawal_end_date ? formatDate(statusData.withdrawal_end_date) : '—';
                detail.setAttribute('title', `Ends on ${endDate}`);
                statusValue.appendChild(detail);
            } else {
                statusValue.innerHTML = '<span class="status-pill status-expired">Withdrawal Complete</span>';
            }
        }).catch((error) => {
            console.error('Unable to render withdrawal status', error);
            statusValue.textContent = 'Unavailable';
        });
    });

    container.appendChild(grid);
}

function renderRequests(requests) {
    const container = document.getElementById('treatment-requests-container');
    if (!container) return;
    container.innerHTML = '';

    if (!Array.isArray(requests) || requests.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-title">You have not submitted any treatment requests yet.</div>
                <button type="button" id="requestEmptyCta" class="dash-btn dash-btn-primary">Request for Treatment</button>
            </div>
        `;
        container.querySelector('#requestEmptyCta')?.addEventListener('click', openTreatmentModal);
        return;
    }

    const list = createEl('div', 'request-list');

    requests.forEach((request) => {
        const medicine = state.medicines.find((item) => item.medicine_id === Number(request.medicine_id));
        const veterinarian = state.vets.find((item) => item.user_id === Number(request.veterinarian_id));

        const card = createEl('div', 'request-card');

        const top = createEl('div', 'request-top');
        const requestId = createEl('div', 'request-id');
        requestId.textContent = `Request #${request.request_id}`;

        const badge = createEl('div', getStatusBadgeClass(request.status));
        badge.textContent = formatStatusLabel(request.status);
        top.appendChild(requestId);
        top.appendChild(badge);
        card.appendChild(top);

        const body = createEl('div', 'request-body');
        const rows = [
            ['Animal ID', `#${request.animal_id}`],
            ['Reason', request.reason || 'No reason provided'],
            ['Requested medicine', medicine ? medicine.medicine_name : (request.medicine_id ? `Medicine #${request.medicine_id}` : 'No specific medicine')],
            ['Veterinarian', veterinarian ? veterinarian.name : `Vet #${request.veterinarian_id}`],
            ['Request date', formatDate(request.requested_at)],
            ['Response notes', request.response_notes || '—'],
            ['Treatment ID', request.treatment_id || '—']
        ];

        rows.forEach(([label, value]) => {
            const row = createEl('div', 'request-row');
            const key = createEl('div', 'request-key');
            key.textContent = label;
            const valueEl = createEl('div', 'request-value');
            valueEl.textContent = String(value);
            row.appendChild(key);
            row.appendChild(valueEl);
            body.appendChild(row);
        });

        if (request.status === 'accepted' && request.treatment_id) {
            const acceptedRow = createEl('div', 'request-row');
            const acceptedKey = createEl('div', 'request-key');
            acceptedKey.textContent = 'Status note';
            const acceptedValue = createEl('div', 'request-value');
            acceptedValue.textContent = 'Treatment Created';
            acceptedRow.appendChild(acceptedKey);
            acceptedRow.appendChild(acceptedValue);
            body.appendChild(acceptedRow);
        }

        if (request.status === 'rejected' && request.response_notes) {
            const noteRow = createEl('div', 'request-row');
            const noteKey = createEl('div', 'request-key');
            noteKey.textContent = 'Vet response';
            const noteValue = createEl('div', 'request-value');
            noteValue.textContent = request.response_notes;
            noteRow.appendChild(noteKey);
            noteRow.appendChild(noteValue);
            body.appendChild(noteRow);
        }

        card.appendChild(body);
        list.appendChild(card);
    });

    container.appendChild(list);
}

function openTreatmentModal() {
    const modal = document.getElementById('treatmentRequestModal');
    if (!modal) return;
    modal.style.display = 'block';
}

function closeTreatmentModal() {
    const modal = document.getElementById('treatmentRequestModal');
    if (!modal) return;
    modal.style.display = 'none';
}

function disableWhileSubmitting(button, isDisabled, label = 'Sending...') {
    if (!button) return;
    button.disabled = isDisabled;
    if (isDisabled) {
        button.dataset.originalLabel = button.textContent;
        button.textContent = label;
        return;
    }
    button.textContent = button.dataset.originalLabel || 'Send Treatment Request';
}

function setupModalEvents() {
    document.getElementById('openTreatmentRequest')?.addEventListener('click', openTreatmentModal);
    document.getElementById('closeTreatmentModal')?.addEventListener('click', closeTreatmentModal);
    document.getElementById('tr_cancel_btn')?.addEventListener('click', closeTreatmentModal);

    document.querySelectorAll('#treatmentRequestModal .modal-backdrop').forEach((backdrop) => {
        backdrop.addEventListener('click', () => {
            const submitButton = document.getElementById('tr_submit_btn');
            if (submitButton && submitButton.disabled) return;
            closeTreatmentModal();
        });
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            const submitButton = document.getElementById('tr_submit_btn');
            if (submitButton && submitButton.disabled) return;
            closeTreatmentModal();
        }
    });
}

async function submitTreatmentRequest(event) {
    event.preventDefault();

    const form = event.currentTarget;
    const submitButton = document.getElementById('tr_submit_btn');
    const alertBox = document.getElementById('tr_form_alert');

    const animalId = Number(document.getElementById('tr_animal_id').value);
    const veterinarianId = Number(document.getElementById('tr_veterinarian_id').value);
    const medicineId = document.getElementById('tr_medicine_id').value;
    const reason = document.getElementById('tr_reason').value.trim();

    if (!animalId || !veterinarianId) {
        if (alertBox) {
            alertBox.textContent = 'Please select both an animal and a veterinarian.';
            alertBox.style.display = 'block';
        }
        return;
    }

    disableWhileSubmitting(submitButton, true, 'Sending...');
    if (alertBox) {
        alertBox.style.display = 'none';
        alertBox.textContent = '';
    }

    try {
        await apiRequest('/treatment-requests', {
            method: 'POST',
            body: JSON.stringify({
                animal_id: animalId,
                veterinarian_id: veterinarianId,
                medicine_id: medicineId ? Number(medicineId) : null,
                reason: reason || null
            })
        });

        showToast('Treatment request sent successfully.', true);
        form.reset();
        closeTreatmentModal();
        await refreshPageData();
    } catch (error) {
        console.error('Unable to submit treatment request.', error);
        if (alertBox) {
            alertBox.textContent = error.message || 'Unable to submit treatment request.';
            alertBox.style.display = 'block';
        }
        showToast(error.message || 'Unable to submit treatment request.', false);
    } finally {
        disableWhileSubmitting(submitButton, false);
    }
}

async function refreshPageData() {
    try {
        const [treatments, requests] = await Promise.all([
            fetchTreatments().catch((error) => {
                console.error('Unable to load treatments.', error);
                setErrorState('treatments-container', 'Unable to load treatments. Please try again.');
                return [];
            }),
            fetchRequests().catch((error) => {
                console.error('Unable to load treatment requests.', error);
                setErrorState('treatment-requests-container', 'Unable to load treatment requests. Please try again.');
                return [];
            })
        ]);

        renderTreatments(treatments || []);
        renderRequests(requests || []);
    } catch (error) {
        console.error('Treatment page refresh failed.', error);
    }
}

async function initPage() {
    if (!requireAuth()) return;

    setupModalEvents();

    const form = document.getElementById('treatmentRequestForm');
    form?.addEventListener('submit', submitTreatmentRequest);

    setLoadingState('treatments-container', 'Loading treatments...');
    setLoadingState('treatment-requests-container', 'Loading treatment requests...');

    try {
        const [animalsData, vetsData, medicinesData, treatmentsData, requestsData] = await Promise.all([
            fetchAnimals().catch((error) => {
                console.error('Unable to load animals.', error);
                return [];
            }),
            fetchVets().catch((error) => {
                console.error('Unable to load veterinarians.', error);
                return [];
            }),
            fetchMedicines().catch((error) => {
                console.error('Unable to load medicines.', error);
                return [];
            }),
            fetchTreatments().catch((error) => {
                console.error('Unable to load treatments.', error);
                return [];
            }),
            fetchRequests().catch((error) => {
                console.error('Unable to load treatment requests.', error);
                return [];
            })
        ]);

        state.animals = Array.isArray(animalsData) ? animalsData : [];
        state.vets = Array.isArray(vetsData) ? vetsData : [];
        state.medicines = Array.isArray(medicinesData) ? medicinesData : [];

        const animalSelect = document.getElementById('tr_animal_id');
        if (animalSelect) {
            populateSelectOptions(
                animalSelect,
                state.animals.map((animal) => ({
                    value: animal.animal_id,
                    label: `#${animal.animal_id} — ${animal.tag_number || 'Animal'} (${(animal.status || 'healthy').toLowerCase() === 'under_treatment' ? 'Under treatment' : formatStatusLabel(animal.status || 'healthy')})`
                })),
                'value',
                'label',
                'Select an animal...'
            );
        }

        const vetSelect = document.getElementById('tr_veterinarian_id');
        if (vetSelect) {
            populateSelectOptions(
                vetSelect,
                state.vets.map((vet) => ({
                    user_id: vet.user_id,
                    label: `${vet.name} (${vet.email || 'Veterinarian'})`
                })),
                'user_id',
                'label',
                state.vets.length ? 'Select a veterinarian...' : 'No veterinarians available'
            );
        }

        const medicineSelect = document.getElementById('tr_medicine_id');
        if (medicineSelect) {
            populateSelectOptions(
                medicineSelect,
                state.medicines.map((medicine) => ({
                    medicine_id: medicine.medicine_id,
                    label: medicine.medicine_name
                })),
                'medicine_id',
                'label',
                'No specific medicine'
            );
        }

        renderTreatments(treatmentsData || []);
        renderRequests(requestsData || []);
    } catch (error) {
        console.error('Treatment page load failed.', error);
        setErrorState('treatments-container', 'Unable to load treatments. Please try again.');
        setErrorState('treatment-requests-container', 'Unable to load treatment requests. Please try again.');
    }
}

document.addEventListener('DOMContentLoaded', initPage);
