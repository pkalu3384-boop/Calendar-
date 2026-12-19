/* Calvora Calendar Booking SaaS SPA */
(function () {
  'use strict';

  const SVG = {
    overview: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/></svg>',
    calendar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    appointments: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>',
    events: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 15"/></svg>',
    customers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    staff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    'booking-page': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    billing: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>',
    settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/></svg>',
    sun: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>',
    moon: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
  };

  const NAV_LABELS = {
    overview: 'Overview',
    calendar: 'Calendar',
    appointments: 'Appointments',
    events: 'Event Types',
    customers: 'Customers',
    staff: 'Staff & Hours',
    'booking-page': 'Booking Page',
    billing: 'Billing & Plans',
    settings: 'Settings',
  };

  const DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const SHORT_DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  const MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  const state = {
    me: null,
    view: 'overview',
    calMode: 'month', // day | week | month
    calDate: todayISO(),
    calStaffFilter: '',
    dashboard: null,
    appointments: [],
    eventTypes: [],
    customers: [],
    staff: [],
    blockedDates: [],
    subscription: null,
    availUserId: '',
    apptFilters: { q: '', status: '', staff_id: '' },
    custSearch: '',
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  function parseISO(s) {
    const [y, m, d] = s.split('-').map(Number);
    return new Date(y, m - 1, d);
  }
  function toISO(d) {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  function addDays(iso, n) {
    const d = parseISO(iso);
    d.setDate(d.getDate() + n);
    return toISO(d);
  }
  function initials(name) {
    return (name || 'U').split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('');
  }
  function fmtDateShort(iso) {
    const d = parseISO(iso);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  }
  function fmtMoney(cents, currency = 'USD') {
    if (!cents) return 'Free';
    return `${currency === 'USD' ? '$' : currency + ' '}${(cents / 100).toFixed(cents % 100 === 0 ? 0 : 2)}`;
  }
  function fmtTimeAgo(ts) {
    const diff = Math.max(1, Math.floor(Date.now() / 1000) - ts);
    if (diff < 60) return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
  }
  function isAdmin() {
    return state.me && state.me.role === 'admin';
  }
  function originUrl(path) {
    return `${window.location.origin}${path}`;
  }

  let toastTimer = null;
  function toast(msg, kind = 'info') {
    const el = $('#toast');
    el.textContent = msg;
    el.className = `toast ${kind}`;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 3400);
  }

  async function api(url, opts = {}) {
    const init = {
      method: opts.method || 'GET',
      headers: opts.body ? { 'Content-Type': 'application/json' } : {},
      body: opts.body ? JSON.stringify(opts.body) : undefined,
      credentials: 'same-origin',
    };
    const res = await fetch(url, init);
    if (res.status === 401 && !url.includes('/auth/login')) {
      window.location.href = '/bookings/login';
      throw new Error('Unauthorized');
    }
    let data = {};
    const ct = res.headers.get('content-type') || '';
    if (ct.includes('application/json')) {
      data = await res.json();
    } else if (res.ok) {
      return await res.text();
    }
    if (!res.ok) {
      const err = new Error(data.detail || `Request failed (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  async function copyText(text, label = 'Link copied!') {
    try {
      await navigator.clipboard.writeText(text);
      toast(label, 'ok');
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      toast(label, 'ok');
    }
  }

  // Theme
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    localStorage.setItem('calvora_theme', t);
    $('#themeBtn').innerHTML = t === 'dark' ? SVG.sun : SVG.moon;
  }

  // Modal helpers
  function openModal(title, bodyHtml, footHtml = '', wide = false) {
    const root = $('#modalRoot');
    root.innerHTML = `
      <div class="modal-backdrop" id="modalBackdrop">
        <div class="modal" role="dialog" aria-modal="true" style="${wide ? 'max-width:700px' : ''}">
          <div class="modal-head">
            <h3>${esc(title)}</h3>
            <button class="icon-btn" id="modalCloseBtn" type="button" aria-label="Close modal">✕</button>
          </div>
          <div class="modal-body">${bodyHtml}</div>
          ${footHtml ? `<div class="modal-foot">${footHtml}</div>` : ''}
        </div>
      </div>
    `;
    $('#modalCloseBtn').onclick = closeModal;
    $('#modalBackdrop').addEventListener('click', (e) => {
      if (e.target.id === 'modalBackdrop') closeModal();
    });
  }
  function closeModal() {
    $('#modalRoot').innerHTML = '';
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
  });

  // Nav hydration
  function hydrateShell() {
    document.querySelectorAll('#nav .nav-btn').forEach((btn) => {
      const v = btn.dataset.view;
      btn.innerHTML = `${SVG[v] || ''}<span>${NAV_LABELS[v]}</span>`;
      btn.onclick = () => switchView(v);
    });
    $('#themeBtn').onclick = () => {
      const cur = document.documentElement.getAttribute('data-theme') || 'light';
      applyTheme(cur === 'dark' ? 'light' : 'dark');
    };
    applyTheme(document.documentElement.getAttribute('data-theme') || 'light');

    $('#menuBtn').onclick = () => {
      $('#sidebar').classList.add('open');
      $('#scrim').classList.add('open');
    };
    const closeNav = () => {
      $('#sidebar').classList.remove('open');
      $('#scrim').classList.remove('open');
    };
    $('#closeNav').onclick = closeNav;
    $('#scrim').onclick = closeNav;

    $('#logoutBtn').onclick = async () => {
      await api('/api/booking/auth/logout', { method: 'POST', body: {} });
      window.location.href = '/bookings/login';
    };
    $('#quickBookBtn').onclick = () => openAppointmentModal();
  }

  function updateHeaderFromMe() {
    if (!state.me) return;
    $('#wsName').textContent = state.me.workspace.name;
    $('#wsPlanLabel').textContent = `${state.me.plan_details.name} Plan`;
    $('#userName').textContent = state.me.name;
    $('#userRole').textContent = state.me.role;
    const av = $('#userAvatar');
    av.textContent = initials(state.me.name);
    av.style.background = state.me.avatar_color || '#234E4B';
    $('#openPublicBtn').href = `/book/${state.me.workspace.slug}`;
  }

  async function loadCore() {
    const [me, evRes, stRes, custRes] = await Promise.all([
      api('/api/booking/auth/me'),
      api('/api/booking/event-types'),
      api('/api/booking/staff'),
      api('/api/booking/customers'),
    ]);
    state.me = me;
    state.eventTypes = evRes.event_types;
    state.staff = stRes.staff;
    state.customers = custRes.customers;
    if (!state.availUserId) state.availUserId = me.id;
    updateHeaderFromMe();
  }

  async function switchView(view) {
    state.view = view;
    $('#sidebar').classList.remove('open');
    $('#scrim').classList.remove('open');
    document.querySelectorAll('#nav .nav-btn').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
    $('#breadcrumb').innerHTML = `Calvora / <strong>${esc(NAV_LABELS[view] || view)}</strong>`;
    await render();
  }

  async function render() {
    const C = $('#content');
    try {
      if (state.view === 'overview') await renderOverview(C);
      else if (state.view === 'calendar') await renderCalendarView(C);
      else if (state.view === 'appointments') await renderAppointmentsView(C);
      else if (state.view === 'events') await renderEventsView(C);
      else if (state.view === 'customers') await renderCustomersView(C);
      else if (state.view === 'staff') await renderStaffView(C);
      else if (state.view === 'booking-page') await renderBookingPageView(C);
      else if (state.view === 'billing') await renderBillingView(C);
      else if (state.view === 'settings') await renderSettingsView(C);
    } catch (err) {
      C.innerHTML = `<div class="banner error">${esc(err.message)}</div>`;
    }
  }

  // ---------------------------------------------------------------------------
  // Calendar Grid Builder (shared between Overview & Calendar views)
  // ---------------------------------------------------------------------------
  function calendarDateRange() {
    const d = parseISO(state.calDate);
    if (state.calMode === 'day') return [state.calDate, state.calDate];
    if (state.calMode === 'week') {
      const wd = (d.getDay() + 6) % 7; // Mon=0
      const start = addDays(state.calDate, -wd);
      return [start, addDays(start, 6)];
    }
    const first = new Date(d.getFullYear(), d.getMonth(), 1);
    const startWd = (first.getDay() + 6) % 7;
    const gridStart = new Date(first);
    gridStart.setDate(first.getDate() - startWd);
    const gridEnd = new Date(gridStart);
    gridEnd.setDate(gridStart.getDate() + 41);
    return [toISO(gridStart), toISO(gridEnd)];
  }

  function shiftCalendar(dir) {
    const d = parseISO(state.calDate);
    if (state.calMode === 'day') d.setDate(d.getDate() + dir);
    else if (state.calMode === 'week') d.setDate(d.getDate() + dir * 7);
    else d.setMonth(d.getMonth() + dir);
    state.calDate = toISO(d);
    render();
  }

  function calendarLabel() {
    const d = parseISO(state.calDate);
    if (state.calMode === 'day') {
      return d.toLocaleDateString(undefined, { weekday: 'short', month: 'long', day: 'numeric', year: 'numeric' });
    }
    if (state.calMode === 'week') {
      const [s, e] = calendarDateRange();
      return `${fmtDateShort(s).replace(/, \d{4}/, '')} – ${fmtDateShort(e)}`;
    }
    return `${MONTH_NAMES[d.getMonth()]} ${d.getFullYear()}`;
  }

  function buildCalendarHtml(appts, compact = false) {
    const today = todayISO();
    const byDate = {};
    for (const a of appts) {
      if (!byDate[a.date_str]) byDate[a.date_str] = [];
      byDate[a.date_str].push(a);
    }

    const staffOptions = isAdmin()
      ? `<select id="calStaffSel" style="width:auto;min-width:150px">
           <option value="">All staff</option>
           ${state.staff.map((s) => `<option value="${s.id}" ${state.calStaffFilter === s.id ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}
         </select>`
      : '';

    const toolbar = `
      <div class="cal-toolbar">
        <div class="btn-group">
          <button class="btn btn-sm" id="calPrev" type="button">‹</button>
          <button class="btn btn-sm" id="calToday" type="button">Today</button>
          <button class="btn btn-sm" id="calNext" type="button">›</button>
          <span class="cal-title" style="margin-left:6px">${esc(calendarLabel())}</span>
        </div>
        <div class="btn-group">
          ${staffOptions}
          <div class="seg" role="tablist" aria-label="Calendar view mode">
            ${['day', 'week', 'month'].map((m) => `<button type="button" data-calmode="${m}" class="${state.calMode === m ? 'active' : ''}">${m[0].toUpperCase() + m.slice(1)}</button>`).join('')}
          </div>
        </div>
      </div>
    `;

    let body = '';
    if (state.calMode === 'month') {
      const [gridStart] = calendarDateRange();
      const curMonth = parseISO(state.calDate).getMonth();
      const cells = [];
      for (let i = 0; i < 42; i++) {
        const iso = addDays(gridStart, i);
        const dt = parseISO(iso);
        const dayAppts = byDate[iso] || [];
        const maxShow = compact ? 2 : 3;
        const pills = dayAppts.slice(0, maxShow).map((a) => `
          <div class="cal-pill ${a.status === 'cancelled' ? 'cancelled' : ''}" data-appt="${a.id}" style="border-left-color:${esc(a.event_color || '#234E4B')}">
            ${esc(a.start_time)} ${esc(a.customer_name || a.event_name || '')}
          </div>
        `).join('');
        const more = dayAppts.length > maxShow ? `<div class="cal-more">+${dayAppts.length - maxShow} more</div>` : '';
        cells.push(`
          <div class="cal-day-cell ${dt.getMonth() !== curMonth ? 'other-month' : ''} ${iso === today ? 'today' : ''}" data-day="${iso}" style="${compact ? 'min-height:82px' : ''}">
            <div class="day-num">${dt.getDate()}</div>
            ${pills}${more}
          </div>
        `);
      }
      body = `
        <div class="cal-month-wrap">
          <div class="cal-weekdays">${SHORT_DAYS.map((d) => `<div>${d}</div>`).join('')}</div>
          <div class="cal-month-grid">${cells.join('')}</div>
        </div>
      `;
    } else if (state.calMode === 'week') {
      const [wStart] = calendarDateRange();
      const days = Array.from({ length: 7 }, (_, i) => addDays(wStart, i));
      const hours = Array.from({ length: 13 }, (_, i) => i + 7); // 07:00 - 19:00
      let html = `<div class="cal-time-wrap"><div class="cal-week-grid"><div class="time-col-head">Time</div>`;
      for (const iso of days) {
        const d = parseISO(iso);
        html += `<div class="time-col-head ${iso === today ? 'today' : ''}">${SHORT_DAYS[(d.getDay() + 6) % 7]} ${d.getDate()}</div>`;
      }
      for (const hr of hours) {
        const hh = `${String(hr).padStart(2, '0')}:00`;
        html += `<div class="time-slot-label">${hh}</div>`;
        for (const iso of days) {
          const evs = (byDate[iso] || []).filter((a) => parseInt(a.start_time.split(':')[0], 10) === hr);
          html += `<div class="time-cell" data-day="${iso}" data-time="${hh}">` +
            evs.map((a) => `<button type="button" class="time-event" data-appt="${a.id}" style="border-left-color:${esc(a.event_color || '#234E4B')};${a.status === 'cancelled' ? 'opacity:.5;text-decoration:line-through' : ''}">${esc(a.start_time)} ${esc(a.customer_name || a.event_name || '')}</button>`).join('') +
            `</div>`;
        }
      }
      html += `</div></div>`;
      body = html;
    } else {
      const iso = state.calDate;
      const hours = Array.from({ length: 14 }, (_, i) => i + 7);
      let html = `<div class="cal-time-wrap"><div class="cal-day-grid"><div class="time-col-head">Time</div><div class="time-col-head ${iso === today ? 'today' : ''}">${esc(fmtDateShort(iso))}</div>`;
      for (const hr of hours) {
        const hh = `${String(hr).padStart(2, '0')}:00`;
        const evs = (byDate[iso] || []).filter((a) => parseInt(a.start_time.split(':')[0], 10) === hr);
        html += `<div class="time-slot-label">${hh}</div><div class="time-cell" data-day="${iso}" data-time="${hh}">` +
          evs.map((a) => `<button type="button" class="time-event" data-appt="${a.id}" style="border-left-color:${esc(a.event_color || '#234E4B')};padding:6px 10px;font-size:12.5px">
            <strong>${esc(a.start_time)}–${esc(a.end_time)}</strong> · ${esc(a.customer_name || '')} (${esc(a.event_name || 'Appointment')}) — ${esc(a.staff_name || '')}
          </button>`).join('') +
          `</div>`;
      }
      html += `</div></div>`;
      body = html;
    }

    return toolbar + body;
  }

  function wireCalendarEvents(container) {
    $('#calPrev', container)?.addEventListener('click', () => shiftCalendar(-1));
    $('#calNext', container)?.addEventListener('click', () => shiftCalendar(1));
    $('#calToday', container)?.addEventListener('click', () => { state.calDate = todayISO(); render(); });
    $('#calStaffSel', container)?.addEventListener('change', (e) => { state.calStaffFilter = e.target.value; render(); });
    container.querySelectorAll('[data-calmode]').forEach((b) => {
      b.onclick = () => { state.calMode = b.dataset.calmode; render(); };
    });
    container.querySelectorAll('[data-appt]').forEach((el) => {
      el.onclick = (e) => {
        e.stopPropagation();
        openAppointmentDetail(el.dataset.appt);
      };
    });
    container.querySelectorAll('[data-day]').forEach((cell) => {
      cell.onclick = (e) => {
        if (e.target.closest('[data-appt]')) return;
        openAppointmentModal({ date_str: cell.dataset.day, start_time: cell.dataset.time || '10:00' });
      };
    });
  }

  // ---------------------------------------------------------------------------
  // 1. Overview Dashboard
  // ---------------------------------------------------------------------------
  async function renderOverview(C) {
    const [rStart, rEnd] = calendarDateRange();
    const q = new URLSearchParams({ start: rStart, end: rEnd });
    if (state.calStaffFilter) q.set('staff_id', state.calStaffFilter);

    const [dash, apptsRes] = await Promise.all([
      api(`/api/booking/dashboard?date=${todayISO()}`),
      api(`/api/booking/appointments?${q.toString()}`),
    ]);
    state.dashboard = dash;
    const k = dash.kpis;
    const u = dash.usage;
    const p = dash.plan;
    const pctBookings = p.max_monthly_bookings > 10000 ? 0 : Math.min(100, Math.round((u.monthly_bookings / p.max_monthly_bookings) * 100));

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Welcome back, ${esc(state.me.name.split(' ')[0])}</h1>
          <p>Here is what is scheduled across ${esc(state.me.workspace.name)} today.</p>
        </div>
        <div class="btn-group">
          <button class="btn" id="ovCopyLink" type="button">Copy Booking Link</button>
          <button class="btn btn-primary" id="ovNewBtn" type="button">+ New Appointment</button>
        </div>
      </div>

      ${pctBookings >= 80 ? `
        <div class="banner warn">
          <span><strong>Plan usage alert:</strong> You have used ${u.monthly_bookings} of ${p.max_monthly_bookings} monthly bookings on the ${esc(p.name)} plan.</span>
          <button class="btn btn-sm btn-accent" id="ovUpgradeBtn" type="button">Manage Plan</button>
        </div>` : ''}

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Total Bookings <span>${SVG.appointments}</span></div>
          <div class="kpi-val">${k.total_bookings}</div>
          <div class="kpi-sub">${k.confirmed} confirmed · ${k.pending} pending · ${k.cancelled} cancelled</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Available Slots Today <span>${SVG.events}</span></div>
          <div class="kpi-val">${k.available_slots_today}</div>
          <div class="kpi-sub">Based on your active working hours</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Total Customers <span>${SVG.customers}</span></div>
          <div class="kpi-val">${k.customers}</div>
          <div class="kpi-sub">Stored in your workspace CRM</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Booked Value (Month) <span>${SVG.billing}</span></div>
          <div class="kpi-val">${k.monthly_revenue_cents ? fmtMoney(k.monthly_revenue_cents) : '$0'}</div>
          <div class="kpi-sub">${u.monthly_bookings}${p.max_monthly_bookings > 10000 ? '' : ' / ' + p.max_monthly_bookings} monthly bookings</div>
        </div>
      </div>

      <div class="grid-main">
        <div class="card">
          <div class="card-head">
            <h2>Schedule Calendar</h2>
            <button class="btn btn-sm" id="ovFullCal" type="button">Full Calendar →</button>
          </div>
          <div id="ovCalMount">${buildCalendarHtml(apptsRes.appointments, true)}</div>
        </div>

        <div style="display:grid;gap:20px">
          <div class="card">
            <div class="card-head">
              <h3>Upcoming Appointments</h3>
              <button class="btn btn-sm" id="ovSeeAll" type="button">View all</button>
            </div>
            ${dash.upcoming.length ? `
              <div class="list-stack">
                ${dash.upcoming.slice(0, 5).map((a) => `
                  <div class="list-item" style="cursor:pointer" data-ov-appt="${a.id}">
                    <div class="list-item-main">
                      <strong>${esc(a.customer_name || 'Guest')} · ${esc(a.event_name || 'Appointment')}</strong>
                      <span>${esc(fmtDateShort(a.date_str))} at ${esc(a.start_time)}–${esc(a.end_time)} · ${esc(a.staff_name || '')}</span>
                    </div>
                    <span class="badge ${esc(a.status)}">${esc(a.status)}</span>
                  </div>
                `).join('')}
              </div>
            ` : `<div class="empty-state"><strong>No upcoming bookings</strong>Create one or share your public booking link.</div>`}
          </div>

          <div class="card">
            <div class="card-head"><h3>Available Slots Today</h3></div>
            ${dash.available_slots_today.length ? `
              <div class="slot-grid">
                ${dash.available_slots_today.map((s) => `<button type="button" class="slot-chip" data-quick-slot="${esc(s.start)}">${esc(s.start)}</button>`).join('')}
              </div>
            ` : `<div class="empty-state" style="padding:18px">No open slots left for today.</div>`}
          </div>

          <div class="card">
            <div class="card-head"><h3>Recent Customer Activity</h3></div>
            ${dash.activity.length ? dash.activity.slice(0, 6).map((act) => `
              <div class="feed-item">
                <div class="feed-dot"></div>
                <div>
                  <div class="feed-text"><strong>${esc(act.actor)}</strong> — ${esc(act.message)}</div>
                  <div class="feed-meta">${esc(fmtTimeAgo(act.created_at))}</div>
                </div>
              </div>
            `).join('') : `<div class="empty-state" style="padding:18px">Activity will appear here as bookings happen.</div>`}
          </div>
        </div>
      </div>
    `;

    wireCalendarEvents($('#ovCalMount'));
    $('#ovCopyLink').onclick = () => copyText(originUrl(`/book/${state.me.workspace.slug}`), 'Public booking link copied!');
    $('#ovNewBtn').onclick = () => openAppointmentModal();
    $('#ovFullCal').onclick = () => switchView('calendar');
    $('#ovSeeAll').onclick = () => switchView('appointments');
    $('#ovUpgradeBtn')?.addEventListener('click', () => switchView('billing'));
    C.querySelectorAll('[data-ov-appt]').forEach((el) => el.onclick = () => openAppointmentDetail(el.dataset.ovAppt));
    C.querySelectorAll('[data-quick-slot]').forEach((b) => b.onclick = () => openAppointmentModal({ date_str: todayISO(), start_time: b.dataset.quickSlot }));
  }

  // ---------------------------------------------------------------------------
  // 2. Full Calendar View
  // ---------------------------------------------------------------------------
  async function renderCalendarView(C) {
    const [rStart, rEnd] = calendarDateRange();
    const q = new URLSearchParams({ start: rStart, end: rEnd });
    if (state.calStaffFilter) q.set('staff_id', state.calStaffFilter);
    const res = await api(`/api/booking/appointments?${q.toString()}`);

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Calendar</h1>
          <p>Click any date or time slot to book, or click an appointment to edit or reschedule.</p>
        </div>
        <div class="btn-group">
          <button class="btn" id="calRefresh" type="button">Refresh</button>
          <button class="btn btn-primary" id="calNewBtn" type="button">+ New Appointment</button>
        </div>
      </div>
      <div class="card">
        <div id="calMainMount">${buildCalendarHtml(res.appointments, false)}</div>
      </div>
    `;
    wireCalendarEvents($('#calMainMount'));
    $('#calRefresh').onclick = () => render();
    $('#calNewBtn').onclick = () => openAppointmentModal({ date_str: state.calDate });
  }

  // ---------------------------------------------------------------------------
  // 3. Appointments Management Table
  // ---------------------------------------------------------------------------
  async function renderAppointmentsView(C) {
    const params = new URLSearchParams();
    if (state.apptFilters.q) params.set('q', state.apptFilters.q);
    if (state.apptFilters.status) params.set('status', state.apptFilters.status);
    if (state.apptFilters.staff_id) params.set('staff_id', state.apptFilters.staff_id);
    const res = await api(`/api/booking/appointments?${params.toString()}`);
    state.appointments = res.appointments;
    const canCsv = state.me.plan_details.csv_export;

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Appointments</h1>
          <p>Manage, reschedule, export, and track all scheduled bookings.</p>
        </div>
        <div class="btn-group">
          <button class="btn" id="exportCsvBtn" type="button">${canCsv ? 'Export CSV' : 'Export CSV (Basic+)'}</button>
          <button class="btn btn-primary" id="apptNewBtn" type="button">+ New Appointment</button>
        </div>
      </div>
      <div class="card">
        <div class="filter-bar">
          <input class="search-input" id="apptSearch" type="search" placeholder="Search customer, code, email, event..." value="${esc(state.apptFilters.q)}">
          <select id="apptStatus">
            <option value="">All statuses</option>
            ${['confirmed', 'pending', 'completed', 'cancelled', 'no_show'].map((s) => `<option value="${s}" ${state.apptFilters.status === s ? 'selected' : ''}>${s.replace('_', ' ')}</option>`).join('')}
          </select>
          ${isAdmin() ? `
            <select id="apptStaff">
              <option value="">All staff</option>
              ${state.staff.map((s) => `<option value="${s.id}" ${state.apptFilters.staff_id === s.id ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}
            </select>
          ` : ''}
          <button class="btn btn-sm" id="apptApply" type="button">Filter</button>
        </div>
        <div class="table-wrap">
          ${res.appointments.length ? `
            <table>
              <thead>
                <tr>
                  <th>Code / Event</th>
                  <th>Customer</th>
                  <th>Date & Time</th>
                  <th>Host</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${res.appointments.map((a) => `
                  <tr>
                    <td>
                      <div class="cell-primary">${esc(a.event_name || 'Appointment')}</div>
                      <div class="cell-sub">${esc(a.code)} · ${a.duration_min} min · ${esc(a.source)}</div>
                    </td>
                    <td>
                      <div class="cell-primary">${esc(a.customer_name || '—')}</div>
                      <div class="cell-sub">${esc(a.customer_email || '')}</div>
                    </td>
                    <td>
                      <div class="cell-primary">${esc(fmtDateShort(a.date_str))}</div>
                      <div class="cell-sub">${esc(a.start_time)} – ${esc(a.end_time)}</div>
                    </td>
                    <td>${esc(a.staff_name || '—')}</td>
                    <td><span class="badge ${esc(a.status)}">${esc(a.status.replace('_', ' '))}</span></td>
                    <td>
                      <div class="btn-group">
                        <button class="btn btn-sm" data-open-appt="${a.id}" type="button">Manage</button>
                        <button class="btn btn-sm" data-resched-appt="${a.id}" type="button">Reschedule</button>
                        <a class="btn btn-sm" href="/api/booking/appointments/${a.id}/ics">.ics</a>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          ` : `<div class="empty-state"><strong>No matching appointments</strong>Try clearing filters or create a new booking.</div>`}
        </div>
      </div>
    `;

    const applyFilter = () => {
      state.apptFilters.q = $('#apptSearch').value.trim();
      state.apptFilters.status = $('#apptStatus').value;
      if ($('#apptStaff')) state.apptFilters.staff_id = $('#apptStaff').value;
      render();
    };
    $('#apptApply').onclick = applyFilter;
    $('#apptSearch').onkeydown = (e) => { if (e.key === 'Enter') applyFilter(); };
    $('#apptStatus').onchange = applyFilter;
    $('#apptStaff')?.addEventListener('change', applyFilter);
    $('#apptNewBtn').onclick = () => openAppointmentModal();
    $('#exportCsvBtn').onclick = () => {
      if (!canCsv) {
        toast('CSV export requires Basic or Premium plan.', 'error');
        switchView('billing');
        return;
      }
      window.location.href = '/api/booking/appointments/export/csv';
    };
    C.querySelectorAll('[data-open-appt]').forEach((b) => b.onclick = () => openAppointmentDetail(b.dataset.openAppt));
    C.querySelectorAll('[data-resched-appt]').forEach((b) => b.onclick = () => openRescheduleModal(b.dataset.reschedAppt));
  }

  // ---------------------------------------------------------------------------
  // 4. Event Types
  // ---------------------------------------------------------------------------
  async function renderEventsView(C) {
    const res = await api('/api/booking/event-types');
    state.eventTypes = res.event_types;
    const limitLabel = res.limit > 10000 ? 'Unlimited' : `${res.event_types.length} / ${res.limit}`;

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Event Types</h1>
          <p>Configure bookable services, durations, buffers, and shareable links (${esc(limitLabel)} used).</p>
        </div>
        ${isAdmin() ? `<button class="btn btn-primary" id="newEvBtn" type="button">+ New Event Type</button>` : `<span class="badge neutral">Read-only (Admin manages event types)</span>`}
      </div>
      <div class="grid-3">
        ${res.event_types.map((ev) => {
          const pubLink = originUrl(`/book/${state.me.workspace.slug}/${ev.slug}`);
          return `
            <div class="event-card">
              <div class="event-stripe" style="background:${esc(ev.color)}"></div>
              <div class="event-body">
                <div style="display:flex;justify-content:space-between;align-items:start;gap:8px">
                  <h3>${esc(ev.name)}</h3>
                  <span class="badge ${ev.active ? 'active' : 'neutral'}">${ev.active ? 'Active' : 'Hidden'}</span>
                </div>
                <p>${esc(ev.description || 'No description provided.')}</p>
                <div class="event-meta">
                  <span>⏱ ${ev.duration_min} min</span>
                  <span>🛡 ${ev.buffer_min}m buffer</span>
                  <span>📍 ${esc(ev.location || 'TBD')}</span>
                  <span>💵 ${esc(fmtMoney(ev.price_cents, ev.currency))}</span>
                </div>
              </div>
              <div class="event-foot">
                <div class="btn-group">
                  <button class="btn btn-sm" data-copy-ev="${esc(pubLink)}" type="button">Copy Link</button>
                  <a class="btn btn-sm" href="/book/${esc(state.me.workspace.slug)}/${esc(ev.slug)}" target="_blank" rel="noopener">Preview</a>
                </div>
                ${isAdmin() ? `
                  <div class="btn-group">
                    <button class="btn btn-sm" data-edit-ev="${ev.id}" type="button">Edit</button>
                    <button class="btn btn-sm btn-danger" data-del-ev="${ev.id}" type="button">Delete</button>
                  </div>
                ` : ''}
              </div>
            </div>
          `;
        }).join('')}
      </div>
      ${!res.event_types.length ? `<div class="empty-state"><strong>No event types yet</strong>Create your first meeting type to start accepting bookings.</div>` : ''}
    `;

    $('#newEvBtn')?.addEventListener('click', () => openEventTypeModal());
    C.querySelectorAll('[data-copy-ev]').forEach((b) => b.onclick = () => copyText(b.dataset.copyEv, 'Event booking link copied!'));
    C.querySelectorAll('[data-edit-ev]').forEach((b) => b.onclick = () => openEventTypeModal(state.eventTypes.find((x) => x.id === b.dataset.editEv)));
    C.querySelectorAll('[data-del-ev]').forEach((b) => b.onclick = async () => {
      if (!confirm('Delete this event type? Existing bookings will be preserved.')) return;
      await api(`/api/booking/event-types/${b.dataset.delEv}`, { method: 'DELETE' });
      toast('Event type deleted.', 'ok');
      await loadCore();
      render();
    });
  }

  // ---------------------------------------------------------------------------
  // 5. Customers CRM
  // ---------------------------------------------------------------------------
  async function renderCustomersView(C) {
    const q = state.custSearch ? `?q=${encodeURIComponent(state.custSearch)}` : '';
    const res = await api(`/api/booking/customers${q}`);
    state.customers = res.customers;

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Customers</h1>
          <p>Contact directory, notes, tags, and complete booking history.</p>
        </div>
        <button class="btn btn-primary" id="newCustBtn" type="button">+ Add Customer</button>
      </div>
      <div class="card">
        <div class="filter-bar">
          <input class="search-input" id="custSearchInput" type="search" placeholder="Search by name, email, phone, company, or tag..." value="${esc(state.custSearch)}">
          <button class="btn btn-sm" id="custSearchBtn" type="button">Search</button>
        </div>
        <div class="table-wrap">
          ${res.customers.length ? `
            <table>
              <thead>
                <tr>
                  <th>Customer</th>
                  <th>Contact</th>
                  <th>Company</th>
                  <th>Tags</th>
                  <th>Bookings</th>
                  <th>Last Visit</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${res.customers.map((c) => `
                  <tr>
                    <td>
                      <div style="display:flex;align-items:center;gap:10px">
                        <div class="avatar" style="background:#234E4B;width:32px;height:32px">${esc(initials(c.name))}</div>
                        <div>
                          <div class="cell-primary">${esc(c.name)}</div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <div class="cell-primary" style="font-weight:500">${esc(c.email)}</div>
                      <div class="cell-sub">${esc(c.phone || '—')}</div>
                    </td>
                    <td>${esc(c.company || '—')}</td>
                    <td>${(c.tags || '').split(',').filter(Boolean).map((t) => `<span class="badge brand" style="margin-right:4px">${esc(t.trim())}</span>`).join('') || '—'}</td>
                    <td><strong>${c.booking_count}</strong></td>
                    <td>${c.last_booking_date ? esc(fmtDateShort(c.last_booking_date)) : '—'}</td>
                    <td>
                      <div class="btn-group">
                        <button class="btn btn-sm" data-view-cust="${c.id}" type="button">Profile & History</button>
                        <button class="btn btn-sm" data-book-cust="${c.id}" type="button">Book</button>
                      </div>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          ` : `<div class="empty-state"><strong>No customers found</strong>Add a customer manually or wait for online bookings.</div>`}
        </div>
      </div>
    `;

    const doSearch = () => {
      state.custSearch = $('#custSearchInput').value.trim();
      render();
    };
    $('#custSearchBtn').onclick = doSearch;
    $('#custSearchInput').onkeydown = (e) => { if (e.key === 'Enter') doSearch(); };
    $('#newCustBtn').onclick = () => openCustomerModal();
    C.querySelectorAll('[data-view-cust]').forEach((b) => b.onclick = () => openCustomerDetail(b.dataset.viewCust));
    C.querySelectorAll('[data-book-cust]').forEach((b) => b.onclick = () => openAppointmentModal({ customer_id: b.dataset.bookCust }));
  }

  // ---------------------------------------------------------------------------
  // 6. Staff & Availability Hours
  // ---------------------------------------------------------------------------
  async function renderStaffView(C) {
    const targetUid = isAdmin() ? (state.availUserId || state.me.id) : state.me.id;
    const [stRes, availRes, blockRes] = await Promise.all([
      api('/api/booking/staff'),
      api(`/api/booking/availability?user_id=${encodeURIComponent(targetUid)}`),
      api(`/api/booking/blocked-dates`),
    ]);
    state.staff = stRes.staff;
    state.blockedDates = blockRes.blocked_dates;
    const limitLabel = stRes.limit > 10000 ? 'Unlimited' : `${stRes.staff.filter((s) => s.active).length} / ${stRes.limit}`;
    const canBlock = state.me.plan_details.blocked_dates;

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Staff & Availability</h1>
          <p>Manage team members (${esc(limitLabel)} active seats), weekly hours, and blocked dates.</p>
        </div>
        ${isAdmin() ? `<button class="btn btn-primary" id="addStaffBtn" type="button">+ Add Staff Member</button>` : ''}
      </div>

      <div class="grid-main">
        <div style="display:grid;gap:20px">
          <div class="card">
            <div class="card-head">
              <h2>Team Members</h2>
            </div>
            <div class="list-stack">
              ${stRes.staff.map((s) => `
                <div class="list-item">
                  <div class="avatar" style="background:${esc(s.avatar_color)}">${esc(initials(s.name))}</div>
                  <div class="list-item-main">
                    <strong>${esc(s.name)} <span class="badge ${s.role === 'admin' ? 'accent' : 'brand'}" style="margin-left:6px">${esc(s.role)}</span> ${!s.active ? '<span class="badge cancelled">inactive</span>' : ''}</strong>
                    <span>${esc(s.title || 'Team Member')} · ${esc(s.email)} · ${s.booking_count} bookings</span>
                  </div>
                  ${isAdmin() ? `
                    <div class="btn-group">
                      <button class="btn btn-sm" data-hours-for="${s.id}" type="button">Hours</button>
                      <button class="btn btn-sm" data-edit-staff="${s.id}" type="button">Edit</button>
                      ${s.id !== state.me.id ? `<button class="btn btn-sm btn-danger" data-del-staff="${s.id}" type="button">Remove</button>` : ''}
                    </div>
                  ` : ''}
                </div>
              `).join('')}
            </div>
          </div>

          <div class="card">
            <div class="card-head">
              <h3>Blocked Dates & Time Off</h3>
              ${!canBlock ? `<span class="badge warn">Basic+ feature</span>` : ''}
            </div>
            ${canBlock ? `
              <form id="blockForm" class="filter-bar">
                <input type="date" id="blkDate" required value="${todayISO()}">
                <input type="time" id="blkStart" placeholder="Start (optional)">
                <input type="time" id="blkEnd" placeholder="End (optional)">
                <input type="text" id="blkReason" placeholder="Reason (Holiday, Lunch, Leave...)" style="flex:1;min-width:160px">
                <button class="btn btn-primary btn-sm" type="submit">Add Block</button>
              </form>
              <small class="cell-sub" style="display:block;margin-bottom:12px">Leave start & end time empty to block the entire day.</small>
            ` : `<div class="banner warn">Upgrade to Basic or Premium to block holidays, vacations, and partial-day time off. <button class="btn btn-sm" id="blkUpgrade" type="button">View Plans</button></div>`}
            <div class="list-stack">
              ${blockRes.blocked_dates.length ? blockRes.blocked_dates.map((b) => `
                <div class="list-item">
                  <div class="list-item-main">
                    <strong>${esc(fmtDateShort(b.date_str))} ${b.start_time ? `· ${esc(b.start_time)}–${esc(b.end_time)}` : '· All day'}</strong>
                    <span>${esc(b.staff_name || 'Whole workspace')} — ${esc(b.reason || 'Unavailable')}</span>
                  </div>
                  <button class="btn btn-sm btn-danger" data-del-blk="${b.id}" type="button">Remove</button>
                </div>
              `).join('') : `<div class="empty-state" style="padding:18px">No blocked dates scheduled.</div>`}
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <h3>Weekly Working Hours</h3>
            ${isAdmin() ? `
              <select id="availStaffSel" style="width:auto;min-width:150px">
                ${stRes.staff.map((s) => `<option value="${s.id}" ${targetUid === s.id ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}
              </select>
            ` : ''}
          </div>
          <form id="availForm">
            ${DAY_NAMES.map((dn, idx) => {
              const row = availRes.days.find((d) => d.weekday === idx) || { weekday: idx, enabled: idx < 5 ? 1 : 0, start_time: '09:00', end_time: '17:00' };
              return `
                <div class="avail-row">
                  <label class="avail-day" style="margin:0"><input type="checkbox" data-wd-en="${idx}" ${row.enabled ? 'checked' : ''}> ${dn}</label>
                  <input type="time" data-wd-st="${idx}" value="${esc(row.start_time)}">
                  <span class="avail-sep">to</span>
                  <input type="time" data-wd-et="${idx}" value="${esc(row.end_time)}">
                </div>
              `;
            }).join('')}
            <div style="margin-top:16px;display:flex;justify-content:flex-end">
              <button class="btn btn-primary" type="submit">Save Working Hours</button>
            </div>
          </form>
        </div>
      </div>
    `;

    $('#addStaffBtn')?.addEventListener('click', () => openStaffModal());
    $('#blkUpgrade')?.addEventListener('click', () => switchView('billing'));
    $('#availStaffSel')?.addEventListener('change', (e) => { state.availUserId = e.target.value; render(); });
    C.querySelectorAll('[data-hours-for]').forEach((b) => b.onclick = () => { state.availUserId = b.dataset.hoursFor; render(); });
    C.querySelectorAll('[data-edit-staff]').forEach((b) => b.onclick = () => openStaffModal(state.staff.find((s) => s.id === b.dataset.editStaff)));
    C.querySelectorAll('[data-del-staff]').forEach((b) => b.onclick = async () => {
      if (!confirm('Remove this staff member and their calendar?')) return;
      try {
        await api(`/api/booking/staff/${b.dataset.delStaff}`, { method: 'DELETE' });
        toast('Staff member removed.', 'ok');
        await loadCore();
        render();
      } catch (e) { toast(e.message, 'error'); }
    });
    $('#availForm').onsubmit = async (e) => {
      e.preventDefault();
      const days = DAY_NAMES.map((_, idx) => ({
        weekday: idx,
        enabled: $(`[data-wd-en="${idx}"]`).checked,
        start_time: $(`[data-wd-st="${idx}"]`).value,
        end_time: $(`[data-wd-et="${idx}"]`).value,
      }));
      try {
        await api('/api/booking/availability', { method: 'PUT', body: { user_id: targetUid, days } });
        toast('Working hours saved!', 'ok');
      } catch (err) { toast(err.message, 'error'); }
    };
    $('#blockForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/booking/blocked-dates', {
          method: 'POST',
          body: {
            date_str: $('#blkDate').value,
            start_time: $('#blkStart').value || null,
            end_time: $('#blkEnd').value || null,
            reason: $('#blkReason').value.trim(),
            user_id: isAdmin() ? targetUid : state.me.id,
          },
        });
        toast('Blocked date added.', 'ok');
        render();
      } catch (err) { toast(err.message, 'error'); }
    });
    C.querySelectorAll('[data-del-blk]').forEach((b) => b.onclick = async () => {
      await api(`/api/booking/blocked-dates/${b.dataset.delBlk}`, { method: 'DELETE' });
      toast('Blocked date removed.', 'ok');
      render();
    });
  }

  // ---------------------------------------------------------------------------
  // 7. Public Booking Page Links & Embed
  // ---------------------------------------------------------------------------
  async function renderBookingPageView(C) {
    const ws = state.me.workspace;
    const baseUrl = originUrl(`/book/${ws.slug}`);
    const embedCode = `<iframe src="${baseUrl}" style="width:100%;height:720px;border:1px solid #e3ddd6;border-radius:12px" loading="lazy"></iframe>`;

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Public Booking Page</h1>
          <p>Share your booking links so customers can self-schedule without signing in.</p>
        </div>
        <a class="btn btn-primary" href="${esc(baseUrl)}" target="_blank" rel="noopener">Open Live Page ↗</a>
      </div>

      <div class="card" style="margin-bottom:20px">
        <div class="card-head"><h3>Main Workspace Booking Link</h3></div>
        <div class="copy-box">
          <code>${esc(baseUrl)}</code>
          <button class="btn btn-sm btn-primary" id="copyMainLink" type="button">Copy</button>
        </div>
        <p style="font-size:12.5px;color:var(--muted);margin:10px 0 0">Customers see all active event types, pick a date & open time slot, receive a confirmation code with .ics calendar download, and get a private link to reschedule or cancel.</p>
      </div>

      <div class="grid-2" style="margin-bottom:20px">
        <div class="card">
          <div class="card-head"><h3>Direct Event Type Links</h3></div>
          <div class="list-stack">
            ${state.eventTypes.map((ev) => {
              const link = originUrl(`/book/${ws.slug}/${ev.slug}`);
              return `
                <div class="list-item">
                  <div class="list-item-main">
                    <strong>${esc(ev.name)} (${ev.duration_min} min)</strong>
                    <span style="font-family:monospace;font-size:11.5px">${esc(link)}</span>
                  </div>
                  <div class="btn-group">
                    <button class="btn btn-sm" data-cp="${esc(link)}" type="button">Copy</button>
                    <a class="btn btn-sm" href="${esc(link)}" target="_blank" rel="noopener">Open</a>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h3>Embed on Your Website</h3></div>
          <textarea readonly id="embedSnippet" style="font-family:monospace;font-size:12px;min-height:110px">${esc(embedCode)}</textarea>
          <div style="margin-top:10px;display:flex;justify-content:flex-end">
            <button class="btn btn-sm btn-primary" id="copyEmbed" type="button">Copy Embed Code</button>
          </div>
        </div>
      </div>

      ${isAdmin() ? `
        <div class="card">
          <div class="card-head">
            <h3>Custom Booking URL Slug</h3>
            ${!state.me.plan_details.custom_slug ? `<span class="badge warn">Premium feature</span>` : ''}
          </div>
          <form id="slugForm" class="filter-bar" style="margin-bottom:0">
            <span class="cell-sub">${esc(window.location.origin)}/book/</span>
            <input id="slugInput" value="${esc(ws.slug)}" ${!state.me.plan_details.custom_slug ? 'disabled' : ''}>
            <button class="btn btn-primary btn-sm" type="submit" ${!state.me.plan_details.custom_slug ? 'disabled' : ''}>Update Slug</button>
          </form>
        </div>
      ` : ''}
    `;

    $('#copyMainLink').onclick = () => copyText(baseUrl, 'Workspace link copied!');
    $('#copyEmbed').onclick = () => copyText(embedCode, 'Embed code copied!');
    C.querySelectorAll('[data-cp]').forEach((b) => b.onclick = () => copyText(b.dataset.cp, 'Event link copied!'));
    $('#slugForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/booking/workspace', { method: 'PUT', body: { slug: $('#slugInput').value } });
        toast('Booking URL updated!', 'ok');
        await loadCore();
        render();
      } catch (err) { toast(err.message, 'error'); }
    });
  }

  // ---------------------------------------------------------------------------
  // 8. Billing & Subscription Plans
  // ---------------------------------------------------------------------------
  async function renderBillingView(C) {
    const sub = await api('/api/booking/subscription');
    state.subscription = sub;
    const cur = sub.current;
    const u = sub.usage;
    const pd = sub.plan_details;

    function meter(label, used, max) {
      const unlim = max > 10000;
      const pct = unlim ? 8 : Math.min(100, Math.round((used / max) * 100));
      return `
        <div>
          <div style="display:flex;justify-content:space-between;font-size:12.5px">
            <strong>${label}</strong>
            <span class="cell-sub">${used} / ${unlim ? 'Unlimited' : max}</span>
          </div>
          <div class="meter"><div class="${pct >= 80 && !unlim ? 'warn' : ''}" style="width:${pct}%"></div></div>
        </div>
      `;
    }

    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Billing & Subscription Plans</h1>
          <p>Free, Basic, and Premium monthly plans with live feature enforcement. Payment integration is optional (local billing mode — no card charged).</p>
        </div>
        ${isAdmin() && cur.plan !== 'free' ? `<button class="btn btn-danger" id="cancelSubBtn" type="button">Cancel Subscription</button>` : ''}
      </div>

      <div class="card" style="margin-bottom:24px">
        <div class="card-head">
          <div>
            <h2>Current Plan: ${esc(pd.name)} <span class="badge ${esc(cur.plan_status)}" style="margin-left:6px">${esc(cur.plan_status)}</span></h2>
            <p style="margin:4px 0 0;color:var(--muted);font-size:12.5px">
              ${cur.plan_renews_at ? `Renews monthly on ${new Date(cur.plan_renews_at * 1000).toLocaleDateString()}` : 'Free forever — upgrade anytime.'}
            </p>
          </div>
          <div class="plan-price">$${pd.price_monthly}<span>/mo</span></div>
        </div>
        <div class="grid-3">
          ${meter('Active Staff', u.staff, pd.max_staff)}
          ${meter('Event Types', u.event_types, pd.max_event_types)}
          ${meter('Monthly Bookings', u.monthly_bookings, pd.max_monthly_bookings)}
        </div>
      </div>

      <div class="grid-3" style="margin-bottom:24px">
        ${sub.plans.map((pl) => {
          const isCur = pl.id === cur.plan;
          return `
            <div class="plan-card ${isCur ? 'current' : ''} ${pl.id === 'basic' && !isCur ? 'featured' : ''}">
              <div>
                <div style="display:flex;justify-content:space-between;align-items:center">
                  <h3 style="margin:0;font-size:19px">${esc(pl.name)}</h3>
                  ${isCur ? `<span class="badge active">Current</span>` : (pl.id === 'basic' ? `<span class="badge accent">Popular</span>` : '')}
                </div>
                <p style="margin:4px 0 0;color:var(--muted);font-size:12.5px">${esc(pl.tagline)}</p>
              </div>
              <div class="plan-price">$${pl.price_monthly}<span>/month</span></div>
              <ul class="plan-features">${pl.features.map((f) => `<li>${esc(f)}</li>`).join('')}</ul>
              <button class="btn ${isCur ? '' : (pl.id === 'premium' ? 'btn-accent' : 'btn-primary')}"
                      style="margin-top:auto;width:100%"
                      data-choose-plan="${pl.id}"
                      ${isCur || !isAdmin() ? 'disabled' : ''}>
                ${isCur ? 'Current Plan' : (!isAdmin() ? 'Admin Only' : `Switch to ${pl.name}`)}
              </button>
            </div>
          `;
        }).join('')}
      </div>

      <div class="card">
        <div class="card-head"><h3>Subscription History</h3></div>
        <div class="table-wrap">
          ${sub.history.length ? `
            <table>
              <thead><tr><th>Date</th><th>Action</th><th>Plan</th><th>Amount</th><th>Note</th></tr></thead>
              <tbody>
                ${sub.history.map((h) => `
                  <tr>
                    <td>${new Date(h.created_at * 1000).toLocaleDateString()}</td>
                    <td><span class="badge brand">${esc(h.action)}</span></td>
                    <td><strong>${esc(h.plan)}</strong></td>
                    <td>${fmtMoney(h.amount_cents)}</td>
                    <td class="cell-sub">${esc(h.note)}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          ` : `<div class="empty-state" style="padding:18px">No subscription events yet.</div>`}
        </div>
      </div>
    `;

    C.querySelectorAll('[data-choose-plan]').forEach((b) => b.onclick = async () => {
      const target = b.dataset.choosePlan;
      if (!confirm(`Switch workspace plan to ${target.toUpperCase()}? (Optional local billing mode — no payment charged.)`)) return;
      try {
        await api('/api/booking/subscription/change', { method: 'POST', body: { plan: target } });
        toast(`Switched to ${target.toUpperCase()} plan!`, 'ok');
        await loadCore();
        render();
      } catch (err) { toast(err.message, 'error'); }
    });
    $('#cancelSubBtn')?.addEventListener('click', async () => {
      if (!confirm('Cancel your paid plan and revert to Free?')) return;
      await api('/api/booking/subscription/cancel', { method: 'POST', body: {} });
      toast('Reverted to Free plan.', 'ok');
      await loadCore();
      render();
    });
  }

  // ---------------------------------------------------------------------------
  // 9. Settings & Profile
  // ---------------------------------------------------------------------------
  async function renderSettingsView(C) {
    const ws = state.me.workspace;
    C.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Profile & Settings</h1>
          <p>Update your personal account, password, theme, and workspace details.</p>
        </div>
      </div>
      <div class="grid-2">
        <div class="card">
          <div class="card-head"><h3>Your Profile</h3></div>
          <form id="profForm">
            <div class="field"><label>Full Name</label><input id="pfName" required value="${esc(state.me.name)}"></div>
            <div class="field"><label>Job Title</label><input id="pfTitle" value="${esc(state.me.title || '')}"></div>
            <div class="form-row">
              <div class="field"><label>Timezone</label><input id="pfTz" value="${esc(state.me.timezone || 'UTC')}"></div>
              <div class="field"><label>Avatar Color</label><input type="color" id="pfColor" value="${esc(state.me.avatar_color || '#234E4B')}"></div>
            </div>
            <button class="btn btn-primary" type="submit">Save Profile</button>
          </form>
        </div>

        <div class="card">
          <div class="card-head"><h3>Change Password</h3></div>
          <form id="pwForm">
            <div class="field"><label>Current Password</label><input type="password" id="pwCur" required></div>
            <div class="field"><label>New Password (min 8 chars)</label><input type="password" id="pwNew" required minlength="8"></div>
            <button class="btn btn-primary" type="submit">Update Password</button>
          </form>
        </div>

        <div class="card">
          <div class="card-head"><h3>Workspace Settings ${isAdmin() ? '' : '<span class="badge neutral">Admin only</span>'}</h3></div>
          <form id="wsForm">
            <div class="field"><label>Workspace Name</label><input id="wsNameInput" value="${esc(ws.name)}" ${isAdmin() ? '' : 'disabled'}></div>
            <div class="field"><label>Workspace Timezone</label><input id="wsTzInput" value="${esc(ws.timezone)}" ${isAdmin() ? '' : 'disabled'}></div>
            <div class="field"><label>Public Description</label><textarea id="wsDescInput" ${isAdmin() ? '' : 'disabled'}>${esc(ws.description || '')}</textarea></div>
            ${isAdmin() ? `<button class="btn btn-primary" type="submit">Save Workspace</button>` : ''}
          </form>
        </div>

        <div class="card">
          <div class="card-head"><h3>Appearance & Preferences</h3></div>
          <p style="font-size:13px;color:var(--muted)">Choose between Warm Light and Slate Dark modes. Saved in your browser.</p>
          <div class="btn-group">
            <button class="btn" id="setLightBtn" type="button">Light Mode</button>
            <button class="btn" id="setDarkBtn" type="button">Dark Mode</button>
          </div>
          <hr style="border:0;border-top:1px solid var(--line);margin:18px 0">
          <p style="font-size:12.5px;color:var(--muted);margin:0">Signed in as <strong>${esc(state.me.email)}</strong> (${esc(state.me.role)}).</p>
        </div>
      </div>
    `;

    $('#profForm').onsubmit = async (e) => {
      e.preventDefault();
      try {
        await api('/api/booking/profile', {
          method: 'PUT',
          body: { name: $('#pfName').value, title: $('#pfTitle').value, timezone: $('#pfTz').value, avatar_color: $('#pfColor').value },
        });
        toast('Profile updated!', 'ok');
        await loadCore();
      } catch (err) { toast(err.message, 'error'); }
    };
    $('#pwForm').onsubmit = async (e) => {
      e.preventDefault();
      try {
        await api('/api/booking/profile/password', { method: 'POST', body: { current_password: $('#pwCur').value, new_password: $('#pwNew').value } });
        toast('Password updated!', 'ok');
        $('#pwForm').reset();
      } catch (err) { toast(err.message, 'error'); }
    };
    $('#wsForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/booking/workspace', {
          method: 'PUT',
          body: { name: $('#wsNameInput').value, timezone: $('#wsTzInput').value, description: $('#wsDescInput').value },
        });
        toast('Workspace saved!', 'ok');
        await loadCore();
      } catch (err) { toast(err.message, 'error'); }
    });
    $('#setLightBtn').onclick = () => { applyTheme('light'); toast('Light mode enabled'); };
    $('#setDarkBtn').onclick = () => { applyTheme('dark'); toast('Dark mode enabled'); };
  }

  // ---------------------------------------------------------------------------
  // Modals: Appointment Create/Edit, Detail, Reschedule, Event Type, Customer, Staff
  // ---------------------------------------------------------------------------
  function openAppointmentModal(preset = {}) {
    const editing = Boolean(preset.id);
    const defaultEv = state.eventTypes[0]?.id || '';
    const html = `
      <form id="apptForm">
        <div class="form-row">
          <div class="field">
            <label>Event Type</label>
            <select id="apEv">
              <option value="">Custom Appointment</option>
              ${state.eventTypes.map((e) => `<option value="${e.id}" data-dur="${e.duration_min}" ${(preset.event_type_id || defaultEv) === e.id ? 'selected' : ''}>${esc(e.name)} (${e.duration_min} min)</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>Staff / Host</label>
            <select id="apStaff" ${!isAdmin() ? 'disabled' : ''}>
              ${state.staff.filter((s) => s.active).map((s) => `<option value="${s.id}" ${(preset.staff_id || state.me.id) === s.id ? 'selected' : ''}>${esc(s.name)}</option>`).join('')}
            </select>
          </div>
        </div>
        ${!editing ? `
          <div class="field">
            <label>Customer</label>
            <select id="apCust">
              <option value="">+ New customer</option>
              ${state.customers.map((c) => `<option value="${c.id}" ${preset.customer_id === c.id ? 'selected' : ''}>${esc(c.name)} (${esc(c.email)})</option>`).join('')}
            </select>
          </div>
          <div id="newCustFields" class="form-row" ${preset.customer_id ? 'hidden' : ''}>
            <div class="field"><label>Customer Name</label><input id="apCName" placeholder="Full name"></div>
            <div class="field"><label>Customer Email</label><input id="apCEmail" type="email" placeholder="guest@example.com"></div>
          </div>
        ` : ''}
        <div class="form-row">
          <div class="field"><label>Date</label><input id="apDate" type="date" required value="${esc(preset.date_str || todayISO())}"></div>
          <div class="field"><label>Start Time</label><input id="apTime" type="time" required value="${esc(preset.start_time || '10:00')}"></div>
        </div>
        <div class="form-row">
          <div class="field"><label>Duration (min)</label><input id="apDur" type="number" min="5" max="480" required value="${preset.duration_min || state.eventTypes[0]?.duration_min || 30}"></div>
          <div class="field">
            <label>Status</label>
            <select id="apStatus">
              ${['confirmed', 'pending', 'completed', 'cancelled', 'no_show'].map((s) => `<option value="${s}" ${(preset.status || 'confirmed') === s ? 'selected' : ''}>${s.replace('_', ' ')}</option>`).join('')}
            </select>
          </div>
        </div>
        <div class="field"><label>Location / Meeting Link</label><input id="apLoc" value="${esc(preset.location || '')}" placeholder="Video call, Zoom link, or office"></div>
        <div class="field"><label>Notes</label><textarea id="apNotes" placeholder="Agenda or special notes...">${esc(preset.notes || '')}</textarea></div>
      </form>
    `;
    const foot = `
      <button class="btn" type="button" id="mCancel">Cancel</button>
      <button class="btn btn-primary" type="button" id="mSave">${editing ? 'Save Changes' : 'Create Appointment'}</button>
    `;
    openModal(editing ? `Edit Booking ${preset.code}` : 'New Appointment', html, foot);
    $('#mCancel').onclick = closeModal;
    $('#apEv').onchange = () => {
      const opt = $('#apEv').selectedOptions[0];
      if (opt?.dataset.dur) $('#apDur').value = opt.dataset.dur;
    };
    $('#apCust')?.addEventListener('change', (e) => {
      $('#newCustFields').hidden = Boolean(e.target.value);
    });
    $('#mSave').onclick = async () => {
      const payload = {
        event_type_id: $('#apEv').value || null,
        staff_id: $('#apStaff').value || state.me.id,
        date_str: $('#apDate').value,
        start_time: $('#apTime').value,
        duration_min: Number($('#apDur').value),
        status: $('#apStatus').value,
        location: $('#apLoc').value.trim(),
        notes: $('#apNotes').value.trim(),
      };
      if (!editing) {
        const cid = $('#apCust').value;
        if (cid) payload.customer_id = cid;
        else {
          payload.customer_name = $('#apCName').value.trim();
          payload.customer_email = $('#apCEmail').value.trim();
        }
      }
      try {
        if (editing) await api(`/api/booking/appointments/${preset.id}`, { method: 'PUT', body: payload });
        else await api('/api/booking/appointments', { method: 'POST', body: payload });
        toast(editing ? 'Appointment updated!' : 'Appointment created!', 'ok');
        closeModal();
        await loadCore();
        render();
      } catch (err) {
        toast(err.message, 'error');
      }
    };
  }

  async function openAppointmentDetail(aid) {
    const { appointment: a } = await api(`/api/booking/appointments/${aid}`);
    const manageLink = originUrl(`/booking/manage/${a.manage_token}`);
    const body = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">
        <div>
          <strong style="font-size:17px">${esc(a.event_name || 'Appointment')}</strong>
          <div class="cell-sub">Code: ${esc(a.code)} · Source: ${esc(a.source)}</div>
        </div>
        <span class="badge ${esc(a.status)}">${esc(a.status.replace('_', ' '))}</span>
      </div>
      <div class="list-stack" style="margin-bottom:14px">
        <div class="list-item"><div class="list-item-main"><strong>${esc(a.customer_name || 'Guest')}</strong><span>${esc(a.customer_email || '')} ${a.customer_phone ? '· ' + esc(a.customer_phone) : ''}</span></div></div>
        <div class="list-item"><div class="list-item-main"><strong>${esc(fmtDateShort(a.date_str))} · ${esc(a.start_time)}–${esc(a.end_time)} (${a.duration_min} min)</strong><span>Host: ${esc(a.staff_name || '')} · ${esc(a.location || 'TBD')}</span></div></div>
        ${a.notes ? `<div class="list-item"><div class="list-item-main"><strong>Notes</strong><span>${esc(a.notes)}</span></div></div>` : ''}
      </div>
      <label style="font-size:12px;font-weight:600;display:block;margin-bottom:6px">Customer Self-Service Reschedule / Cancel Link</label>
      <div class="copy-box">
        <code>${esc(manageLink)}</code>
        <button class="btn btn-sm" id="cpManage" type="button">Copy</button>
      </div>
    `;
    const foot = `
      <button class="btn btn-danger" id="dDelete" type="button">Delete</button>
      <a class="btn" href="/api/booking/appointments/${a.id}/ics">.ics</a>
      <button class="btn" id="dResched" type="button">Reschedule</button>
      <button class="btn btn-primary" id="dEdit" type="button">Edit</button>
    `;
    openModal('Appointment Details', body, foot);
    $('#cpManage').onclick = () => copyText(manageLink, 'Manage link copied!');
    $('#dEdit').onclick = () => openAppointmentModal(a);
    $('#dResched').onclick = () => openRescheduleModal(a.id);
    $('#dDelete').onclick = async () => {
      if (!confirm(`Permanently delete booking ${a.code}?`)) return;
      await api(`/api/booking/appointments/${a.id}`, { method: 'DELETE' });
      toast('Booking deleted.', 'ok');
      closeModal();
      render();
    };
  }

  async function openRescheduleModal(aid) {
    const { appointment: a } = await api(`/api/booking/appointments/${aid}`);
    let selectedSlot = '';
    openModal(`Reschedule ${a.code}`, `
      <p style="margin-top:0;color:var(--muted);font-size:13px">Currently: <strong>${esc(fmtDateShort(a.date_str))} at ${esc(a.start_time)}</strong> (${a.duration_min} min) with ${esc(a.staff_name)}</p>
      <div class="field"><label>Select New Date</label><input type="date" id="rsDate" value="${esc(a.date_str)}"></div>
      <div class="field"><label>Available Time Slots</label><div id="rsSlots" class="slot-grid"><span class="cell-sub">Loading slots...</span></div></div>
    `, `
      <button class="btn" type="button" id="rsCancel">Cancel</button>
      <button class="btn btn-primary" type="button" id="rsConfirm" disabled>Confirm Reschedule</button>
    `);

    async function loadSlots() {
      selectedSlot = '';
      $('#rsConfirm').disabled = true;
      const ds = $('#rsDate').value;
      const res = await api(`/api/booking/slots?date=${ds}&staff_id=${a.staff_id}&event_type_id=${a.event_type_id || ''}&exclude_id=${a.id}`);
      const box = $('#rsSlots');
      if (!res.slots.length) {
        box.innerHTML = `<span class="cell-sub">No open slots on this date.</span>`;
        return;
      }
      box.innerHTML = res.slots.map((s) => `<button type="button" class="slot-chip" data-rs-slot="${s.start}">${s.start}</button>`).join('');
      box.querySelectorAll('[data-rs-slot]').forEach((b) => b.onclick = () => {
        box.querySelectorAll('.slot-chip').forEach((x) => x.classList.remove('selected'));
        b.classList.add('selected');
        selectedSlot = b.dataset.rsSlot;
        $('#rsConfirm').disabled = false;
      });
    }
    $('#rsDate').onchange = loadSlots;
    $('#rsCancel').onclick = closeModal;
    $('#rsConfirm').onclick = async () => {
      try {
        await api(`/api/booking/appointments/${a.id}/reschedule`, { method: 'POST', body: { date_str: $('#rsDate').value, start_time: selectedSlot } });
        toast('Appointment rescheduled!', 'ok');
        closeModal();
        render();
      } catch (err) { toast(err.message, 'error'); }
    };
    loadSlots();
  }

  function openEventTypeModal(ev = null) {
    const editing = Boolean(ev);
    openModal(editing ? 'Edit Event Type' : 'New Event Type', `
      <form id="evForm">
        <div class="field"><label>Event Name</label><input id="evName" required value="${esc(ev?.name || '')}" placeholder="e.g. Consultation Call"></div>
        <div class="field"><label>Description</label><textarea id="evDesc" placeholder="What will this meeting cover?">${esc(ev?.description || '')}</textarea></div>
        <div class="form-row">
          <div class="field"><label>Duration (min)</label><input id="evDur" type="number" min="5" max="480" value="${ev?.duration_min || 30}"></div>
          <div class="field"><label>Buffer Time (min)</label><input id="evBuf" type="number" min="0" max="120" value="${ev?.buffer_min || 0}"></div>
        </div>
        <div class="form-row">
          <div class="field"><label>Price (USD, 0 = Free)</label><input id="evPrice" type="number" min="0" step="0.01" value="${ev ? (ev.price_cents / 100) : 0}"></div>
          <div class="field"><label>Color</label><input id="evColor" type="color" value="${esc(ev?.color || '#234E4B')}"></div>
        </div>
        <div class="field"><label>Location</label><input id="evLoc" value="${esc(ev?.location || 'Video call')}"></div>
        <label style="display:flex;align-items:center;gap:8px;font-weight:500"><input type="checkbox" id="evActive" ${!ev || ev.active ? 'checked' : ''}> Visible on public booking page</label>
      </form>
    `, `
      <button class="btn" id="evCancel" type="button">Cancel</button>
      <button class="btn btn-primary" id="evSave" type="button">${editing ? 'Save' : 'Create'}</button>
    `);
    $('#evCancel').onclick = closeModal;
    $('#evSave').onclick = async () => {
      const body = {
        name: $('#evName').value.trim(),
        description: $('#evDesc').value.trim(),
        duration_min: Number($('#evDur').value),
        buffer_min: Number($('#evBuf').value),
        price: Number($('#evPrice').value || 0),
        color: $('#evColor').value,
        location: $('#evLoc').value.trim(),
        active: $('#evActive').checked,
      };
      try {
        if (editing) await api(`/api/booking/event-types/${ev.id}`, { method: 'PUT', body });
        else await api('/api/booking/event-types', { method: 'POST', body });
        toast(editing ? 'Event type updated!' : 'Event type created!', 'ok');
        closeModal();
        await loadCore();
        render();
      } catch (err) { toast(err.message, 'error'); }
    };
  }

  function openCustomerModal(cust = null) {
    const editing = Boolean(cust);
    openModal(editing ? 'Edit Customer' : 'Add Customer', `
      <div class="form-row">
        <div class="field"><label>Full Name</label><input id="cuName" required value="${esc(cust?.name || '')}"></div>
        <div class="field"><label>Email</label><input id="cuEmail" type="email" required value="${esc(cust?.email || '')}"></div>
      </div>
      <div class="form-row">
        <div class="field"><label>Phone</label><input id="cuPhone" value="${esc(cust?.phone || '')}"></div>
        <div class="field"><label>Company</label><input id="cuCompany" value="${esc(cust?.company || '')}"></div>
      </div>
      <div class="field"><label>Tags (comma-separated)</label><input id="cuTags" value="${esc(cust?.tags || '')}" placeholder="VIP, Returning"></div>
      <div class="field"><label>Notes</label><textarea id="cuNotes">${esc(cust?.notes || '')}</textarea></div>
    `, `
      <button class="btn" id="cuCancel" type="button">Cancel</button>
      <button class="btn btn-primary" id="cuSave" type="button">${editing ? 'Save Changes' : 'Add Customer'}</button>
    `);
    $('#cuCancel').onclick = closeModal;
    $('#cuSave').onclick = async () => {
      const body = {
        name: $('#cuName').value.trim(),
        email: $('#cuEmail').value.trim(),
        phone: $('#cuPhone').value.trim(),
        company: $('#cuCompany').value.trim(),
        tags: $('#cuTags').value.trim(),
        notes: $('#cuNotes').value.trim(),
      };
      try {
        if (editing) await api(`/api/booking/customers/${cust.id}`, { method: 'PUT', body });
        else await api('/api/booking/customers', { method: 'POST', body });
        toast(editing ? 'Customer updated!' : 'Customer added!', 'ok');
        closeModal();
        await loadCore();
        render();
      } catch (err) { toast(err.message, 'error'); }
    };
  }

  async function openCustomerDetail(cid) {
    const { customer: c, history } = await api(`/api/booking/customers/${cid}`);
    const body = `
      <div style="display:flex;align-items:center;gap:14px;margin-bottom:16px">
        <div class="avatar" style="width:48px;height:48px;font-size:16px;background:#234E4B">${esc(initials(c.name))}</div>
        <div>
          <strong style="font-size:18px">${esc(c.name)}</strong>
          <div class="cell-sub">${esc(c.email)} ${c.phone ? '· ' + esc(c.phone) : ''} ${c.company ? '· ' + esc(c.company) : ''}</div>
        </div>
      </div>
      ${c.notes ? `<div class="banner" style="margin-bottom:14px"><span><strong>Notes:</strong> ${esc(c.notes)}</span></div>` : ''}
      <h4 style="margin:0 0 10px">Booking History (${history.length})</h4>
      ${history.length ? `
        <div class="list-stack">
          ${history.map((a) => `
            <div class="list-item">
              <div class="list-item-main">
                <strong>${esc(a.event_name || 'Appointment')} · ${esc(a.code)}</strong>
                <span>${esc(fmtDateShort(a.date_str))} at ${esc(a.start_time)}–${esc(a.end_time)} · Host: ${esc(a.staff_name || '')}</span>
              </div>
              <span class="badge ${esc(a.status)}">${esc(a.status)}</span>
            </div>
          `).join('')}
        </div>
      ` : `<div class="empty-state" style="padding:18px">No bookings yet for this customer.</div>`}
    `;
    const foot = `
      ${isAdmin() ? `<button class="btn btn-danger" id="cdDel" type="button">Delete</button>` : ''}
      <button class="btn" id="cdEdit" type="button">Edit Profile</button>
      <button class="btn btn-primary" id="cdBook" type="button">+ New Booking</button>
    `;
    openModal('Customer Profile', body, foot, true);
    $('#cdEdit').onclick = () => openCustomerModal(c);
    $('#cdBook').onclick = () => openAppointmentModal({ customer_id: c.id });
    $('#cdDel')?.addEventListener('click', async () => {
      if (!confirm(`Delete customer ${c.name}?`)) return;
      await api(`/api/booking/customers/${c.id}`, { method: 'DELETE' });
      toast('Customer deleted.', 'ok');
      closeModal();
      await loadCore();
      render();
    });
  }

  function openStaffModal(st = null) {
    const editing = Boolean(st);
    openModal(editing ? `Edit ${st.name}` : 'Add Staff Member', `
      <div class="form-row">
        <div class="field"><label>Full Name</label><input id="stName" required value="${esc(st?.name || '')}"></div>
        <div class="field"><label>Job Title</label><input id="stTitle" value="${esc(st?.title || 'Team Member')}"></div>
      </div>
      ${!editing ? `
        <div class="form-row">
          <div class="field"><label>Email</label><input id="stEmail" type="email" required placeholder="member@company.com"></div>
          <div class="field"><label>Temporary Password (8+ chars)</label><input id="stPw" type="password" required minlength="8"></div>
        </div>
      ` : ''}
      <div class="form-row">
        <div class="field">
          <label>Role</label>
          <select id="stRole">
            <option value="staff" ${!st || st.role === 'staff' ? 'selected' : ''}>Staff (own calendar & bookings)</option>
            <option value="admin" ${st?.role === 'admin' ? 'selected' : ''}>Admin (full workspace control)</option>
          </select>
        </div>
        ${editing ? `<div class="field" style="display:flex;align-items:flex-end;padding-bottom:8px"><label style="display:flex;gap:8px;align-items:center;margin:0"><input type="checkbox" id="stActive" ${st.active ? 'checked' : ''}> Active account</label></div>` : ''}
      </div>
    `, `
      <button class="btn" id="stCancel" type="button">Cancel</button>
      <button class="btn btn-primary" id="stSave" type="button">${editing ? 'Save Changes' : 'Add Member'}</button>
    `);
    $('#stCancel').onclick = closeModal;
    $('#stSave').onclick = async () => {
      try {
        if (editing) {
          await api(`/api/booking/staff/${st.id}`, {
            method: 'PUT',
            body: { name: $('#stName').value.trim(), title: $('#stTitle').value.trim(), role: $('#stRole').value, active: $('#stActive').checked },
          });
        } else {
          await api('/api/booking/staff', {
            method: 'POST',
            body: { name: $('#stName').value.trim(), title: $('#stTitle').value.trim(), email: $('#stEmail').value.trim(), password: $('#stPw').value, role: $('#stRole').value },
          });
        }
        toast(editing ? 'Staff member updated!' : 'Staff member added!', 'ok');
        closeModal();
        await loadCore();
        render();
      } catch (err) { toast(err.message, 'error'); }
    };
  }

  // Boot
  (async function init() {
    hydrateShell();
    try {
      await loadCore();
      await render();
    } catch (err) {
      if (err.message !== 'Unauthorized') {
        $('#content').innerHTML = `<div class="banner error">Failed to load workspace: ${esc(err.message)}</div>`;
      }
    }
  })();
})();
