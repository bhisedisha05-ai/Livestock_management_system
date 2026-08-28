requireAuth();

console.log('[LabTech] script loaded');

const LT = {
    requests: [],
    types: [],
};

async function fetchRequests() { console.log('[LabTech] Loading requests'); return apiRequest('/lab-test-requests', { method: 'GET' }); }
async function fetchTypes() { return apiRequest('/lab-test-types', { method: 'GET' }); }

function setText(id, txt){ const el=document.getElementById(id); if(el) el.textContent = String(txt); }

function renderSummary(){
    const counts = { pending:0, accepted:0, in_progress:0, completed:0, rejected:0 };
    (LT.requests||[]).forEach(r=>{ counts[r.status] = (counts[r.status]||0)+1; });
    setText('cardPending', counts.pending);
    setText('cardAccepted', counts.accepted);
    setText('cardInProgress', counts.in_progress);
    setText('cardCompleted', counts.completed);
    setText('cardRejected', counts.rejected);
}

function formatDate(d){ if(!d) return '—'; try{ return new Date(d).toLocaleString(); }catch(e){ return String(d);} }

function renderRequests(filter){
    const container = document.getElementById('lt_queue');
    if(!container) return;
    const q = (document.getElementById('lt_search')?.value||'').toLowerCase();
    const status = document.getElementById('lt_status_filter')?.value || 'all';
    const rows = (LT.requests||[]).filter(r=>{
        if(status!=='all' && r.status !== status) return false;
        if(!q) return true;
        const hay = `${r.request_id} ${r.animal?.tag_number||''} ${r.test_type?.name||''} ${r.request_notes||''}`.toLowerCase();
        return hay.includes(q);
    });

    if(rows.length===0){ container.innerHTML = '<div class="empty-state"><div class="empty-state-title">No requests</div></div>'; return; }
    const table = document.createElement('table'); table.className='dash-table';
    table.innerHTML = `<thead><tr><th>ID</th><th>Animal</th><th>Test</th><th>Treatment</th><th>Requester</th><th>Priority</th><th>Requested</th><th>Status</th><th>Action</th></tr></thead>`;
    const tbody = document.createElement('tbody');
    rows.forEach(r=>{
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${r.request_id}</td><td>${r.animal?.tag_number||('Animal #'+r.animal_id)}</td><td>${r.test_type?.name||'—'}</td><td>${r.treatment_id||'—'}</td><td>${r.requested_by?.name||'—'}</td><td>${r.priority||'normal'}</td><td>${formatDate(r.requested_at)}</td><td>${r.status}</td>`;
        const act = document.createElement('td');
        if(r.status==='pending'){
            const aBtn = document.createElement('button'); aBtn.textContent='Accept'; aBtn.addEventListener('click',()=>acceptRequest(r.request_id));
            const rej = document.createElement('button'); rej.textContent='Reject'; rej.addEventListener('click',()=>rejectRequest(r.request_id));
            act.appendChild(aBtn); act.appendChild(rej);
        } else if(r.status==='accepted'){
            const sBtn = document.createElement('button'); sBtn.textContent='Start'; sBtn.addEventListener('click',()=>startRequest(r.request_id));
            const rej = document.createElement('button'); rej.textContent='Reject'; rej.addEventListener('click',()=>rejectRequest(r.request_id));
            act.appendChild(sBtn); act.appendChild(rej);
        } else if(r.status==='in_progress'){
            const res = document.createElement('button'); res.textContent='Enter Result'; res.addEventListener('click',()=>openResultModal(r));
            act.appendChild(res);
        } else {
            const view = document.createElement('button'); view.textContent='View'; view.addEventListener('click',()=>viewRequest(r.request_id)); act.appendChild(view);
        }
        tr.appendChild(act);
        tbody.appendChild(tr);
    });
    table.appendChild(tbody); container.innerHTML=''; container.appendChild(table);
}

async function loadData(){
    try{
        const reqs = await fetchRequests();
        LT.requests = reqs;
        renderSummary();
        renderRequests();
    }catch(err){ console.error('[LabTech] Error loading requests', err); const c=document.getElementById('lt_queue'); if(c) c.innerHTML=`<div class="empty-state"><div class="empty-state-title">Failed to load requests</div></div>`; }
    try{ LT.types = await fetchTypes(); renderTypes(); }catch(e){ console.error('[LabTech] Failed to load types', e); document.getElementById('lt_types_list').innerHTML='<div class="empty-state">Failed to load types</div>'; }
}

async function acceptRequest(id){ console.log('[LabTech] Accept:', id); try{ await apiRequest(`/lab-test-requests/${id}/accept`, { method: 'POST' }); await loadData(); console.log('[LabTech] Success: accept', id);}catch(err){ console.error('[LabTech] Error:', err); alert('Accept failed: '+(err.message||err)); } }
async function startRequest(id){ console.log('[LabTech] Start:', id); try{ await apiRequest(`/lab-test-requests/${id}/start`, { method: 'POST' }); await loadData(); console.log('[LabTech] Success: start', id);}catch(err){ console.error('[LabTech] Error:', err); alert('Start failed: '+(err.message||err)); } }
async function rejectRequest(id){ const reason = prompt('Reason for rejection'); if(!reason) return; console.log('[LabTech] Reject:', id); try{ await apiRequest(`/lab-test-requests/${id}/reject`, { method: 'POST', body: JSON.stringify({ reason }) }); await loadData(); console.log('[LabTech] Success: reject', id);}catch(err){ console.error('[LabTech] Error:', err); alert('Reject failed: '+(err.message||err)); } }

function openResultModal(req){ document.getElementById('lt_result_request_id').value = req.request_id; document.getElementById('lt_result_animal').textContent = req.animal?.tag_number || ('#'+req.animal_id); document.getElementById('lt_result_test_type').textContent = req.test_type?.name || '—'; document.getElementById('lt_result_treatment').textContent = req.treatment_id || '—'; document.getElementById('lt_result_measured').value=''; document.getElementById('lt_result_date').value=''; document.getElementById('lt_result_modal').style.display='block'; }
function closeResultModal(){ document.getElementById('lt_result_modal').style.display='none'; }

document.getElementById('lt_refresh')?.addEventListener('click', loadData);
document.getElementById('lt_status_filter')?.addEventListener('change', renderRequests);
document.getElementById('lt_search')?.addEventListener('input', () => renderRequests());

document.getElementById('lt_result_cancel')?.addEventListener('click', (e)=>{ e.preventDefault(); closeResultModal(); });
document.getElementById('lt_close_result')?.addEventListener('click', closeResultModal);

document.getElementById('lt_result_form')?.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const id = Number(document.getElementById('lt_result_request_id').value);
    const measured = Number(document.getElementById('lt_result_measured').value);
    const dt = document.getElementById('lt_result_date').value;
    const payload = { measured_residue_level: measured, test_date: dt || null };
    console.log('[LabTech] Result:', id, payload);
    try{
        const res = await apiRequest(`/lab-test-requests/${id}/result`, { method: 'POST', body: JSON.stringify(payload) });
        console.log('[LabTech] Success:', res);
        closeResultModal();
        await loadData();
        alert('Result submitted');
    }catch(err){ console.error('[LabTech] Error:', err); alert('Submit failed: '+(err.message||err)); }
});

// Test types management
function renderTypes(){
    const container = document.getElementById('lt_types_list');
    if(!container) return;
    container.innerHTML='';
    if(!(LT.types||[]).length){
        container.innerHTML = '<p class="loading-state" style="text-align:center;padding:26px 10px;color:#8a978f;font-size:12.5px;font-weight:600;margin:0;">No test types yet</p>';
        return;
    }
    (LT.types||[]).forEach(t=>{
        const row = document.createElement('div');
        row.style.cssText = 'display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border:1px solid rgba(23,107,58,.12);border-radius:11px;background:#fbfaf4;';

        const info = document.createElement('div');
        info.innerHTML = `<strong style="font-size:13px;color:#173222;">${t.name}</strong> <span style="color:#7b8780;font-size:12px;margin-left:6px;">${t.unit||''}</span>`;

        const actions = document.createElement('div');
        actions.style.cssText = 'display:flex;gap:8px;';

        const btn = document.createElement('button');
        btn.textContent='Edit';
        btn.style.cssText = 'border:none;cursor:pointer;border-radius:8px;padding:7px 14px;font-size:12.5px;font-weight:700;background:#eaf6ed;color:#176b3a;';
        btn.addEventListener('click', ()=>openEditTypeModal(t));

        const del = document.createElement('button');
        del.textContent='Deactivate';
        del.style.cssText = 'border:none;cursor:pointer;border-radius:8px;padding:7px 14px;font-size:12.5px;font-weight:700;background:#fbe1e1;color:#a44545;';
        del.addEventListener('click', ()=>openDeactivateModal(t));

        actions.appendChild(btn); actions.appendChild(del);
        row.appendChild(info); row.appendChild(actions);
        container.appendChild(row);
    });
}

async function createType(){ const name = document.getElementById('lt_type_name').value.trim(); const unit = document.getElementById('lt_type_unit').value.trim(); const desc = document.getElementById('lt_type_description').value.trim(); if(!name) return alert('Name required'); console.log('[LabTech] Create type', name); try{ await apiRequest('/lab-test-types', { method:'POST', body: JSON.stringify({ name, description: desc, unit }) }); document.getElementById('lt_type_name').value=''; document.getElementById('lt_type_unit').value=''; document.getElementById('lt_type_description').value=''; await loadData(); }catch(err){ console.error('[LabTech] Error creating type', err); alert('Create failed: '+(err.message||err)); } }

// --- Edit Test Type Modal ---
function showTypeModalAlert(elId, message, isError){
    const el = document.getElementById(elId);
    if(!el) return;
    el.textContent = message;
    el.style.display = 'block';
    el.style.background = isError ? '#fdecec' : '#eaf7ee';
    el.style.color = isError ? '#c62828' : '#16803c';
}
function hideTypeModalAlert(elId){
    const el = document.getElementById(elId);
    if(!el) return;
    el.style.display = 'none';
    el.textContent = '';
}

function openEditTypeModal(t){
    document.getElementById('lt_edit_type_id').value = t.test_type_id;
    document.getElementById('lt_edit_type_name').value = t.name || '';
    document.getElementById('lt_edit_type_unit').value = t.unit || '';
    document.getElementById('lt_edit_type_description').value = t.description || '';
    hideTypeModalAlert('lt_edit_type_alert');
    document.getElementById('lt_edit_type_modal').style.display='block';
}
function closeEditTypeModal(){ document.getElementById('lt_edit_type_modal').style.display='none'; }

document.getElementById('lt_close_edit_type')?.addEventListener('click', closeEditTypeModal);
document.getElementById('lt_edit_type_cancel')?.addEventListener('click', closeEditTypeModal);

document.getElementById('lt_edit_type_form')?.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const id = Number(document.getElementById('lt_edit_type_id').value);
    const name = document.getElementById('lt_edit_type_name').value.trim();
    const unit = document.getElementById('lt_edit_type_unit').value.trim();
    const description = document.getElementById('lt_edit_type_description').value.trim();
    if(!name){ showTypeModalAlert('lt_edit_type_alert', 'Name is required', true); return; }
    console.log('[LabTech] Update type', id, { name, unit, description });
    try{
        await apiRequest(`/lab-test-types/${id}`, { method:'PUT', body: JSON.stringify({ name, unit, description }) });
        closeEditTypeModal();
        await loadData();
    }catch(err){
        console.error('[LabTech] Error updating type', err);
        showTypeModalAlert('lt_edit_type_alert', 'Update failed: '+(err.message||err), true);
    }
});

// --- Deactivate Test Type Modal ---
let LT_deactivateTargetId = null;

function openDeactivateModal(t){
    LT_deactivateTargetId = t.test_type_id;
    document.getElementById('lt_deactivate_type_name').textContent = t.name || 'this test type';
    hideTypeModalAlert('lt_deactivate_type_alert');
    document.getElementById('lt_deactivate_type_modal').style.display='block';
}
function closeDeactivateModal(){ LT_deactivateTargetId = null; document.getElementById('lt_deactivate_type_modal').style.display='none'; }

document.getElementById('lt_close_deactivate_type')?.addEventListener('click', closeDeactivateModal);
document.getElementById('lt_deactivate_type_cancel')?.addEventListener('click', closeDeactivateModal);

document.getElementById('lt_deactivate_type_confirm')?.addEventListener('click', async ()=>{
    if(LT_deactivateTargetId==null) return;
    console.log('[LabTech] Deactivate type', LT_deactivateTargetId);
    try{
        await apiRequest(`/lab-test-types/${LT_deactivateTargetId}`, { method:'DELETE' });
        closeDeactivateModal();
        await loadData();
    }catch(err){
        console.error('[LabTech] Error deactivating', err);
        showTypeModalAlert('lt_deactivate_type_alert', 'Deactivate failed: '+(err.message||err), true);
    }
});

document.getElementById('lt_create_type')?.addEventListener('click', createType);

async function viewRequest(id){ try{ const data = await apiRequest(`/lab-test-requests/${id}`, { method:'GET' }); alert(JSON.stringify(data, null, 2)); }catch(err){ console.error('[LabTech] Error fetching details', err); alert('Fetch failed: '+(err.message||err)); } }

// init
document.addEventListener('DOMContentLoaded', () => { loadData(); });