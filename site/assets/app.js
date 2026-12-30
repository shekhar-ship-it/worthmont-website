/* DXB RE Tracker front end: sign-up, search, raw sales tables, and the analysis that only signed-in users receive. */
(function () {
  'use strict';
  var B = document.body, $ = function (s, el) { return (el || document).querySelector(s); }, $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var ME = null, PENDING = null;
  var fmt = new Intl.NumberFormat('en-US');
  function n(v) { return v == null ? '–' : fmt.format(v); }
  function aed(v) { if (v == null) return '–'; if (v >= 1e9) return 'AED ' + (v / 1e9).toFixed(2) + 'B'; if (v >= 1e6) return 'AED ' + (v / 1e6).toFixed(v >= 1e7 ? 1 : 2) + 'M'; if (v >= 1e3) return 'AED ' + Math.round(v / 1e3) + 'K'; return 'AED ' + v; }
  function aedM(m) { return m == null ? '–' : aed(m * 1e6); }
  function pct(v) { return v == null ? '–' : (v > 0 ? '+' : '') + v.toFixed(1) + '%'; }
  function cls(v) { return v == null ? '' : v >= 0 ? 'up' : 'down'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function dt(s) { var d = new Date(s + 'T00:00:00'); return isNaN(d) ? s : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); }
  function api(path, body) {
    return fetch(path, body === undefined ? { credentials: 'same-origin' } : { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { j._status = r.status; return j; }); });
  }

  /* ---------- menu ---------- */
  var mt = $('.menu-t'); if (mt) mt.addEventListener('click', function () { var nv = $('.nav'); nv.classList.toggle('on'); mt.setAttribute('aria-expanded', nv.classList.contains('on')); });

  /* ---------- account ---------- */
  function paintAcct() {
    var a = $('.acct'); if (!a) return;
    if (ME) a.innerHTML = '<span class="who">' + esc(ME.name.split(' ')[0]) + '</span><button class="btn btn-g" data-act="logout" style="color:#fff">Log out</button>';
    else a.innerHTML = '<button class="btn btn-g" data-act="login" style="color:#fff">Log in</button><button class="btn btn-y" data-act="signup">Sign up free</button>';
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-act]'); if (!t) return;
    var act = t.getAttribute('data-act');
    if (act === 'signup' || act === 'login') { e.preventDefault(); openModal(act); }
    if (act === 'logout') api('/api/auth/logout', {}).then(function () { location.reload(); });
    if (act === 'download') { e.preventDefault(); download(t.getAttribute('data-kind'), t.getAttribute('data-ref')); }
    if (act === 'watch') { e.preventDefault(); watch(t); }
  });

  /* ---------- sign-up / log-in modal ---------- */
  var M = null, STEP = 'form', MODE = 'signup', OTP_ID = null;
  var TS_SITE = B.getAttribute('data-ts') || '';
  function openModal(mode) {
    MODE = mode; STEP = 'form';
    if (!M) {
      M = document.createElement('div'); M.className = 'mod'; M.setAttribute('role', 'dialog'); M.setAttribute('aria-modal', 'true'); M.setAttribute('aria-labelledby', 'mh');
      document.body.appendChild(M);
      M.addEventListener('click', function (e) { if (e.target === M || e.target.closest('.x')) closeModal(); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && M.classList.contains('on')) closeModal(); });
    }
    render(); M.classList.add('on');
    var f = $('input', M); if (f) f.focus();
  }
  function closeModal() { M.classList.remove('on'); }
  function tsWidget() {
    var el = $('#ts', M); if (!el || !TS_SITE) return;
    function go() { try { window.turnstile.render(el, { sitekey: TS_SITE, size: 'flexible' }); } catch (e) { } }
    if (window.turnstile) go(); else { var s = document.createElement('script'); s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'; s.onload = go; document.head.appendChild(s); }
  }
  function render() {
    var h = '<div class="box"><button class="x" aria-label="Close">×</button>';
    if (STEP === 'form' && MODE === 'signup') {
      h += '<h2 id="mh">Sign up free</h2><p class="muted small">Unlock price trends, developer track records and downloadable reports for every project and area in Dubai.</p>' +
        '<form novalidate><div class="row"><div><label for="fn">First name</label><input id="fn" name="first" autocomplete="given-name" required></div><div><label for="ln">Last name</label><input id="ln" name="last" autocomplete="family-name"></div></div>' +
        '<label for="em">Email</label><input id="em" name="email" type="email" autocomplete="email" required>' +
        '<label for="ph">Mobile number</label><input id="ph" name="phone" type="tel" autocomplete="tel" placeholder="+971 50 123 4567" required>' +
        '<input name="company" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true">' +
        '<label class="chk"><input type="checkbox" name="consent" required> <span>I agree to the <a href="/privacy/" target="_blank">privacy policy</a> and to Worthmont Properties contacting me about property by phone, WhatsApp or email.</span></label>' +
        '<div id="ts" style="margin-top:12px"></div><div class="err" aria-live="polite"></div>' +
        '<button class="btn btn-y" type="submit">Send verification code</button></form>' +
        '<p class="small muted" style="margin-top:14px">Already signed up? <a href="#" data-act="login">Log in with your mobile number</a></p>';
    } else if (STEP === 'form') {
      h += '<h2 id="mh">Log in</h2><p class="muted small">We’ll send a code to the mobile number you signed up with.</p><form novalidate>' +
        '<label for="ph">Mobile number</label><input id="ph" name="phone" type="tel" autocomplete="tel" placeholder="+971 50 123 4567" required>' +
        '<div id="ts" style="margin-top:12px"></div><div class="err" aria-live="polite"></div><button class="btn btn-y" type="submit">Send verification code</button></form>' +
        '<p class="small muted" style="margin-top:14px">New here? <a href="#" data-act="signup">Sign up free</a></p>';
    } else {
      h += '<h2 id="mh">Enter your code</h2><p class="muted small">We sent a 6-digit code to ' + esc(PENDING || 'your mobile') + '.</p>' +
        (STAGE_CODE ? '<div class="ok">Staging site: no message is sent yet. Your code is <b>' + esc(STAGE_CODE) + '</b>.</div>' : '') +
        '<form novalidate><label for="cd">Verification code</label><input id="cd" name="code" class="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required>' +
        '<div class="err" aria-live="polite"></div><button class="btn btn-y" type="submit">Verify and continue</button></form>' +
        '<p class="small muted" style="margin-top:14px"><a href="#" data-act="' + MODE + '">Use a different number</a></p>';
    }
    M.innerHTML = h + '</div>';
    if (STEP === 'form') tsWidget();
    $('form', M).addEventListener('submit', submit);
  }
  var STAGE_CODE = '';
  function submit(e) {
    e.preventDefault();
    var f = e.target, err = $('.err', M), btn = $('button[type=submit]', f), fd = {};
    $$('input', f).forEach(function (i) { fd[i.name] = i.type === 'checkbox' ? i.checked : i.value.trim(); });
    err.textContent = '';
    if (STEP === 'form') {
      if (MODE === 'signup') {
        if (!fd.first) return (err.textContent = 'Enter your first name.');
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(fd.email)) return (err.textContent = 'Enter a valid email address.');
        if (!fd.consent) return (err.textContent = 'Tick the box to agree before signing up.');
      }
      if (fd.phone.replace(/\D/g, '').length < 8) return (err.textContent = 'Enter your mobile number with the country code, like +971 50 123 4567.');
      var tsi = $('[name="cf-turnstile-response"]', M);
      var body = { mode: MODE, first: fd.first, last: fd.last, email: fd.email, phone: fd.phone, consent: !!fd.consent, company: fd.company, ts: tsi ? tsi.value : '', page: location.pathname, ref: document.referrer, utm: utm() };
      btn.disabled = true;
      api('/api/auth/start', body).then(function (j) {
        btn.disabled = false;
        if (!j.ok) { err.textContent = j.error || 'That didn’t work. Try again.'; if (window.turnstile) try { window.turnstile.reset(); } catch (x) { } return; }
        OTP_ID = j.id; PENDING = j.to; STAGE_CODE = j.staging_code || ''; STEP = 'code'; render(); $('#cd', M).focus();
      }).catch(function () { btn.disabled = false; err.textContent = 'No connection. Check your internet and try again.'; });
    } else {
      if (!/^\d{6}$/.test(fd.code)) return (err.textContent = 'Enter the 6-digit code.');
      btn.disabled = true;
      api('/api/auth/verify', { id: OTP_ID, code: fd.code }).then(function (j) {
        btn.disabled = false;
        if (!j.ok) return (err.textContent = j.error || 'That code didn’t match. Check it and try again.');
        ME = j.user; closeModal(); paintAcct(); unlockAll();
      });
    }
  }
  function utm() { var q = new URLSearchParams(location.search), o = {}; ['utm_source', 'utm_medium', 'utm_campaign'].forEach(function (k) { var v = q.get(k) || sessionStorage.getItem(k); if (v) { o[k] = v; try { sessionStorage.setItem(k, v); } catch (e) { } } }); return o; }
  utm();

  function track(type, ref, label) { if (ME) api('/api/ev', { type: type, ref: String(ref || ''), label: label || '', page: location.pathname }); }

  function download(kind, ref) {
    if (!ME) return openModal('signup');
    api('/api/download/check?kind=' + kind + '&ref=' + encodeURIComponent(ref)).then(function (j) {
      if (j.ok) { location.href = '/api/download?kind=' + kind + '&ref=' + encodeURIComponent(ref); return; }
      if (j.need === 'email') emailPrompt(j);
    });
  }
  function emailPrompt(j) {
    openModal('signup');
    M.innerHTML = '<div class="box"><button class="x" aria-label="Close">×</button><h2 id="mh">Confirm your email first</h2><p class="muted small">Downloads go to verified emails only. We’ll send a confirmation link to <b>' + esc(ME.email) + '</b>.</p><div class="err" aria-live="polite"></div><button class="btn btn-y" id="sv">Send confirmation link</button></div>';
    $('#sv', M).addEventListener('click', function () {
      api('/api/auth/email', {}).then(function (r) {
        $('.err', M).innerHTML = r.ok ? (r.staging_link ? '<span style="color:var(--ink)">Staging site: no email is sent yet. <a href="' + esc(r.staging_link) + '">Open your confirmation link</a>.</span>' : '<span style="color:var(--ink)">Link sent. Open it from your inbox, then download again.</span>') : (r.error || 'Couldn’t send the link. Try again.');
      });
    });
  }
  function watch(btn) {
    if (!ME) return openModal('signup');
    var on = btn.getAttribute('aria-pressed') !== 'true';
    api('/api/watch', { kind: btn.getAttribute('data-kind'), ref: btn.getAttribute('data-ref'), label: btn.getAttribute('data-label'), on: on }).then(function (j) {
      if (j.ok) { btn.setAttribute('aria-pressed', on); btn.textContent = on ? 'On your watchlist' : 'Add to watchlist'; }
    });
  }

  /* ---------- search ---------- */
  var IDX = null;
  $$('.search input').forEach(function (inp) {
    var box = inp.parentNode.querySelector('.sr'), sel = -1;
    function load() { if (!IDX) IDX = fetch('/d/search.json').then(function (r) { return r.json(); }); return IDX; }
    inp.addEventListener('focus', load);
    inp.addEventListener('input', function () {
      var q = inp.value.trim().toLowerCase(); sel = -1;
      if (q.length < 2) { box.style.display = 'none'; return; }
      load().then(function (L) {
        var words = q.split(/\s+/), hits = [];
        for (var i = 0; i < L.length && hits.length < 12; i++) { var s = L[i][4]; if (words.every(function (w) { return s.indexOf(w) >= 0; })) hits.push(L[i]); }
        box.innerHTML = hits.length ? hits.map(function (h) { return '<a href="' + h[1] + '">' + esc(h[0]) + ' <span>' + esc(h[2] + (h[3] ? ', ' + h[3] : '')) + '</span></a>'; }).join('') : '<a href="#" onclick="return false">No project, area or developer matches “' + esc(q) + '”</a>';
        box.style.display = 'block';
      });
    });
    inp.addEventListener('keydown', function (e) {
      var as = $$('a', box); if (!as.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + as.length) % as.length; as.forEach(function (a, i) { a.classList.toggle('on', i === sel); }); }
      if (e.key === 'Enter') { e.preventDefault(); location.href = (as[sel] || as[0]).getAttribute('href'); }
    });
    document.addEventListener('click', function (e) { if (!inp.parentNode.contains(e.target)) box.style.display = 'none'; });
  });

  /* ---------- raw sales tables (public) ---------- */
  $$('[data-raw]').forEach(function (el) {
    var url = el.getAttribute('data-raw'), col7 = el.getAttribute('data-col7') || 'Building', rows = [], shown = 25;
    var tb = $('tbody', el), more = $('.more', el), fType = $('[name=t]', el), fBeds = $('[name=b]', el), fYear = $('[name=y]', el), cnt = $('.cnt', el);
    fetch(url).then(function (r) { return r.json(); }).then(function (d) {
      rows = d;
      function opts(sel, vals, all) { if (!sel) return; sel.innerHTML = '<option value="">' + all + '</option>' + vals.map(function (v) { return '<option>' + esc(v) + '</option>'; }).join(''); }
      var uniq = function (i) { var s = {}; rows.forEach(function (r) { if (r[i]) s[r[i]] = 1; }); return Object.keys(s); };
      opts(fType, uniq(4).sort(), 'All types');
      opts(fBeds, uniq(3).sort(function (a, b) { return (parseInt(a) || (a === 'Studio' ? 0 : 99)) - (parseInt(b) || (b === 'Studio' ? 0 : 99)); }), 'All bedrooms');
      var ys = {}; rows.forEach(function (r) { ys[r[0].slice(0, 4)] = 1; }); opts(fYear, Object.keys(ys).sort().reverse(), 'All years');
      draw();
    }).catch(function () { tb.innerHTML = '<tr><td colspan="8">Sales records didn’t load. Refresh the page to try again.</td></tr>'; });
    function filt() { var t = fType && fType.value, b = fBeds && fBeds.value, y = fYear && fYear.value; return rows.filter(function (r) { return (!t || r[4] === t) && (!b || r[3] === b) && (!y || r[0].slice(0, 4) === y); }); }
    function draw() {
      var f = filt();
      var rentK = el.getAttribute('data-rawkind') === 'rent';
      tb.innerHTML = f.slice(0, shown).map(function (r) {
        if (rentK) return '<tr><td>' + dt(r[0]) + '</td><td>' + esc(r[4]) + '</td><td>' + esc(r[3] || '–') + '</td><td class="r">' + n(r[2]) + '</td><td class="r">' + n(r[1]) + '</td><td class="r">' + (r[2] ? n(Math.round(r[1] / r[2])) : '–') + '</td><td>' + esc(r[5] === 'Renew' ? 'Renewal' : r[5] || '–') + '</td></tr>';
        return '<tr><td>' + dt(r[0]) + '</td><td>' + esc(r[4]) + (r[5] ? ' <span class="tag op">Off-plan</span>' : '') + '</td><td>' + esc(r[3] || '–') + '</td><td class="r">' + n(r[2]) + '</td><td class="r">' + n(r[1]) + '</td><td class="r">' + (r[2] ? n(Math.round(r[1] / r[2])) : '–') + '</td>' +
          (r.length > 6 ? '<td>' + (r.length > 8 && r[8] ? '<a href="/p/' + r[8] + '/">' + esc(r[6]) + '</a>' : esc(r[6] || '–')) + '</td>' : '') + '</tr>';
      }).join('') || '<tr><td colspan="8">No sales match these filters. Clear a filter to see more.</td></tr>';
      if (cnt) cnt.textContent = n(f.length) + (el.getAttribute('data-rawkind') === 'rent' ? ' contract' : ' sale') + (f.length === 1 ? '' : 's');
      more.hidden = f.length <= shown;
    }
    [fType, fBeds, fYear].forEach(function (s) { if (s) s.addEventListener('change', function () { shown = 25; draw(); }); });
    more.addEventListener('click', function () { shown += 50; draw(); });
  });

  /* ---------- charts ---------- */
  var NS = 'http://www.w3.org/2000/svg';
  function svg(tag, at) { var e = document.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); return e; }
  function niceMax(v) { if (!v) return 1; var p = Math.pow(10, Math.floor(Math.log10(v))), m = v / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; }
  function shortN(v) { return v >= 1e6 ? (v / 1e6) + 'M' : v >= 1e3 ? (v / 1e3) + 'K' : String(v); }
  // line chart: series = [{name, color, pts:[[label, value]]}] on a shared label axis
  function ticks(min, max, zero) {
    if (zero) min = 0; var span = Math.max(1, max - min), raw = span / 4, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p;
    var st = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p, lo = Math.floor(min / st) * st, hi = Math.ceil(max / st) * st; if (hi === lo) hi = lo + st;
    var out = []; for (var v = lo; v <= hi + st / 2; v += st) out.push(v); return out;
  }
  function lineChart(el, labels, series, opt) {
    opt = opt || {}; var W = Math.max(300, el.clientWidth || 720), H = W < 500 ? 220 : 260, L = 52, R = 14, T = 12, Bm = 28, iw = W - L - R, ih = H - T - Bm;
    var max = 0, min = Infinity; series.forEach(function (s) { s.pts.forEach(function (p) { if (p != null) { max = Math.max(max, p); min = Math.min(min, p); } }); });
    var tk = ticks(min, max, opt.zero), lo = tk[0], top = tk[tk.length - 1];
    var x = function (i) { return L + (labels.length < 2 ? iw / 2 : i * iw / (labels.length - 1)); }, y = function (v) { return T + ih - (v - lo) / (top - lo) * ih; };
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': opt.label || 'Chart' }), g = svg('g', { class: 'grid' });
    tk.forEach(function (v) { var yy = y(v); g.appendChild(svg('line', { x1: L, x2: W - R, y1: yy, y2: yy })); var t = svg('text', { x: L - 8, y: yy + 4, 'text-anchor': 'end', class: 'ax' }); t.textContent = fmt.format(v); s.appendChild(t); });
    s.insertBefore(g, s.firstChild);
    var step = Math.max(1, Math.ceil(labels.length / Math.max(2, Math.floor(iw / 90))));
    labels.forEach(function (lb, i) { if (i % step === 0 && (i === labels.length - 1 || labels.length - 1 - i >= step * 0.6)) { var t = svg('text', { x: x(i), y: H - 6, 'text-anchor': i === 0 ? 'start' : i === labels.length - 1 ? 'end' : 'middle', class: 'ax' }); t.textContent = lb; s.appendChild(t); } });
    series.forEach(function (sr) {
      var d = '', pen = false; sr.pts.forEach(function (p, i) { if (p == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(p).toFixed(1); pen = true; });
      s.appendChild(svg('path', { d: d, fill: 'none', stroke: sr.color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-dasharray': sr.dash || '' }));
    });
    var cross = svg('line', { y1: T, y2: T + ih, stroke: '#14213d', 'stroke-width': 1, visibility: 'hidden' }); s.appendChild(cross);
    var dots = series.map(function (sr) { var c = svg('circle', { r: 4, fill: sr.color, stroke: '#fff', 'stroke-width': 2, visibility: 'hidden' }); s.appendChild(c); return c; });
    var hit = svg('rect', { x: L, y: T, width: iw, height: ih, fill: 'transparent' }); s.appendChild(hit);
    el.innerHTML = ''; el.classList.add('chart'); el.appendChild(s);
    var tip = document.createElement('div'); tip.className = 'tip'; el.appendChild(tip);
    function at(ev) {
      var r = s.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width, i = Math.round((px - L) / (iw / Math.max(1, labels.length - 1))); i = Math.max(0, Math.min(labels.length - 1, i));
      cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('visibility', 'visible');
      var h = '<b>' + esc(labels[i]) + '</b>';
      series.forEach(function (sr, k) { var p = sr.pts[i]; dots[k].setAttribute('visibility', p == null ? 'hidden' : 'visible'); if (p != null) { dots[k].setAttribute('cx', x(i)); dots[k].setAttribute('cy', y(p)); } h += '<br>' + esc(sr.name) + ': ' + (p == null ? 'not enough sales' : (opt.fmt || n)(p)); });
      tip.innerHTML = h; tip.style.display = 'block'; tip.style.left = (x(i) / W * r.width) + 'px'; tip.style.top = (T / H * r.height) + 'px';
    }
    hit.addEventListener('mousemove', at); hit.addEventListener('touchstart', function (e) { at(e.touches[0]); }, { passive: true });
    hit.addEventListener('mouseleave', function () { tip.style.display = 'none'; cross.setAttribute('visibility', 'hidden'); dots.forEach(function (d) { d.setAttribute('visibility', 'hidden'); }); });
  }
  function barChart(el, labels, vals, opt) {
    opt = opt || {}; var W = Math.max(280, el.clientWidth || 720), H = W < 500 ? 180 : 220, L = 46, R = 8, T = 10, Bm = 28, iw = W - L - R, ih = H - T - Bm, tk = ticks(0, Math.max.apply(null, vals.concat([1])), true), top = tk[tk.length - 1];
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': opt.label || 'Chart' }), g = svg('g', { class: 'grid' }); s.appendChild(g);
    tk.forEach(function (v) { var yy = T + ih - v / top * ih; g.appendChild(svg('line', { x1: L, x2: W - R, y1: yy, y2: yy })); var t = svg('text', { x: L - 8, y: yy + 4, 'text-anchor': 'end', class: 'ax' }); t.textContent = fmt.format(v); s.appendChild(t); });
    var bw = iw / vals.length, gap = Math.min(2, bw * .2), step = Math.max(1, Math.ceil(labels.length / Math.max(2, Math.floor(iw / 70))));
    var tip = document.createElement('div'); tip.className = 'tip';
    vals.forEach(function (v, i) {
      var h = v / top * ih, xx = L + i * bw + gap / 2, w = Math.max(1, bw - gap), yy = T + ih - h, rr = Math.min(4, w / 2, h);
      var p = svg('path', { d: 'M' + xx + ' ' + (T + ih) + 'V' + (yy + rr) + 'Q' + xx + ' ' + yy + ' ' + (xx + rr) + ' ' + yy + 'H' + (xx + w - rr) + 'Q' + (xx + w) + ' ' + yy + ' ' + (xx + w) + ' ' + (yy + rr) + 'V' + (T + ih) + 'Z', fill: opt.color || 'var(--s1)' });
      s.appendChild(p);
      var hit = svg('rect', { x: L + i * bw, y: T, width: bw, height: ih, fill: 'transparent' }); s.appendChild(hit);
      hit.addEventListener('mouseenter', function () { var r = s.getBoundingClientRect(); tip.innerHTML = '<b>' + esc(labels[i]) + '</b><br>' + (opt.fmt || n)(v); tip.style.display = 'block'; tip.style.left = ((xx + w / 2) / W * r.width) + 'px'; tip.style.top = (yy / H * r.height) + 'px'; });
      hit.addEventListener('mouseleave', function () { tip.style.display = 'none'; });
      if (i % step === 0) { var t = svg('text', { x: xx + w / 2, y: H - 6, 'text-anchor': 'middle', class: 'ax' }); t.textContent = labels[i]; s.appendChild(t); }
    });
    el.innerHTML = ''; el.classList.add('chart'); el.appendChild(s); el.appendChild(tip);
  }
  function hbars(el, items, f) { var mx = Math.max.apply(null, items.map(function (i) { return i[1]; }).concat([1])); el.innerHTML = '<div class="hbar">' + items.map(function (i) { return '<span>' + esc(i[0]) + '</span><div class="b" style="width:' + (i[1] / mx * 100).toFixed(1) + '%"></div><span class="num">' + (f || n)(i[1]) + '</span>'; }).join('') + '</div>'; }
  function legend(items) { return '<div class="legend">' + items.map(function (i) { return '<span class="' + (i[3] || '') + '" style="--c:' + i[1] + (i[2] ? ';--ls:dashed' : '') + '">' + esc(i[0]) + '</span>'; }).join('') + '</div>'; }
  function qSeries(obj, keys) { return keys.map(function (k) { return obj && obj[k] ? obj[k][0] : null; }); }
  function qKeys() { var s = {}; for (var i = 0; i < arguments.length; i++) { var o = arguments[i] || {}; Object.keys(o).forEach(function (k) { s[k] = 1; }); } return Object.keys(s).sort(function (a, b) { return a.replace(' Q', '') < b.replace(' Q', '') ? -1 : 1; }); }
  function table(head, rows, right) { return '<div class="tblw"><table class="tbl"><thead><tr>' + head.map(function (h, i) { return '<th' + (right && right.indexOf(i) >= 0 ? ' class="r"' : '') + '>' + h + '</th>'; }).join('') + '</tr></thead><tbody>' + rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td' + (right && right.indexOf(i) >= 0 ? ' class="r"' : '') + '>' + c + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>'; }
  function ppsfTrend(el, q, label, cmp, cmpName, unit) {
    unit = unit || '/sq ft';
    var own = qKeys(q.Apartment, q.Villa), keys = qKeys(q.Apartment, q.Villa, cmp && cmp.Apartment).filter(function (k) { return k >= '2015' && (!cmp || !own.length || k >= own[0]); });
    var ser = []; if (q.Apartment) ser.push({ name: 'Apartments', color: 'var(--s1)', pts: qSeries(q.Apartment, keys) });
    if (q.Villa) ser.push({ name: 'Villas and townhouses', color: 'var(--s1)', dash: '6 4', pts: qSeries(q.Villa, keys) });
    if (cmp && cmp.Apartment && q.Apartment) ser.push({ name: cmpName + ' apartments', color: 'var(--s3)', pts: qSeries(cmp.Apartment, keys) });
    if (!ser.length || !keys.length) { el.innerHTML = '<p class="muted">Not enough records yet to plot a trend.</p>'; return; }
    var lg = document.createElement('div'); lg.innerHTML = legend(ser.map(function (s) { return [s.name, s.color, !!s.dash]; })); el.appendChild(lg);
    var c = document.createElement('div'); el.appendChild(c); lineChart(c, keys, ser, { label: label, fmt: function (v) { return 'AED ' + n(v) + unit; } });
  }
  // every sale as a dot (public, raw); signed-in members get the quarterly median drawn over it
  var SCAT = {}, PQ = null;
  function qOf(d) { return d.slice(0, 4) + ' Q' + (Math.floor((+d.slice(5, 7) - 1) / 3) + 1); }
  function scatterChart(el, rows, median) {
    var pts = rows.filter(function (r) { return r[2] > 0 && r[1] > 0; }).map(function (r) { return { t: Date.parse(r[0] + 'T00:00:00'), v: r[1] / r[2], r: r }; });
    if (pts.length < 5) { el.innerHTML = '<p class="muted">Not enough sales to plot.</p>'; return; }
    var vs = pts.map(function (p) { return p.v; }).sort(function (a, b) { return a - b; }), lo0 = vs[Math.floor(vs.length * .01)], hi0 = vs[Math.ceil(vs.length * .99) - 1];
    pts = pts.filter(function (p) { return p.v >= lo0 * .9 && p.v <= hi0 * 1.1; });
    var W = Math.max(300, el.clientWidth || 720), H = W < 500 ? 240 : 300, L = 56, R = 14, T = 12, Bm = 28, iw = W - L - R, ih = H - T - Bm;
    var t0 = Math.min.apply(null, pts.map(function (p) { return p.t; })), t1 = Math.max.apply(null, pts.map(function (p) { return p.t; })); if (t1 - t0 < 864e5 * 60) { t0 -= 864e5 * 30; t1 += 864e5 * 30; }
    var tk = ticks(Math.min.apply(null, pts.map(function (p) { return p.v; })), Math.max.apply(null, pts.map(function (p) { return p.v; }))), lo = tk[0], hi = tk[tk.length - 1];
    var x = function (t) { return L + (t - t0) / (t1 - t0) * iw; }, y = function (v) { return T + ih - (v - lo) / (hi - lo) * ih; };
    var s = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Price per sq ft of every sale over time' }), g = svg('g', { class: 'grid' }); s.appendChild(g);
    tk.forEach(function (v) { g.appendChild(svg('line', { x1: L, x2: W - R, y1: y(v), y2: y(v) })); var t = svg('text', { x: L - 8, y: y(v) + 4, 'text-anchor': 'end', class: 'ax' }); t.textContent = fmt.format(v); s.appendChild(t); });
    var marks = [], y0 = new Date(t0).getFullYear(), y1 = new Date(t1).getFullYear();
    if ((t1 - t0) / 864e5 > 900) { var ystep = Math.max(1, Math.ceil((y1 - y0 + 1) / Math.max(2, Math.floor(iw / 80)))); for (var yr = y0; yr <= y1 + 1; yr += ystep) marks.push([Date.parse(yr + '-01-01T00:00:00'), String(yr)]); }
    else { for (var yq = y0; yq <= y1; yq++) for (var qn = 0; qn < 4; qn++) marks.push([Date.parse(yq + '-' + String(qn * 3 + 1).padStart(2, '0') + '-01T00:00:00'), 'Q' + (qn + 1) + ' ' + yq]); var qs = Math.max(1, Math.ceil(marks.length / Math.max(2, Math.floor(iw / 90)))); marks = marks.filter(function (m, i) { return i % qs === 0; }); }
    marks.forEach(function (m) { if (m[0] < t0 || m[0] > t1) return; var tx = svg('text', { x: x(m[0]), y: H - 6, 'text-anchor': 'middle', class: 'ax' }); tx.textContent = m[1]; s.appendChild(tx); g.appendChild(svg('line', { x1: x(m[0]), x2: x(m[0]), y1: T, y2: T + ih })); });
    pts.forEach(function (p) { var villa = p.r[4] === 'Villa'; s.appendChild(svg('circle', { cx: x(p.t).toFixed(1), cy: y(p.v).toFixed(1), r: 2.6, fill: villa ? 'none' : 'var(--s1)', stroke: villa ? 'var(--s1)' : 'none', 'fill-opacity': .32, 'stroke-opacity': .6 })); });
    if (median) {
      var d = '', pen = false; median.forEach(function (m) { if (m[1] == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(m[0]).toFixed(1) + ' ' + y(m[1]).toFixed(1); pen = true; });
      s.appendChild(svg('path', { d: d, fill: 'none', stroke: '#fff', 'stroke-width': 5, 'stroke-linejoin': 'round' })); s.appendChild(svg('path', { d: d, fill: 'none', stroke: 'var(--s1)', 'stroke-width': 2.2, 'stroke-linejoin': 'round' }));
    }
    var ring = svg('circle', { r: 6, fill: 'none', stroke: 'var(--s1)', 'stroke-width': 1.5, visibility: 'hidden' }); s.appendChild(ring);
    var hit = svg('rect', { x: L, y: T, width: iw, height: ih, fill: 'transparent' }); s.appendChild(hit);
    el.innerHTML = ''; el.classList.add('chart');
    var lg = document.createElement('div'); lg.innerHTML = legend([['Apartment sale', 'var(--s1)', false, 'dot']].concat(pts.some(function (p) { return p.r[4] === 'Villa'; }) ? [['Villa sale (hollow)', 'var(--s1)', false, 'dot']] : []).concat(median ? [['Quarterly median', 'var(--s1)']] : [])); el.appendChild(lg);
    el.appendChild(s); var tip = document.createElement('div'); tip.className = 'tip'; el.appendChild(tip);
    function near(ev) {
      var r = s.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width, py = (ev.clientY - r.top) * H / r.height, best = null, bd = 1e9;
      pts.forEach(function (p) { var dx = x(p.t) - px, dy = y(p.v) - py, dd = dx * dx + dy * dy; if (dd < bd) { bd = dd; best = p; } });
      if (!best || bd > 900) { tip.style.display = 'none'; ring.setAttribute('visibility', 'hidden'); return; }
      ring.setAttribute('cx', x(best.t)); ring.setAttribute('cy', y(best.v)); ring.setAttribute('visibility', 'visible');
      tip.innerHTML = '<b>' + dt(best.r[0]) + '</b><br>' + esc(best.r[3] || best.r[4]) + ', ' + n(best.r[2]) + ' sq ft<br>' + aed(best.r[1]) + ' · AED ' + n(Math.round(best.v)) + '/sq ft';
      tip.style.display = 'block'; tip.style.left = (x(best.t) / W * r.width) + 'px'; tip.style.top = (y(best.v) / H * r.height) + 'px';
    }
    hit.addEventListener('mousemove', near); hit.addEventListener('touchstart', function (e) { near(e.touches[0]); }, { passive: true }); hit.addEventListener('mouseleave', function () { tip.style.display = 'none'; ring.setAttribute('visibility', 'hidden'); });
  }
  $$('[data-scatter]').forEach(function (el) {
    var sel = el.parentNode.querySelector('select[name=b]');
    fetch(el.getAttribute('data-scatter')).then(function (r) { return r.json(); }).then(function (rows) {
      var S = SCAT[el.getAttribute('data-scatter')] = { el: el, rows: rows, median: PQ, sel: sel };
      var rooms = {}; rows.forEach(function (r) { if (r[3]) rooms[r[3]] = (rooms[r[3]] || 0) + 1; });
      if (sel) { sel.innerHTML = '<option value="">All bedrooms</option>' + Object.keys(rooms).sort().filter(function (k) { return rooms[k] >= 5; }).map(function (k) { return '<option>' + esc(k) + '</option>'; }).join(''); sel.onchange = function () { drawScat(S); }; }
      drawScat(S);
    });
  });
  function drawScat(S) { var b = S.sel && S.sel.value; scatterChart(S.el, S.rows.filter(function (r) { return !b || r[3] === b; }), b ? null : S.median); }
  function medianFrom(q) {
    var o = q.Apartment || q.Villa; if (!o) return null;
    return Object.keys(o).sort(function (a, b) { return a.replace(' Q', '') < b.replace(' Q', '') ? -1 : 1; }).map(function (k) { var y = +k.slice(0, 4), qq = +k.slice(-1); return [Date.UTC(y, (qq - 1) * 3 + 1, 15), o[k][0]]; });
  }

  /* ---------- analysis renderers (data arrives only for signed-in users) ---------- */
  var R = {
    project: function (el, d) {
      var lastY = d.yearly[d.yearly.length - 1] || [];
      el.innerHTML = '<div class="kpis"><div><b class="num">' + (d.recent_ppsf ? 'AED ' + n(d.recent_ppsf) : '–') + '</b><span>Median price per sq ft, last 12 months</span></div>' +
        '<div><b class="num">' + (d.launch_ppsf ? 'AED ' + n(d.launch_ppsf) : '–') + '</b><span>Median of its first 20 sales</span></div>' +
        '<div><b class="num ' + cls(d.since_launch_pct) + '">' + pct(d.since_launch_pct) + '</b><span>Change since first sales</span></div>' +
        '<div><b class="num ' + cls(d.yoy_pct) + '">' + pct(d.yoy_pct) + '</b><span>Last 4 quarters vs the 4 before</span></div>' +
        '<div><b class="num">' + n(d.sales) + '</b><span>Sales since ' + dt(d.first_sale) + '</span></div></div>' +
        '<h3>Price per sq ft over time</h3><p class="note muted small">Median by quarter, compared with the area' + (d.area ? ' (' + esc(d.area) + ')' : '') + '. Quarters with fewer than 5 sales are left out.</p><div class="t1"></div>' +
        '<div class="grid2" style="margin-top:22px"><div><h3>Sales per month</h3><div class="t2"></div></div><div><h3>By bedrooms, last 12 months</h3><div class="t3"></div></div></div>' +
        '<h3 style="margin-top:22px">Year by year</h3><div class="t4"></div>';
      ppsfTrend($('.t1', el), d.ppsf_q, 'Price per sq ft by quarter', d.area_ppsf_q, d.area || 'Area');
      if (d.monthly.length) barChart($('.t2', el), d.monthly.map(function (m) { return m[0]; }), d.monthly.map(function (m) { return m[1]; }), { label: 'Sales per month', fmt: function (v) { return v + ' sales'; } }); else $('.t2', el).innerHTML = '<p class="muted">No sales in the last 24 months.</p>';
      $('.t3', el).innerHTML = d.rooms.length ? table(['Bedrooms', 'Sales', 'Median price', 'AED/sq ft', 'Median size'], d.rooms.map(function (r) { return [esc(r[0]), n(r[1]), aed(r[2]), n(r[3]), n(r[4]) + ' sq ft']; }), [1, 2, 3, 4]) : '<p class="muted">Not enough recent sales by bedroom.</p>';
      $('.t4', el).innerHTML = table(['Year', 'Sales', 'Value', 'Median AED/sq ft', 'Off-plan share'], d.yearly.slice().reverse().map(function (y) { return [y[0], n(y[1]), aedM(y[2]), n(y[3]), (y[4] == null ? '–' : y[4] + '%')]; }), [1, 2, 3, 4]);
      PQ = medianFrom(d.ppsf_q); Object.keys(SCAT).forEach(function (k) { SCAT[k].median = PQ; drawScat(SCAT[k]); });
      if (d.rent) {
        var rt = d.rent, box = document.createElement('div'); box.style.marginTop = '28px'; el.appendChild(box);
        var yl = rt.yield.length ? rt.yield : rt.est_yield, est = !rt.yield.length;
        var best = yl.slice().sort(function (a, b) { return b[2] - a[2]; })[0];
        box.innerHTML = '<h2 style="margin-bottom:12px">Rents and yield</h2>' + (yl.length ? '<div class="kpis"><div><b class="num">' + best[5].toFixed(1) + '%</b><span>' + (est ? 'Estimated gross yield, ' : 'Gross yield, ') + esc(best[0]) + '</span></div><div><b class="num">' + aed(best[1]) + '</b><span>Median annual rent, ' + esc(best[0]) + (est ? ' in ' + esc(rt.area) : '') + '</span></div><div><b class="num">' + n(rt.contracts) + '</b><span>Ejari contracts for this project</span></div></div>' : '') +
          (est ? '<p class="note">No tenancies are registered here yet' + (rt.contracts ? '' : ', which is usual before handover') + '. The yield is an estimate: median rents across ' + esc(rt.area) + ' over the last 12 months against this project’s own median prices.</p>' : '<p class="note">Gross yield is the median annual rent over the last 12 months divided by the median sale price over the last 24 months, for the same bedroom count.</p>') +
          (yl.length ? table(['Bedrooms', 'Median annual rent', 'Contracts', 'Median price', 'Sales', est ? 'Estimated gross yield' : 'Gross yield'], yl.map(function (r) { return [esc(r[0]), aed(r[1]), n(r[2]), aed(r[3]), n(r[4]), '<b>' + r[5].toFixed(1) + '%</b>']; }), [1, 2, 3, 4, 5]) : '<p class="muted">Not enough rents or sales by bedroom to work out a yield.</p>') +
          '<h3 style="margin-top:24px">Rent per sq ft a year</h3><div class="rt1"></div>';
        var rq = rt.rent_psf_q.Apartment || rt.rent_psf_q.Villa ? rt.rent_psf_q : null;
        if (rq) ppsfTrend($('.rt1', box), rq, 'Rent per sq ft by quarter', rt.area_rent_psf_q, rt.area, '/sq ft a year'); else ppsfTrend($('.rt1', box), rt.area_rent_psf_q, 'Area rent per sq ft by quarter', null, null, '/sq ft a year');
        if (!rq) $('.rt1', box).insertAdjacentHTML('afterbegin', '<p class="note">Showing rents across ' + esc(rt.area) + ', since this project has no tenancies yet.</p>');
      }
    },
    area: function (el, d) {
      el.innerHTML = '<div class="kpis"><div><b class="num ' + cls(d.yoy_apartment_pct) + '">' + pct(d.yoy_apartment_pct) + '</b><span>Apartment price per sq ft, last 4 quarters vs the 4 before</span></div>' +
        '<div><b class="num ' + cls(d.yoy_villa_pct) + '">' + pct(d.yoy_villa_pct) + '</b><span>Same for villas and townhouses</span></div>' +
        (d.yearly.length ? '<div><b class="num">' + n(d.yearly[d.yearly.length - 1][1]) + '</b><span>Sales in ' + d.yearly[d.yearly.length - 1][0] + ' so far</span></div><div><b class="num">' + aedM(d.yearly[d.yearly.length - 1][2]) + '</b><span>Sales value in ' + d.yearly[d.yearly.length - 1][0] + '</span></div>' : '') + '</div>' +
        '<h3>Price per sq ft over time</h3><p class="note muted small">Median by quarter. Quarters with fewer than 5 sales are left out.</p><div class="t1"></div>' +
        '<h3 style="margin-top:22px">Sales per month, last 3 years</h3><div class="t2"></div>' +
        '<div class="grid2" style="margin-top:22px"><div><h3>Most-sold projects, last 12 months</h3><div class="t3"></div></div><div><h3>By bedrooms, last 12 months</h3><div class="t4"></div><h3 style="margin-top:18px">Price bands, last 12 months</h3><div class="t5"></div></div></div>' +
        '<h3 style="margin-top:22px">Year by year</h3><div class="t6"></div>';
      ppsfTrend($('.t1', el), d.ppsf_q, 'Price per sq ft by quarter');
      barChart($('.t2', el), d.monthly.map(function (m) { return m[0]; }), d.monthly.map(function (m) { return m[1]; }), { label: 'Sales per month', fmt: function (v) { return n(v) + ' sales'; } });
      $('.t3', el).innerHTML = d.top_projects.length ? table(['Project', 'Sales', 'AED/sq ft'], d.top_projects.map(function (p) { return ['<a href="/p/' + p[0] + '/">' + esc(p[1] || 'Project ' + p[0]) + '</a>', n(p[2]), n(p[3])]; }), [1, 2]) : '<p class="muted">No project sales in the last 12 months.</p>';
      $('.t4', el).innerHTML = d.rooms.length ? table(['Bedrooms', 'Sales', 'Median price', 'AED/sq ft'], d.rooms.map(function (r) { return [esc(r[0]), n(r[1]), aed(r[2]), n(r[3])]; }), [1, 2, 3]) : '<p class="muted">Not enough recent sales by bedroom.</p>';
      hbars($('.t5', el), d.bands);
      $('.t6', el).innerHTML = table(['Year', 'Sales', 'Value', 'Median AED/sq ft', 'Off-plan share'], d.yearly.slice().reverse().slice(0, 12).map(function (y) { return [y[0], n(y[1]), aedM(y[2]), n(y[3]), (y[4] == null ? '–' : y[4] + '%')]; }), [1, 2, 3, 4]);
    },
    developer: function (el, d) {
      var v = d.delivery, rate = v.completed_with_dates ? Math.round(v.on_time / v.completed_with_dates * 100) : null;
      el.innerHTML = '<div class="kpis"><div><b class="num">' + (rate == null ? '–' : rate + '%') + '</b><span>Completed projects finished by their planned date (' + v.on_time + ' of ' + v.completed_with_dates + ')</span></div>' +
        '<div><b class="num">' + (v.median_delay_months ? v.median_delay_months + ' months' : '–') + '</b><span>Typical delay when late</span></div>' +
        '<div><b class="num ' + (v.past_due_now ? 'down' : '') + '">' + v.past_due_now + '</b><span>Live projects past their planned date now, of ' + v.live + '</span></div></div>' +
        (v.past_due_projects.length ? '<h3>Live projects past their planned completion date</h3>' + table(['Project', 'Planned completion', 'Construction'], v.past_due_projects.map(function (p) { return ['<a href="/p/' + p[0] + '/">' + esc(p[1]) + '</a>', dt(p[2]), (p[3] == null ? 'Not inspected' : p[3].toFixed(0) + '% built')]; }), [2]) + '<div style="height:20px"></div>' : '') +
        '<h3>Price per sq ft across its projects</h3><p class="note muted small">Median by quarter across all its projects.</p><div class="t1"></div>' +
        '<div class="grid2" style="margin-top:22px"><div><h3>Sales per month</h3><div class="t2"></div></div><div><h3>Where it sells, since 2022</h3><div class="t3"></div></div></div>' +
        '<h3 style="margin-top:22px">Most-sold projects, last 12 months</h3><div class="t4"></div><h3 style="margin-top:22px">Year by year</h3><div class="t5"></div>';
      ppsfTrend($('.t1', el), d.ppsf_q, 'Price per sq ft by quarter');
      barChart($('.t2', el), d.monthly.map(function (m) { return m[0]; }), d.monthly.map(function (m) { return m[1]; }), { label: 'Sales per month', fmt: function (x) { return n(x) + ' sales'; } });
      hbars($('.t3', el), d.areas);
      $('.t4', el).innerHTML = d.top_projects.length ? table(['Project', 'Sales', 'Value', 'AED/sq ft'], d.top_projects.map(function (p) { return ['<a href="/p/' + p[0] + '/">' + esc(p[1] || 'Project ' + p[0]) + '</a>', n(p[2]), aedM(p[4]), n(p[3])]; }), [1, 2, 3]) : '<p class="muted">No sales in the last 12 months.</p>';
      $('.t5', el).innerHTML = table(['Year', 'Sales', 'Value', 'Median AED/sq ft', 'Off-plan share'], d.yearly.slice().reverse().slice(0, 12).map(function (y) { return [y[0], n(y[1]), aedM(y[2]), n(y[3]), (y[4] == null ? '–' : y[4] + '%')]; }), [1, 2, 3, 4]);
    },
    market: function (el, d) {
      var y = d.yearly[d.yearly.length - 1], y0 = d.yearly[d.yearly.length - 2];
      el.innerHTML = '<div class="kpis"><div><b class="num">' + n(y[1]) + '</b><span>Sales in ' + y[0] + ' to ' + dt(d.as_of) + '</span></div><div><b class="num">' + aedM(y[2]) + '</b><span>Sales value in ' + y[0] + '</span></div><div><b class="num">' + n(y0[1]) + '</b><span>Sales in ' + y0[0] + '</span></div><div><b class="num">' + y[4] + '%</b><span>Off-plan share in ' + y[0] + '</span></div></div>' +
        '<h3>Sales per month, last 5 years</h3><div class="t1"></div><h3 style="margin-top:22px">Dubai price per sq ft</h3><div class="t2"></div>' +
        '<div class="grid2" style="margin-top:22px"><div><h3>Busiest areas, last 12 months</h3><div class="t3"></div></div><div><h3>Top developers by sales, last 12 months</h3><div class="t4"></div></div></div>' +
        '<div class="grid2" style="margin-top:22px"><div><h3>Biggest rises in apartment price per sq ft</h3><p class="note muted small">Last 4 quarters vs the 4 before, areas with 500+ sales. A change in what sold (new launches, bigger units) moves these too.</p><div class="t5"></div></div><div><h3>Biggest falls</h3><p class="note muted small">Same measure and threshold.</p><div class="t6"></div></div></div>';
      barChart($('.t1', el), d.monthly.map(function (m) { return m[0]; }), d.monthly.map(function (m) { return m[1]; }), { label: 'Sales per month', fmt: function (x) { return n(x) + ' sales'; } });
      ppsfTrend($('.t2', el), d.ppsf_q, 'Dubai price per sq ft by quarter');
      $('.t3', el).innerHTML = table(['Area', 'Sales', 'Value', 'AED/sq ft'], d.top_areas.map(function (a) { return ['<a href="/area/' + a[1] + '/">' + esc(a[0]) + '</a>', n(a[2]), aedM(a[3]), n(a[4])]; }), [1, 2, 3]);
      $('.t4', el).innerHTML = table(['Developer', 'Sales', 'Value'], d.top_developers.map(function (a) { return ['<a href="/developer/' + a[1] + '/">' + esc(a[0]) + '</a>', n(a[2]), aedM(a[3])]; }), [1, 2]);
      var mv = function (L) { return table(['Area', 'Change', 'Sales'], L.map(function (a) { return ['<a href="/area/' + a[1] + '/">' + esc(a[0]) + '</a>', '<span class="' + cls(a[2]) + '">' + pct(a[2]) + '</span>', n(a[3])]; }), [1, 2]); };
      $('.t5', el).innerHTML = mv(d.movers_up); $('.t6', el).innerHTML = mv(d.movers_down);
    }
  };

  function lockedHTML(el) {
    var items = (el.getAttribute('data-unlocks') || '').split('|').filter(Boolean);
    return '<div class="lock"><span class="badge"><i></i>Free with sign-up</span><h3>' + esc(el.getAttribute('data-title') || 'See the full analysis') + '</h3><ul>' + items.map(function (i) { return '<li>' + esc(i) + '</li>'; }).join('') + '</ul>' +
      '<button class="btn btn-y" data-act="signup">Sign up free to see it</button> <a href="#" data-act="login" class="small" style="margin-left:10px">or log in</a></div>';
  }
  function unlockAll() {
    $$('[data-g]').forEach(function (el) {
      if (!ME) { el.innerHTML = lockedHTML(el); return; }
      fetch(el.getAttribute('data-g'), { credentials: 'same-origin' }).then(function (r) {
        if (r.status === 401) { el.innerHTML = lockedHTML(el); return; }
        if (!r.ok) { el.innerHTML = '<p class="muted">Analysis isn’t available for this page yet.</p>'; return; }
        return r.json().then(function (d) { R[el.getAttribute('data-kind')](el, d); });
      }).catch(function () { el.innerHTML = '<p class="muted">Analysis didn’t load. Refresh the page to try again.</p>'; });
    });
    var k = B.getAttribute('data-kind'), ref = B.getAttribute('data-ref');
    if (ME && k) track('view_' + k, ref, B.getAttribute('data-label'));
    $$('.members-note').forEach(function (x) { x.hidden = !!ME; });
    if (ME) $$('[data-act=watch]').forEach(function (b) { if ((ME.watch || []).indexOf(b.getAttribute('data-kind') + ':' + b.getAttribute('data-ref')) >= 0) { b.setAttribute('aria-pressed', 'true'); b.textContent = 'On your watchlist'; } });
  }
  $$('[data-g]').forEach(function (el) { el.innerHTML = lockedHTML(el); });

  api('/api/me').then(function (j) { if (j.ok) ME = j.user; paintAcct(); unlockAll(); }).catch(function () { paintAcct(); });
  if (/[?&]verified=1/.test(location.search)) setTimeout(function () { alert('Your email is confirmed. Downloads are unlocked.'); }, 300);
})();
