requireAuth();

const vetState = {
    requests: [],
    treatments: [],
    animals: [],
    medicines: [],
    labByAnimal: new Map(),
};

async function fetchVetRequests() { return apiRequest('/treatment-requests/my', { method: 'GET' }); }
async function fetchVetTreatments() { return apiRequest('/animals/treatments/sick', { method: 'GET' }); }
async function fetchAllAnimals() { return apiRequest('/animals', { method: 'GET' }); }
async function fetchMedicinesList() { return apiRequest('/medicines', { method: 'GET' }); }
async function fetchMyLabSummary(userId) { return apiRequest(`/lab-tests/users/${userId}/animals-with-lab-tests`, { method: 'GET' }); }
async function fetchCurrentUser() { return apiRequest('/auth/me', { method: 'GET' }); }
async function fetchLabTestTypes() { return apiRequest('/lab-test-types', { method: 'GET' }); }

function setLoading(containerId, message) { const c=document.getElementById(containerId); if(c) c.innerHTML=`<p class="loading-state">${message}</p>`; }

function setTextIfExists(id, value) {
    const el = document.getElementById(id);
    if (el) {
        el.textContent = String(value);
    }
}

function setError(containerId, message) {
    const c = document.getElementById(containerId);
    if (!c) return;
    c.innerHTML = `<div class="empty-state"><div class="empty-state-title">${message}</div><button class="dash-btn retry-btn">Retry</button></div>`;
    c.querySelector('.retry-btn')?.addEventListener('click', initVet);
}

function initDashboardChrome() {
    const sidebar = document.querySelector('.dash-sidebar');
    const menuBtn = document.getElementById('dashMenuBtn');
    if (menuBtn && sidebar) {
        menuBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
    }

    const profile = document.getElementById('dashProfile');
    const profileMenu = document.getElementById('dashProfileMenu');
    if (profile && profileMenu) {
        profile.addEventListener('click', (e) => {
            e.stopPropagation();
            profileMenu.classList.toggle('open');
        });
        document.addEventListener('click', () => profileMenu.classList.remove('open'));
    }

    document.querySelectorAll('.dash-nav-link').forEach((link) => {
        link.classList.remove('active');
    });
    document.querySelector('.dash-nav-link[data-nav="vet"]')?.classList.add('active');
}

function showRequestLabModal(animalId, treatmentId){
    const modal = document.getElementById('requestLabModal');
    document.getElementById('rlt_animal_id').value = String(animalId);
    document.getElementById('rlt_animal_display').textContent = '';
    const animal = vetState.animals.find(a=>a.animal_id==animalId);
    if(animal) document.getElementById('rlt_animal_display').textContent = animal.tag_number || ('#'+animal.animal_id);
    // populate treatments select
    const sel = document.getElementById('rlt_treatment_select'); if(sel){ sel.innerHTML = '<option value="">None</option>'; vetState.treatments.filter(t=>t.animal_id==animalId).forEach(t=>{ const o=document.createElement('option'); o.value=String(t.treatment_id); o.textContent = `${t.treatment_id} - ${t.medicine?.medicine_name||''}`; sel.appendChild(o); }); if(treatmentId) sel.value = String(treatmentId); }
    // ensure test types loaded
    const typeSel = document.getElementById('rlt_test_type_select'); if(typeSel){ typeSel.innerHTML=''; fetchLabTestTypes().then(types=>{ types.forEach(tt=>{ const o=document.createElement('option'); o.value=String(tt.test_type_id); o.textContent=`${tt.name} ${tt.unit?('('+tt.unit+')'):''}`; typeSel.appendChild(o); }); }).catch(()=>{}); }
    modal.style.display='block';
}

function closeRequestLabModal(){ document.getElementById('requestLabModal').style.display='none'; }

document.getElementById('rlt_cancel')?.addEventListener('click', closeRequestLabModal);
document.getElementById('rlt_close')?.addEventListener('click', closeRequestLabModal);

document.getElementById('rlt_form')?.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const animalId = Number(document.getElementById('rlt_animal_id').value);
    const treatmentId = Number(document.getElementById('rlt_treatment_select').value) || null;
    const testTypeId = Number(document.getElementById('rlt_test_type_select').value);
    const priority = document.getElementById('rlt_priority').value || 'normal';
    const notes = document.getElementById('rlt_notes').value.trim() || null;
    const payload = { treatment_id: treatmentId, test_type_id: testTypeId, priority, request_notes: notes };
    console.log('[Vet] Request Lab Test:', animalId, payload);
    try{
        await apiRequest(`/lab-test-requests/animals/${animalId}`, { method: 'POST', body: JSON.stringify(payload) });
        closeRequestLabModal();
        await loadVetData();
        console.log('[Vet] Lab test request created');
    }catch(err){ console.error('[Vet] Error creating lab request', err); alert('Create failed: '+(err.message||err)); }
});

function formatDateShort(d) { if(!d) return '—'; try{return new Date(d).toLocaleDateString();}catch(e){return String(d);} }

function showCreateTreatmentModal(requestId) {
    const modal = document.getElementById('createTreatmentModal');
    document.getElementById('ct_request_id').value = String(requestId);
    modal.style.display = 'block';
}
function closeCreateTreatmentModal(){ document.getElementById('createTreatmentModal').style.display='none'; }

async function acceptOrReject(requestId, status, notes=''){
    await apiRequest(`/treatment-requests/${requestId}/status`, { method: 'PATCH', body: JSON.stringify({ status, response_notes: notes }) });
}

function renderRequests() {
    const container = document.getElementById('vet-requests');
    if(!container) return;
    const filter = document.getElementById('requestFilter')?.value || 'all';
    const list = vetState.requests.filter(r => filter==='all' || r.status===filter);
    if(list.length===0){ container.innerHTML=`<div class="empty-state"><div class="empty-state-title">No requests</div></div>`; return; }
    container.innerHTML='';
    list.forEach(r=>{
        const card = document.createElement('div'); card.className='request-card';
        const header = document.createElement('div'); header.className='request-top';
        const id = document.createElement('div'); id.className='request-id'; id.textContent=`Request #${r.request_id}`;
        const badge = document.createElement('div'); badge.className='status-badge'; badge.textContent = r.status;
        header.appendChild(id); header.appendChild(badge);
        const body = document.createElement('div'); body.className='request-body';
        body.innerHTML = `
            <div class="request-row"><div class="request-key">Animal</div><div class="request-value">${r.animal?.tag_number||('Animal #'+r.animal_id)}</div></div>
            <div class="request-row"><div class="request-key">Reason</div><div class="request-value">${r.reason||'—'}</div></div>
            <div class="request-row"><div class="request-key">Requested</div><div class="request-value">${formatDateShort(r.requested_at)}</div></div>
        `;
        const actions = document.createElement('div'); actions.className='request-actions';
        if(r.status==='pending'){
            const btnAccept = document.createElement('button'); btnAccept.className='dash-btn dash-btn-primary'; btnAccept.textContent='Accept';
            btnAccept.addEventListener('click', async()=>{ try{ await acceptOrReject(r.request_id,'accepted'); showCreateTreatmentModal(r.request_id); await loadVetData(); }catch(e){ alert(e.message||e); } });
            const btnReject = document.createElement('button'); btnReject.className='dash-btn'; btnReject.textContent='Reject';
            btnReject.addEventListener('click', async()=>{ const note=prompt('Reason for rejection (optional)')||''; try{ await acceptOrReject(r.request_id,'rejected',note); await loadVetData(); }catch(e){ alert(e.message||e); } });
            actions.appendChild(btnAccept); actions.appendChild(btnReject);
        } else if(r.status==='accepted' && !r.treatment_id){
            const createBtn = document.createElement('button'); createBtn.className='dash-btn dash-btn-primary'; createBtn.textContent='Create Treatment'; createBtn.addEventListener('click', ()=> showCreateTreatmentModal(r.request_id));
            actions.appendChild(createBtn);
        }
        card.appendChild(header); card.appendChild(body); card.appendChild(actions);
        container.appendChild(card);
    });
}

function renderLabMonitor() {
    const container = document.getElementById('lab-monitor'); if(!container) return;
    const filter = document.getElementById('labFilter')?.value || 'all';
    const items = [];
    vetState.animals.forEach(a=>{
        const lab = vetState.labByAnimal.get(a.animal_id) || null;
        items.push({ animal: a, lab });
    });
    const filtered = items.filter(it=>{
        if(filter==='all') return true;
        if(filter==='pending') return !it.lab || (it.lab && it.lab.length===0);
        if(filter==='safe') return it.lab && it.lab.some(l=>l.is_safe===true);
        if(filter==='withdrawal') return it.lab && it.lab.some(l=> (l.withdrawal_end_date && new Date(l.withdrawal_end_date) > new Date()));
        if(filter==='attention') return it.lab && it.lab.some(l=> l.is_safe===false);
        return true;
    });
    if(filtered.length===0){ container.innerHTML=`<div class="empty-state"><div class="empty-state-title">No lab data</div></div>`; return; }
    container.innerHTML='';
    const table = document.createElement('table'); table.className='dash-table';
    table.innerHTML = `<thead><tr><th>Animal</th><th>Breed</th><th>Lab Result</th><th>Residue</th><th>Withdrawal</th><th>Action</th></tr></thead>`;
    const tbody = document.createElement('tbody');
    filtered.forEach(({animal, lab})=>{
        const latest = (lab && lab.length)? lab[lab.length-1] : null;
        const tr = document.createElement('tr');
        const tag = animal.tag_number || ('#'+animal.animal_id);
        const breed = animal.breed?.breed_name || '—';
        const labRes = latest ? (latest.is_safe? 'Safe':'Unsafe') : 'Pending';
        const residue = latest ? (latest.measured_residue_level ?? '—') : '—';
        const withdrawal = (latest && latest.withdrawal_end_date) ? (new Date(latest.withdrawal_end_date) > new Date() ? 'Active' : 'Complete') : '—';
        tr.innerHTML = `<td>${tag}</td><td>${breed}</td><td>${labRes}</td><td>${residue}</td><td>${withdrawal}</td><td></td>`;
        const actionCell = tr.querySelector('td:last-child');
        const reviewBtn = document.createElement('button'); reviewBtn.className='dash-btn'; reviewBtn.textContent='Review'; reviewBtn.addEventListener('click', ()=> openDetail(animal, latest));
        const reqBtn = document.createElement('button'); reqBtn.className='dash-btn'; reqBtn.style.marginLeft='8px'; reqBtn.textContent='Request Lab Test'; reqBtn.addEventListener('click', ()=> showRequestLabModal(animal.animal_id));
        actionCell.appendChild(reviewBtn); actionCell.appendChild(reqBtn);
        tbody.appendChild(tr);
    });
    table.appendChild(tbody); container.appendChild(table);
}

function renderTreatments() {
    const container = document.getElementById('vet-treatments'); if(!container) return;
    if(!vetState.treatments || vetState.treatments.length===0){ container.innerHTML=`<div class="empty-state"><div class="empty-state-title">No active treatments</div></div>`; return; }
    container.innerHTML='';
    vetState.treatments.forEach(t=>{
        const card = document.createElement('div'); card.className='treatment-card';
        card.innerHTML = `<div class="treatment-card-header"><div class="treatment-card-title">${t.animal?.tag_number||('#'+t.animal_id)}</div><div class="treatment-card-subtitle">${t.medicine?.medicine_name||'—'}</div></div><div class="treatment-card-body"><div class="treatment-row"><div class="treatment-key">Dosage</div><div class="treatment-value">${t.dosage||'—'}</div></div><div class="treatment-row"><div class="treatment-key">Date</div><div class="treatment-value">${formatDateShort(t.treatment_date)}</div></div></div>`;
        container.appendChild(card);
    });
}

function openDetail(animal, lab) {
    // simple alert with details for now
    const msg = [];
    msg.push(`Tag: ${animal.tag_number || ('#'+animal.animal_id)}`);
    msg.push(`Breed: ${animal.breed?.breed_name || '—'}`);
    msg.push(`Age: ${animal.age_months ?? '—'} months`);
    if(lab){ msg.push(`Lab date: ${formatDateShort(lab.test_date)}; Residue: ${lab.measured_residue_level}; Safe: ${lab.is_safe}`); }
    alert(msg.join('\n'));
}

async function loadVetData() {
    try{
        setLoading('vet-requests','Loading requests...');
        setLoading('lab-monitor','Loading lab data...');
        setLoading('vet-treatments','Loading treatments...');

        const user = await fetchCurrentUser();
        if(!(user.role_name||'').toLowerCase().includes('veterinarian')){ window.location.href = '/dashboard'; return; }
        setTextIfExists('dashUserName', (user.name || 'Veterinarian').split(' ')[0]);
        setTextIfExists('dashUserRole', user.role_name || 'Veterinarian');
        setTextIfExists('dashMenuName', user.name || 'Veterinarian');
        setTextIfExists('dashMenuFarm', user.farm_name || (user.role_name || 'Veterinarian'));
        setTextIfExists('dashAvatarInitial', (user.name || 'V').charAt(0).toUpperCase());

        const [requests, treatments, animals, medicines, labSummary] = await Promise.all([
            fetchVetRequests().catch(()=>[]),
            fetchVetTreatments().catch(()=>[]),
            fetchAllAnimals().catch(()=>[]),
            fetchMedicinesList().catch(()=>[]),
            fetchMyLabSummary(user.user_id).catch(()=>[]),
        ]);

        vetState.requests = Array.isArray(requests)?requests:[];
        vetState.treatments = Array.isArray(treatments)?treatments:[];
        vetState.animals = Array.isArray(animals)?animals:[];
        vetState.medicines = Array.isArray(medicines)?medicines:[];

        vetState.labByAnimal.clear();
        if(Array.isArray(labSummary)){
            labSummary.forEach(item=>{
                if(item.animal_id){
                    vetState.labByAnimal.set(item.animal_id, item.lab_tests || []);
                }
            });
        }

        renderRequests(); renderLabMonitor(); renderTreatments(); computeSummaryCards();
    }catch(e){ console.error('Vet load failed',e); setError('vet-requests','Unable to load vet dashboard'); }
}

function computeSummaryCards(){
    const under = vetState.treatments ? vetState.treatments.length : 0;
    const labs = Array.from(vetState.labByAnimal.values()).reduce((sum,arr)=>sum + (arr?arr.length:0),0);
    const safe = Array.from(vetState.labByAnimal.values()).reduce((sum,arr)=> sum + ((arr||[]).filter(x=>x.is_safe).length),0);
    const attention = Array.from(vetState.labByAnimal.values()).reduce((sum,arr)=> sum + ((arr||[]).filter(x=>!x.is_safe).length),0);
    setTextIfExists('cardUnderTreatment', under);
    setTextIfExists('cardLabTests', labs);
    setTextIfExists('cardSafe', safe);
    setTextIfExists('cardAttention', attention);
}

async function submitCreateTreatment(e){
    e.preventDefault();
    const reqId = Number(document.getElementById('ct_request_id').value);
    const med = Number(document.getElementById('ct_medicine').value) || null;
    const dosage = document.getElementById('ct_dosage').value.trim();
    const notes = document.getElementById('ct_notes').value.trim() || null;
    if(!dosage){ alert('Please provide dosage'); return; }
    try{
        await apiRequest(`/treatment-requests/${reqId}/treatment`, { method: 'POST', body: JSON.stringify({ medicine_id: med, dosage, notes }) });
        closeCreateTreatmentModal();
        await loadVetData();
    }catch(e){ alert(e.message||e); }
}

function setupEvents(){
    document.getElementById('refreshVet')?.addEventListener('click', loadVetData);
    document.getElementById('requestFilter')?.addEventListener('change', renderRequests);
    document.getElementById('labFilter')?.addEventListener('change', renderLabMonitor);
    document.getElementById('vetSearch')?.addEventListener('input', (e)=>{
        const q = e.target.value.trim().toLowerCase();
        // simple client-side filter across renders
        if(!q){ renderRequests(); renderLabMonitor(); renderTreatments(); return; }
        vetState.requests = vetState.requests.map(r=>r); // keep same reference
        renderRequests(); renderLabMonitor(); renderTreatments();
    });

    document.getElementById('closeCreateTreatment')?.addEventListener('click', closeCreateTreatmentModal);
    document.getElementById('ct_cancel')?.addEventListener('click', closeCreateTreatmentModal);
    document.getElementById('createTreatmentForm')?.addEventListener('submit', submitCreateTreatment);

    // show sidebar link for vets
    fetchCurrentUser().then(user=>{ if(user && (user.role_name||'').toLowerCase().includes('veterinarian')){ const el=document.getElementById('vetDashboardLink'); if(el) el.style.display='block'; } }).catch(()=>{});
}

async function initVet(){ setupEvents(); await loadVetData(); const meds = await fetchMedicinesList().catch(()=>[]); const sel = document.getElementById('ct_medicine'); if(sel){ sel.innerHTML = '<option value="">(default)</option>'; meds.forEach(m=>{ const o=document.createElement('option'); o.value=String(m.medicine_id); o.textContent=m.medicine_name; sel.appendChild(o); }); } }

document.addEventListener('DOMContentLoaded', async () => {
    initDashboardChrome();
    await initVet();
});
