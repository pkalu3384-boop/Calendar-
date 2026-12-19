(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const sun = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const moon = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    localStorage.setItem('calvora_theme', t);
    $('#themeBtn').innerHTML = t === 'dark' ? sun : moon;
  }
  applyTheme(document.documentElement.getAttribute('data-theme') || 'light');
  $('#themeBtn').onclick = () => {
    const cur = document.documentElement.getAttribute('data-theme') || 'light';
    applyTheme(cur === 'dark' ? 'light' : 'dark');
  };

  function showError(msg) {
    const box = $('#authErr');
    box.textContent = msg;
    box.hidden = !msg;
  }

  function setTab(mode) {
    showError('');
    const isLogin = mode === 'login';
    $('#tabLogin').classList.toggle('active', isLogin);
    $('#tabRegister').classList.toggle('active', !isLogin);
    $('#loginForm').hidden = !isLogin;
    $('#registerForm').hidden = isLogin;
  }
  $('#tabLogin').onclick = () => setTab('login');
  $('#tabRegister').onclick = () => setTab('register');

  $('#fillAdmin').onclick = () => {
    setTab('login');
    $('#liEmail').value = 'admin@calvora.local';
    $('#liPw').value = 'CalvoraDemo123!';
  };
  $('#fillStaff').onclick = () => {
    setTab('login');
    $('#liEmail').value = 'alex@calvora.local';
    $('#liPw').value = 'StaffDemo123!';
  };

  $('#loginForm').onsubmit = async (e) => {
    e.preventDefault();
    showError('');
    const btn = $('#liBtn');
    btn.disabled = true;
    try {
      const res = await fetch('/api/booking/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: $('#liEmail').value.trim(), password: $('#liPw').value }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Sign-in failed.');
      window.location.href = data.redirect || '/bookings';
    } catch (err) {
      showError(err.message);
      btn.disabled = false;
    }
  };

  $('#registerForm').onsubmit = async (e) => {
    e.preventDefault();
    showError('');
    const btn = $('#rgBtn');
    btn.disabled = true;
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
      const res = await fetch('/api/booking/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: $('#rgName').value.trim(),
          workspace_name: $('#rgWs').value.trim(),
          email: $('#rgEmail').value.trim(),
          password: $('#rgPw').value,
          timezone: tz,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Registration failed.');
      window.location.href = data.redirect || '/bookings';
    } catch (err) {
      showError(err.message);
      btn.disabled = false;
    }
  };
})();
