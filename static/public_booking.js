/* Calvora Public Booking & Self-Service Manage Page */
(function () {
  'use strict';

  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const sun = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>';
  const moon = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
  const MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const SHORT_DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    localStorage.setItem('calvora_theme', t);
    $('#themeBtn').innerHTML = t === 'dark' ? sun : moon;
  }
  applyTheme(document.documentElement.getAttribute('data-theme') || 'light');
  $('#themeBtn').onclick = () => applyTheme((document.documentElement.getAttribute('data-theme') || 'light') === 'dark' ? 'light' : 'dark');

  let toastTimer = null;
  function toast(msg, kind = 'info') {
    const el = $('#toast');
    el.textContent = msg;
    el.className = `toast ${kind}`;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 3500);
  }

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  function parseISO(s) {
    const [y, m, d] = s.split('-').map(Number);
    return new Date(y, m - 1, d);
  }
  function fmtDateLong(iso) {
    return parseISO(iso).toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
  }
  function fmtMoney(cents, cur = 'USD') {
    if (!cents) return 'Free';
    return `${cur === 'USD' ? '$' : cur + ' '}${(cents / 100).toFixed(cents % 100 === 0 ? 0 : 2)}`;
  }

  const mount = $('#appMount');
  const pathParts = window.location.pathname.split('/').filter(Boolean);

  // Route check: /booking/manage/{token}
  if (pathParts[0] === 'booking' && pathParts[1] === 'manage' && pathParts[2]) {
    renderManage(pathParts[2]);
  } else {
    const wsSlug = pathParts[1] || '';
    const evSlug = pathParts[2] || '';
    renderBookingFlow(wsSlug, evSlug);
  }

  // ---------------------------------------------------------------------------
  // Public Booking Flow
  // ---------------------------------------------------------------------------
  async function renderBookingFlow(wsSlug, preselectEventSlug) {
    try {
      const res = await fetch(`/api/booking/public/workspace/${encodeURIComponent(wsSlug)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Booking page not found.');

      document.title = `Book with ${data.workspace.name} — Calvora`;
      const st = {
        ws: data.workspace,
        events: data.event_types,
        staff: data.staff,
        teamSelection: data.team_selection,
        selectedEvent: preselectEventSlug ? data.event_types.find((e) => e.slug === preselectEventSlug) || null : null,
        selectedStaff: 'any',
        calYear: new Date().getFullYear(),
        calMonth: new Date().getMonth(),
        selectedDate: todayISO(),
        selectedSlot: '',
        slots: [],
        step: preselectEventSlug ? 'datetime' : 'event', // event | datetime | details | confirmed
        confirmed: null,
      };
      if (preselectEventSlug && !st.selectedEvent) st.step = 'event';

      function draw() {
        if (st.step === 'event') {
          mount.innerHTML = `
            <div class="pub-card" style="padding:30px">
              <div style="text-align:center;max-width:560px;margin:0 auto 28px">
                <h1 style="margin:0 0 8px;font-size:28px">${esc(st.ws.name)}</h1>
                <p style="margin:0;color:var(--muted)">${esc(st.ws.description || 'Select a meeting type to view open times.')}</p>
                <div style="margin-top:8px"><span class="badge neutral">Timezone: ${esc(st.ws.timezone)}</span></div>
              </div>
              <div class="grid-3">
                ${st.events.map((ev) => `
                  <div class="event-card">
                    <div class="event-stripe" style="background:${esc(ev.color)}"></div>
                    <div class="event-body">
                      <h3>${esc(ev.name)}</h3>
                      <p>${esc(ev.description || 'Select to see available dates & times.')}</p>
                      <div class="event-meta">
                        <span>⏱ ${ev.duration_min} min</span>
                        <span>📍 ${esc(ev.location || 'Online')}</span>
                        <span>💵 ${esc(fmtMoney(ev.price_cents, ev.currency))}</span>
                      </div>
                    </div>
                    <div class="event-foot">
                      <button class="btn btn-primary" style="width:100%" data-pick-ev="${ev.id}" type="button">Select Time →</button>
                    </div>
                  </div>
                `).join('')}
              </div>
              ${!st.events.length ? `<div class="empty-state"><strong>No bookable services yet</strong>Check back later.</div>` : ''}
            </div>
          `;
          mount.querySelectorAll('[data-pick-ev]').forEach((b) => b.onclick = () => {
            st.selectedEvent = st.events.find((e) => e.id === b.dataset.pickEv);
            st.step = 'datetime';
            st.selectedSlot = '';
            draw();
            fetchSlots();
          });
          return;
        }

        if (st.step === 'confirmed' && st.confirmed) {
          const b = st.confirmed;
          const manageUrl = `${window.location.origin}/booking/manage/${b.manage_token}`;
          mount.innerHTML = `
            <div class="pub-card" style="padding:36px;max-width:620px;margin:0 auto;text-align:center">
              <div style="width:56px;height:56px;border-radius:50%;background:var(--ok-soft);color:var(--ok);display:grid;place-items:center;margin:0 auto 14px;font-size:26px;font-weight:800">✓</div>
              <h1 style="margin:0 0 6px;font-size:26px">You're booked!</h1>
              <p style="margin:0 0 22px;color:var(--muted)">Confirmation code: <strong>${esc(b.code)}</strong></p>
              <div class="list-stack" style="text-align:left;margin-bottom:22px">
                <div class="list-item"><div class="list-item-main"><strong>${esc(b.event_name || 'Appointment')} with ${esc(b.staff_name)}</strong><span>${esc(fmtDateLong(b.date_str))} · ${esc(b.start_time)}–${esc(b.end_time)} (${b.duration_min} min)</span></div></div>
                <div class="list-item"><div class="list-item-main"><strong>${esc(b.location || 'Online')}</strong><span>Guest: ${esc(b.customer_name)} (${esc(b.customer_email)})</span></div></div>
              </div>
              <div class="btn-group" style="justify-content:center;margin-bottom:20px">
                <a class="btn btn-primary" href="/api/booking/public/manage/${encodeURIComponent(b.manage_token)}/ics">Add to Calendar (.ics)</a>
                <a class="btn" href="${esc(manageUrl)}">Reschedule / Cancel</a>
                <button class="btn" id="bookAnother" type="button">Book Another</button>
              </div>
              <div class="copy-box" style="text-align:left">
                <code>${esc(manageUrl)}</code>
                <button class="btn btn-sm" id="copyManageLink" type="button">Copy</button>
              </div>
              <small style="display:block;margin-top:8px;color:var(--subtle)">Save this link to reschedule or cancel your appointment anytime.</small>
            </div>
          `;
          $('#copyManageLink').onclick = () => navigator.clipboard.writeText(manageUrl).then(() => toast('Manage link copied!', 'ok'));
          $('#bookAnother').onclick = () => { st.step = 'event'; st.confirmed = null; st.selectedSlot = ''; draw(); };
          return;
        }

        const ev = st.selectedEvent;
        const firstDay = new Date(st.calYear, st.calMonth, 1);
        const startOffset = (firstDay.getDay() + 6) % 7;
        const daysInMonth = new Date(st.calYear, st.calMonth + 1, 0).getDate();
        const today = todayISO();

        let pickerCells = '';
        for (let i = 0; i < startOffset; i++) pickerCells += `<div></div>`;
        for (let d = 1; d <= daysInMonth; d++) {
          const iso = `${st.calYear}-${String(st.calMonth + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
          const disabled = iso < today;
          pickerCells += `<button type="button" class="picker-day ${iso === st.selectedDate ? 'selected' : ''} ${iso === today ? 'today' : ''}" data-pday="${iso}" ${disabled ? 'disabled' : ''}>${d}</button>`;
        }

        mount.innerHTML = `
          <div class="pub-card">
            <div class="pub-grid">
              <div class="pub-left">
                <button class="btn btn-sm" id="backToEvents" type="button" style="margin-bottom:16px">← All Event Types</button>
                <div style="font-size:12px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:0.04em">${esc(st.ws.name)}</div>
                <h2 style="margin:6px 0 10px;font-size:22px">${esc(ev.name)}</h2>
                <p style="font-size:13px;color:var(--muted);margin:0 0 16px">${esc(ev.description || '')}</p>
                <div class="list-stack">
                  <div style="font-size:13px">⏱ <strong>${ev.duration_min} minutes</strong></div>
                  <div style="font-size:13px">📍 ${esc(ev.location || 'Online')}</div>
                  <div style="font-size:13px">💵 ${esc(fmtMoney(ev.price_cents, ev.currency))}</div>
                  <div style="font-size:13px">🌐 ${esc(st.ws.timezone)}</div>
                </div>
                ${st.teamSelection ? `
                  <div class="field" style="margin-top:20px">
                    <label>Preferred Host</label>
                    <select id="pubStaffSel">
                      <option value="any" ${st.selectedStaff === 'any' ? 'selected' : ''}>Any available staff</option>
                      ${st.staff.map((s) => `<option value="${s.id}" ${st.selectedStaff === s.id ? 'selected' : ''}>${esc(s.name)}${s.title ? ' — ' + esc(s.title) : ''}</option>`).join('')}
                    </select>
                  </div>
                ` : ''}
                ${st.step === 'details' && st.selectedSlot ? `
                  <div class="banner" style="margin-top:18px;margin-bottom:0">
                    <span><strong>Selected:</strong><br>${esc(fmtDateLong(st.selectedDate))}<br>at ${esc(st.selectedSlot)}</span>
                  </div>
                ` : ''}
              </div>

              <div class="pub-right">
                ${st.step === 'datetime' ? `
                  <h3 style="margin:0 0 14px">Select a Date & Time</h3>
                  <div class="pub-slots-cols">
                    <div>
                      <div style="display:flex;justify-content:space-between;align-items:center">
                        <button class="btn btn-sm" id="pmPrev" type="button">‹</button>
                        <strong>${MONTH_NAMES[st.calMonth]} ${st.calYear}</strong>
                        <button class="btn btn-sm" id="pmNext" type="button">›</button>
                      </div>
                      <div class="picker-grid" style="margin-top:12px">
                        ${SHORT_DAYS.map((d) => `<div style="text-align:center;font-size:11px;font-weight:700;color:var(--muted)">${d}</div>`).join('')}
                        ${pickerCells}
                      </div>
                    </div>
                    <div>
                      <div style="font-size:13px;font-weight:600;margin-bottom:10px">${esc(fmtDateLong(st.selectedDate).split(',')[0])}, ${esc(parseISO(st.selectedDate).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }))}</div>
                      <div id="pubSlotsMount" class="pub-slot-list"><span class="cell-sub">Loading available times...</span></div>
                    </div>
                  </div>
                ` : `
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">
                    <h3 style="margin:0">Enter Your Details</h3>
                    <button class="btn btn-sm" id="changeSlotBtn" type="button">← Change time</button>
                  </div>
                  <div id="pubErr" class="banner error" hidden></div>
                  <form id="pubBookForm">
                    <div class="field"><label>Full Name *</label><input id="pbName" required placeholder="Your full name"></div>
                    <div class="field"><label>Email Address *</label><input id="pbEmail" type="email" required placeholder="you@example.com"></div>
                    <div class="field"><label>Phone Number (optional)</label><input id="pbPhone" placeholder="+1 555 000 0000"></div>
                    <div class="field"><label>Notes / Agenda</label><textarea id="pbNotes" placeholder="Anything that helps us prepare?"></textarea></div>
                    <button class="btn btn-accent" style="width:100%;padding:12px" type="submit" id="pbSubmit">Confirm Booking</button>
                  </form>
                `}
              </div>
            </div>
          </div>
        `;

        $('#backToEvents').onclick = () => { st.step = 'event'; st.selectedSlot = ''; draw(); };
        $('#pubStaffSel')?.addEventListener('change', (e) => { st.selectedStaff = e.target.value; fetchSlots(); });

        if (st.step === 'datetime') {
          $('#pmPrev').onclick = () => {
            if (st.calMonth === 0) { st.calMonth = 11; st.calYear--; } else st.calMonth--;
            draw(); fetchSlots();
          };
          $('#pmNext').onclick = () => {
            if (st.calMonth === 11) { st.calMonth = 0; st.calYear++; } else st.calMonth++;
            draw(); fetchSlots();
          };
          mount.querySelectorAll('[data-pday]').forEach((b) => b.onclick = () => {
            st.selectedDate = b.dataset.pday;
            st.selectedSlot = '';
            draw(); fetchSlots();
          });
          paintSlots();
        } else {
          $('#changeSlotBtn').onclick = () => { st.step = 'datetime'; draw(); fetchSlots(); };
          $('#pubBookForm').onsubmit = async (e) => {
            e.preventDefault();
            const btn = $('#pbSubmit');
            const errBox = $('#pubErr');
            errBox.hidden = true;
            btn.disabled = true;
            try {
              const r = await fetch('/api/booking/public/book', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                  workspace_slug: st.ws.slug,
                  event_type_id: st.selectedEvent.id,
                  staff_id: st.selectedStaff,
                  date_str: st.selectedDate,
                  start_time: st.selectedSlot,
                  customer_name: $('#pbName').value.trim(),
                  customer_email: $('#pbEmail').value.trim(),
                  customer_phone: $('#pbPhone').value.trim(),
                  notes: $('#pbNotes').value.trim(),
                }),
              });
              const out = await r.json();
              if (!r.ok) throw new Error(out.detail || 'Could not complete booking.');
              st.confirmed = out.booking;
              st.step = 'confirmed';
              draw();
            } catch (err) {
              errBox.textContent = err.message;
              errBox.hidden = false;
              btn.disabled = false;
            }
          };
        }
      }

      function paintSlots() {
        const box = $('#pubSlotsMount');
        if (!box) return;
        if (!st.slots.length) {
          box.innerHTML = `<div class="empty-state" style="padding:18px">No open slots on this date. Try another day.</div>`;
          return;
        }
        box.innerHTML = st.slots.map((s) => `<button type="button" class="pub-slot-btn ${st.selectedSlot === s.start ? 'selected' : ''}" data-slot="${s.start}">${s.start} – ${s.end}</button>`).join('');
        box.querySelectorAll('[data-slot]').forEach((b) => b.onclick = () => {
          st.selectedSlot = b.dataset.slot;
          st.step = 'details';
          draw();
        });
      }

      async function fetchSlots() {
        if (!st.selectedEvent) return;
        const r = await fetch(`/api/booking/public/slots?workspace_slug=${encodeURIComponent(st.ws.slug)}&event_type_id=${encodeURIComponent(st.selectedEvent.id)}&staff_id=${encodeURIComponent(st.selectedStaff)}&date=${encodeURIComponent(st.selectedDate)}`);
        const out = await r.json();
        st.slots = r.ok ? out.slots : [];
        paintSlots();
      }

      draw();
      if (st.step === 'datetime') fetchSlots();
    } catch (err) {
      mount.innerHTML = `<div class="card"><div class="banner error" style="margin:0">${esc(err.message)}</div></div>`;
    }
  }

  // ---------------------------------------------------------------------------
  // Self-Service Manage / Reschedule / Cancel View
  // ---------------------------------------------------------------------------
  async function renderManage(token) {
    try {
      const r = await fetch(`/api/booking/public/manage/${encodeURIComponent(token)}`);
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Booking not found.');
      let b = data.booking;

      document.title = `Manage Booking ${b.code} — Calvora`;
      let selectedSlot = '';

      function draw() {
        const cancelled = b.status === 'cancelled';
        mount.innerHTML = `
          <div class="pub-card" style="max-width:680px;margin:0 auto;padding:30px">
            <div style="display:flex;justify-content:space-between;align-items:start;gap:12px;margin-bottom:18px">
              <div>
                <div style="font-size:12px;color:var(--muted);font-weight:600">${esc(b.workspace_name)}</div>
                <h1 style="margin:4px 0 0;font-size:24px">${esc(b.event_name || 'Appointment')}</h1>
                <div class="cell-sub">Confirmation code: <strong>${esc(b.code)}</strong></div>
              </div>
              <span class="badge ${esc(b.status)}">${esc(b.status)}</span>
            </div>

            <div class="list-stack" style="margin-bottom:22px">
              <div class="list-item"><div class="list-item-main"><strong>${esc(fmtDateLong(b.date_str))}</strong><span>${esc(b.start_time)} – ${esc(b.end_time)} (${b.duration_min} min) · ${esc(b.timezone)}</span></div></div>
              <div class="list-item"><div class="list-item-main"><strong>Host: ${esc(b.staff_name)}</strong><span>Location: ${esc(b.location || 'Online')}</span></div></div>
              <div class="list-item"><div class="list-item-main"><strong>Guest: ${esc(b.customer_name)}</strong><span>${esc(b.customer_email)}</span></div></div>
            </div>

            ${cancelled ? `
              <div class="banner error"><span>This booking has been cancelled.</span><a class="btn btn-sm btn-primary" href="/book/${esc(b.workspace_slug)}">Book a New Time</a></div>
            ` : `
              <div class="btn-group" style="margin-bottom:20px">
                <a class="btn" href="/api/booking/public/manage/${encodeURIComponent(token)}/ics">Download .ics</a>
                <button class="btn btn-danger" id="cancelBtn" type="button">Cancel Booking</button>
              </div>
              <div style="border-top:1px solid var(--line);padding-top:20px">
                <h3 style="margin:0 0 12px">Need a different time? Reschedule below</h3>
                <div class="field"><label>New Date</label><input type="date" id="mgDate" min="${todayISO()}" value="${esc(b.date_str)}"></div>
                <div class="field"><label>Available Slots</label><div id="mgSlots" class="slot-grid"><span class="cell-sub">Loading...</span></div></div>
                <button class="btn btn-primary" id="mgConfirm" type="button" disabled>Confirm Reschedule</button>
              </div>
            `}
          </div>
        `;

        if (!cancelled) {
          async function loadSlots() {
            selectedSlot = '';
            $('#mgConfirm').disabled = true;
            const ds = $('#mgDate').value;
            const sr = await fetch(`/api/booking/public/slots?workspace_slug=${encodeURIComponent(b.workspace_slug)}&event_type_id=${encodeURIComponent(b.event_type_id || '')}&staff_id=${encodeURIComponent(b.staff_id)}&date=${encodeURIComponent(ds)}`);
            const sout = await sr.json();
            const box = $('#mgSlots');
            if (!sr.ok || !sout.slots?.length) {
              box.innerHTML = `<span class="cell-sub">No open slots on this date.</span>`;
              return;
            }
            box.innerHTML = sout.slots.map((s) => `<button type="button" class="slot-chip" data-mg-slot="${s.start}">${s.start}</button>`).join('');
            box.querySelectorAll('[data-mg-slot]').forEach((btn) => btn.onclick = () => {
              box.querySelectorAll('.slot-chip').forEach((x) => x.classList.remove('selected'));
              btn.classList.add('selected');
              selectedSlot = btn.dataset.mgSlot;
              $('#mgConfirm').disabled = false;
            });
          }

          $('#mgDate').onchange = loadSlots;
          $('#mgConfirm').onclick = async () => {
            const rr = await fetch(`/api/booking/public/manage/${encodeURIComponent(token)}/reschedule`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ date_str: $('#mgDate').value, start_time: selectedSlot }),
            });
            const rout = await rr.json();
            if (!rr.ok) { toast(rout.detail || 'Could not reschedule.', 'error'); return; }
            b = { ...b, ...rout.booking };
            toast('Appointment rescheduled!', 'ok');
            draw();
          };
          $('#cancelBtn').onclick = async () => {
            if (!confirm('Are you sure you want to cancel this booking?')) return;
            const cr = await fetch(`/api/booking/public/manage/${encodeURIComponent(token)}/cancel`, { method: 'POST' });
            if (!cr.ok) { toast('Failed to cancel booking.', 'error'); return; }
            b.status = 'cancelled';
            toast('Booking cancelled.', 'ok');
            draw();
          };
          loadSlots();
        }
      }
      draw();
    } catch (err) {
      mount.innerHTML = `<div class="card"><div class="banner error" style="margin:0">${esc(err.message)}</div></div>`;
    }
  }
})();
