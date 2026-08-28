document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadUsers();
});

async function loadUsers() {
    try {
        const users = await apiRequest('/auth/get-all-users', { method: 'GET' });
        renderUsersTable(users);
    } catch (err) {
        console.error('Could not load users', err);
        alert('Could not load users');
    }
}

function renderUsersTable(users) {
    const body = document.getElementById('usersTableBody');
    body.innerHTML = '';
    users.forEach(u => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>#${String(u.user_id).padStart(3,'0')}</td>
            <td>${escapeHtml(u.name)}</td>
            <td>${escapeHtml(u.email)}</td>
            <td>${escapeHtml(u.phone_number || '')}</td>
            <td>${escapeHtml(u.role_name || '')}</td>
            <td>${escapeHtml(u.farm_name || '')}</td>
            <td>
                <button onclick='openUserModal(${JSON.stringify(u).replace(/'/g, "&apos;")})'>Edit</button>
                <button onclick='confirmDeleteUser(${u.user_id})'>Delete</button>
            </td>
        `;
        body.appendChild(tr);
    });
}

function openUserModal(user=null) {
    const overlay = document.getElementById('userModalOverlay');
    const form = document.getElementById('userForm');
    form.reset();
    document.getElementById('u_user_id').value = '';
    if (user && user.user_id) {
        document.getElementById('userModalTitle').textContent = 'Edit User';
        document.getElementById('u_user_id').value = user.user_id;
        document.getElementById('u_name').value = user.name || '';
        document.getElementById('u_email').value = user.email || '';
        document.getElementById('u_phone').value = user.phone_number || '';
        document.getElementById('u_role_name').value = user.role_name || '';
        document.getElementById('u_farm_name').value = user.farm_name || '';
    } else {
        document.getElementById('userModalTitle').textContent = 'Add User';
    }
    overlay.classList.add('open');
}

function closeUserModal() { document.getElementById('userModalOverlay').classList.remove('open'); }

async function handleUserSubmit(e) {
    e.preventDefault();
    const id = document.getElementById('u_user_id').value;
    const payload = {
        name: document.getElementById('u_name').value.trim(),
        email: document.getElementById('u_email').value.trim(),
        phone_number: document.getElementById('u_phone').value.trim(),
        role_name: document.getElementById('u_role_name').value.trim(),
        farm_name: document.getElementById('u_farm_name').value.trim(),
        password: document.getElementById('u_password').value,
    };

    try {
        if (id) {
            await apiRequest(`/auth/user/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
        } else {
            await apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(payload) });
        }
        closeUserModal();
        await loadUsers();
    } catch (err) {
        alert(err.message || 'Could not save user');
    }
}

async function confirmDeleteUser(id) {
    if (!confirm('Delete this user?')) return;
    try {
        await apiRequest(`/auth/user/${id}`, { method: 'DELETE' });
        await loadUsers();
    } catch (err) {
        alert(err.message || 'Could not delete user');
    }
}

function escapeHtml(str) {
    return String(str ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
