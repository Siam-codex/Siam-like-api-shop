(() => {
  const key = localStorage.getItem('siam_key');
  if (!key) { window.location.href = '/'; return; }

  const $ = id => document.getElementById(id);

  const els = {
    keyVal: $('keyVal'),
    limitVal: $('limitVal'),
    expiryVal: $('expiryVal'),
    dailyVal: $('dailyVal'),
    barTotal: $('barTotal'),
    barDaily: $('barDaily'),
    barTotalTxt: $('barTotalTxt'),
    barDailyTxt: $('barDailyTxt'),
    remainTxt: $('remainTxt'),
    uidInput: $('uidInput'),
    sendBtn: $('sendBtn'),
    sendErr: $('sendErr'),
    sendOk: $('sendOk'),
    histBody: $('histBody'),
    refreshHist: $('refreshHist'),
    logoutBtn: $('logoutBtn'),
    logoutBtn2: $('logoutBtn2'),
  };

  els.keyVal.textContent = key;

  const logout = () => {
    localStorage.removeItem('siam_key');
    window.location.href = '/';
  };
  els.logoutBtn.onclick = logout;
  els.logoutBtn2.onclick = logout;

  // -------- Render info --------------
  let expired = false;

  const renderInfo = (info) => {
    expired = !!info.expired;

    els.limitVal.textContent = info.total || '—';
    els.dailyVal.textContent = info.daily || '—';

    if (expired) {
      els.expiryVal.textContent = 'EXPIRED';
      els.expiryVal.classList.add('expired');
    } else {
      const days = info.days_left;
      const when = info.expiry_date || 'Lifetime';
      els.expiryVal.classList.remove('expired');
      if (when === 'Lifetime' || days === null || days === undefined) {
        els.expiryVal.textContent = 'Lifetime';
      } else {
        els.expiryVal.textContent = `${when} (${days} day${days === 1 ? '' : 's'} left)`;
        if (typeof days === 'number' && days <= 3) els.expiryVal.classList.add('warn');
      }
    }

    const tl = info.total_limit || 0, tu = info.total_used || 0;
    const dl = info.daily_limit || 0, du = info.daily_used || 0;

    const totalPct = tl ? Math.min(100, (tu / tl) * 100) : 0;
    const dailyPct = dl ? Math.min(100, (du / dl) * 100) : 0;
    els.barTotal.style.width = totalPct + '%';
    els.barDaily.style.width = dailyPct + '%';

    els.barTotalTxt.textContent = `${tu}/${tl}`;
    els.barDailyTxt.textContent = `${du}/${dl}`;

    els.remainTxt.textContent =
      `Remain Total: ${info.remain_total ?? (tl - tu)} • Remain Daily: ${info.remain_daily ?? (dl - du)}`;

    els.sendBtn.disabled = expired || (tu >= tl) || (du >= dl);
    if (expired) els.sendBtn.textContent = 'EXPIRED';
    else if (tu >= tl) els.sendBtn.textContent = 'TOTAL LIMIT REACHED';
    else if (du >= dl) els.sendBtn.textContent = 'DAILY LIMIT REACHED';
    else els.sendBtn.textContent = 'SEND 220 LIKES';
  };

  // -------- Fetch info ---------------
  const loadInfo = async () => {
    try {
      const r = await fetch('/api/info?key=' + encodeURIComponent(key));
      const data = await r.json();
      if (!r.ok) {
        if (r.status === 404) { logout(); return; }
        showSendError(data.error || 'Failed to load info');
        return;
      }
      renderInfo(data);
    } catch (e) {
      showSendError('Network error: ' + e.message);
    }
  };

  // -------- History ------------------
  const fmtStatus = (s) => {
    const ok = (s || '').toLowerCase() === 'success';
    return `<span class="${ok ? 'status-ok' : 'status-fail'}">${ok ? 'SUCCESS' : 'FAILED'}</span>`;
  };

  const loadHistory = async () => {
    try {
      const r = await fetch('/api/history?key=' + encodeURIComponent(key));
      const data = await r.json();
      if (!r.ok) {
        els.histBody.innerHTML = '<tr><td colspan="3" class="muted">Failed to load history</td></tr>';
        return;
      }
      const rows = (data.history || []);
      if (!rows.length) {
        els.histBody.innerHTML = '<tr><td colspan="3" class="muted">No history yet</td></tr>';
        return;
      }
      els.histBody.innerHTML = rows.map(x =>
        `<tr>
          <td class="mono">${escapeHtml(x.uid || '')}</td>
          <td class="mono small">${escapeHtml(x.time || '')}</td>
          <td>${fmtStatus(x.status)}</td>
        </tr>`
      ).join('');
    } catch {
      els.histBody.innerHTML = '<tr><td colspan="3" class="muted">Network error</td></tr>';
    }
  };

  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, c => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
  }[c]));

  // -------- Send like ----------------
  const showSendError = (msg) => {
    els.sendErr.textContent = msg || '';
    els.sendOk.textContent = '';
  };
  const showSendOk = (msg) => {
    els.sendErr.textContent = '';
    els.sendOk.textContent = msg || '';
  };

  const sendLike = async () => {
    const uid = els.uidInput.value.trim();
    els.sendErr.textContent = '';
    els.sendOk.textContent = '';

    if (!/^\d{6,12}$/.test(uid)) {
      showSendError('UID must be 6–12 digits');
      return;
    }

    els.sendBtn.disabled = true;
    const original = els.sendBtn.textContent;
    els.sendBtn.textContent = 'SENDING...';

    try {
      const r = await fetch('/api/send-like', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key, uid })
      });
      const data = await r.json().catch(() => ({}));

      if (!r.ok || data.error) {
        showSendError(data.error || ('Send failed (' + r.status + ')'));
      } else {
        const sent = data.likes_sent ?? 220;
        const nick = data.player_nickname ? ` • ${data.player_nickname}` : '';
        showSendOk(`✅ ${sent} likes sent to UID ${uid}${nick}`);
      }
      await loadInfo();
      await loadHistory();
    } catch (e) {
      showSendError('Network error: ' + e.message);
    } finally {
      els.sendBtn.disabled = expired;
      if (!expired) els.sendBtn.textContent = 'SEND 220 LIKES';
      else els.sendBtn.textContent = 'EXPIRED';
    }
  };

  els.sendBtn.onclick = sendLike;
  els.uidInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') sendLike();
  });
  els.refreshHist.onclick = loadHistory;

  // Boot
  loadInfo();
  loadHistory();
  setInterval(loadInfo, 30000);
})();