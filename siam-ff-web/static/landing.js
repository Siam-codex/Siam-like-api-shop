(() => {
  const modal     = document.getElementById('loginModal');
  const keyInput  = document.getElementById('keyInput');
  const loginBtn  = document.getElementById('loginBtn');
  const cancelBtn = document.getElementById('cancelLogin');
  const submitBtn = document.getElementById('submitLogin');
  const errBox    = document.getElementById('loginErr');

  const showModal = () => {
    modal.hidden = false;
    errBox.textContent = '';
    keyInput.value = '';
    setTimeout(() => keyInput.focus(), 30);
  };
  const hideModal = () => { modal.hidden = true; };

  // If user already has a valid stored key, offer direct dashboard access
  const stored = localStorage.getItem('siam_key');
  if (stored) {
    loginBtn.textContent = 'GO TO DASHBOARD';
    loginBtn.onclick = () => { window.location.href = '/dashboard'; };
  } else {
    loginBtn.onclick = showModal;
  }

  cancelBtn.onclick = hideModal;

  // Close on backdrop click
  modal.addEventListener('click', e => {
    if (e.target === modal) hideModal();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !modal.hidden) hideModal();
  });

  const doLogin = async () => {
    const key = keyInput.value.trim();
    errBox.textContent = '';
    if (!key) { errBox.textContent = 'Enter your key'; return; }

    submitBtn.disabled = true;
    submitBtn.textContent = 'CHECKING...';
    try {
      const resp = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key })
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        errBox.textContent = data.error || ('Login failed (' + resp.status + ')');
        return;
      }
      localStorage.setItem('siam_key', key);
      window.location.href = '/dashboard';
    } catch (e) {
      errBox.textContent = 'Network error: ' + e.message;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'CONTINUE';
    }
  };

  submitBtn.onclick = doLogin;
  keyInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') doLogin();
  });
})();