(function () {
  function getToken() {
    return localStorage.getItem('access_token') || localStorage.getItem('token') || null;
  }

  async function fetchWithAuth(url, opts = {}) {
    const token = getToken();
    if (!token) throw new Error('Not authenticated');
    opts.headers = Object.assign({}, opts.headers || {}, { Authorization: `Bearer ${token}` });
    const r = await fetch(url, opts);
    if (r.status === 401) throw new Error('Unauthorized');
    return r;
  }

  function showUserModal(user) {
    const existing = document.getElementById('userModalOverlay');
    if (existing) existing.remove();

    const overlay = document.createElement('div');
    overlay.id = 'userModalOverlay';
    Object.assign(overlay.style, {
      position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0,0,0,0.45)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 9999
    });

    const box = document.createElement('div');
    Object.assign(box.style, {
      background: '#fff', padding: '16px', borderRadius: '8px', width: '320px', boxShadow: '0 6px 24px rgba(0,0,0,0.25)', color: '#111'
    });

    const closeBtn = document.createElement('button');
    closeBtn.textContent = '×';
    Object.assign(closeBtn.style, { float: 'right', fontSize: '18px', border: 'none', background: 'transparent', cursor: 'pointer' });
    closeBtn.addEventListener('click', () => overlay.remove());
    box.appendChild(closeBtn);

    const title = document.createElement('h3');
    title.textContent = 'User Summary';
    Object.assign(title.style, { marginTop: '0', marginBottom: '8px' });
    box.appendChild(title);

    const list = document.createElement('div');
    const addRow = (k, v) => {
      const row = document.createElement('div');
      row.style.marginBottom = '6px';
      const key = document.createElement('strong');
      key.textContent = `${k}: `;
      const val = document.createElement('span');
      val.textContent = v ?? '';
      row.appendChild(key);
      row.appendChild(val);
      list.appendChild(row);
    };

    addRow('name', user.name);
    addRow('email', user.email);
    addRow('phone_number', user.phone_number);
    addRow('role_name', user.role_name);
    addRow('farm_name', user.farm_name);
    addRow('created_at', user.created_at);

    box.appendChild(list);

    const ok = document.createElement('button');
    ok.textContent = 'Close';
    Object.assign(ok.style, { marginTop: '12px', padding: '6px 12px', cursor: 'pointer' });
    ok.addEventListener('click', () => overlay.remove());
    box.appendChild(ok);

    overlay.appendChild(box);
    document.body.appendChild(overlay);
  }

  async function openProfilePopup(e) {
    if (e) e.preventDefault();
    try {
      const meRes = await fetchWithAuth('/auth/me');
      const me = await meRes.json();
      const userId = me.user_id;
      const summaryRes = await fetchWithAuth(`/auth/user/${userId}`);
      const summary = await summaryRes.json();
      const user = summary.user || me;
      showUserModal(user);
    } catch (err) {
      console.error(err);
      if (String(err).includes('Unauthorized')) alert('Unauthorized. Please login again.');
      else alert('Error fetching profile');
    }
  }

  document.addEventListener('click', function (e) {
    const target = e.target.closest && e.target.closest('.openProfileLink');
    if (target) openProfilePopup(e);
  });
})();
