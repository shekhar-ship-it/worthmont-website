(function () {
  'use strict';
  var $ = function (s, e) { return (e || document).querySelector(s); }, app = $('#app'), side = $('.side'), F = {}, PAGE = 0;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var d = function (t) { return t ? new Date(t * 1000).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Dubai' }) : '–'; };
  var ago = function (t) { var s = Date.now() / 1000 - t; return s < 3600 ? Math.max(1, Math.round(s / 60)) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago'; };
  function get(u) { return fetch(u, { credentials: 'same-origin' }).then(function (r) { if (r.status === 401) { location.reload(); throw 0; } return r.json(); }); }
  function post(u, b) { return fetch(u, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then(function (r) { return r.json(); }); }
  var EV = { signup: 'Signed up', login: 'Logged in', email_verified: 'Confirmed email', view_project: 'Viewed project', view_area: 'Viewed area', view_developer: 'Viewed developer', view_market: 'Read the market report', view_home: 'Visited home page', download: 'Downloaded sales', watch_project: 'Watched project', watch_area: 'Watched area', watch_developer: 'Watched developer', unwatch_project: 'Stopped watching project', unwatch_area: 'Stopped watching area', unwatch_developer: 'Stopped watching developer' };
  function row(l, hot) {
    return '<tr class="click' + (hot ? ' hotrow' : '') + '" data-id="' + l.id + '"><td><b>' + esc(l.name) + '</b><br><span class="small muted">' + esc(l.phone) + '<br>' + esc(l.email) + (l.email_verified_at ? ' ✓' : '') + '</span></td><td class="score r">' + l.score + '</td><td>' + esc(l.intent) + '</td><td>' + (l.interests || []).map(function (i) { return '<span class="pill">' + esc(i) + '</span>'; }).join('') + '</td><td>' + ago(l.last_ts) + '</td><td>' + esc(l.status) + (l.owner ? '<br><span class="small muted">' + esc(l.owner) + '</span>' : '') + '</td></tr>';
  }
  var HEAD = '<thead><tr><th>Lead</th><th class="r">Score</th><th>Intent</th><th>Interested in</th><th>Last active</th><th>Status</th></tr></thead>';
  function shell() {
    app.innerHTML = '<div class="tabs" role="tablist"><button role="tab" aria-selected="true" data-tab="today">Today</button><button role="tab" aria-selected="false" data-tab="all">All leads</button></div><div id="tab"></div>';
    app.addEventListener('click', function (e) {
      var t = e.target.closest('[data-tab]'); if (t) { app.querySelectorAll('[data-tab]').forEach(function (b) { b.setAttribute('aria-selected', b === t); }); (t.dataset.tab === 'today' ? today : all)(); }
      var r = e.target.closest('tr[data-id]'); if (r) open(r.dataset.id);
    });
    today();
  }
  function today() {
    get('/api/admin/stats').then(function (s) {
      var T = s.totals, mx = Math.max.apply(null, s.days.map(function (x) { return x.c; }).concat([1]));
      $('#tab').innerHTML = '<div class="kpis"><div><b>' + (T.d1 || 0) + '</b><span>Sign-ups, last 24 hours</span></div><div><b>' + (T.d7 || 0) + '</b><span>Last 7 days</span></div><div><b>' + (T.c || 0) + '</b><span>All sign-ups</span></div><div><b>' + (T.v || 0) + '</b><span>Confirmed emails</span></div></div>' +
        '<section class="sec"><h2>Hot leads to call today</h2><p class="note">Score ' + s.hot_threshold + '+ and active in the last 7 days, highest first.</p>' + (s.hot.length ? '<div class="tblw"><table class="tbl">' + HEAD + '<tbody>' + s.hot.map(function (l) { return row(l, 1); }).join('') + '</tbody></table></div>' : '<p class="muted">No hot leads yet. They appear here once signed-up users start viewing, watching and downloading.</p>') + '</section>' +
        '<section class="sec"><h2>Going cold</h2><p class="note">Were hot, quiet for 3 to 14 days.</p>' + (s.cooling.length ? '<div class="tblw"><table class="tbl">' + HEAD + '<tbody>' + s.cooling.map(function (l) { return row(l); }).join('') + '</tbody></table></div>' : '<p class="muted">No cooling leads.</p>') + '</section>' +
        '<div class="grid2"><section class="sec"><h2>Sign-ups per day, last 30 days</h2>' + (s.days.length ? '<div class="hbar">' + s.days.map(function (x) { return '<span>' + x.d + '</span><div class="b" style="width:' + (x.c / mx * 100) + '%"></div><span>' + x.c + '</span>'; }).join('') + '</div>' : '<p class="muted">No sign-ups yet.</p>') + '</section>' +
        '<section class="sec"><h2>Pages people signed up from</h2>' + (s.sources.length ? '<div class="tblw"><table class="tbl"><tbody>' + s.sources.map(function (x) { return '<tr><td><a href="' + esc(x.p) + '" target="_blank">' + esc(x.p) + '</a></td><td class="r">' + x.c + '</td></tr>'; }).join('') + '</tbody></table></div>' : '<p class="muted">No sign-ups yet.</p>') + '</section></div>';
    });
  }
  function all() {
    $('#tab').innerHTML = '<form id="flt" class="filters"><input type="search" name="q" placeholder="Name, email or phone"><input type="search" name="interest" placeholder="Interested in (project, area, developer)">' +
      '<select name="intent"><option value="">Any intent</option><option>Comparing projects</option><option>Checking developers</option><option>Researching areas</option><option>Following the market</option><option>Browsing</option></select>' +
      '<select name="status"><option value="">Any status</option><option>New</option><option>Contacted</option><option>Qualified</option><option>Passed to sales</option><option>Not interested</option></select>' +
      '<select name="sort"><option value="">Highest score</option><option value="newest">Newest sign-ups</option><option value="seen">Recently active</option></select>' +
      '<label class="small"><input type="checkbox" name="hot" value="1"> Hot only</label><label class="small"><input type="checkbox" name="verified" value="1"> Email confirmed</label><label class="small">Signed up since <input type="date" name="since"></label>' +
      '<button class="btn btn-b">Filter</button><a class="btn btn-g" id="exp" href="#">Export CSV</a></form><div id="res"></div>';
    var f = $('#flt');
    f.addEventListener('submit', function (e) { e.preventDefault(); PAGE = 0; load(); });
    f.addEventListener('change', function () { PAGE = 0; load(); });
    $('#exp').addEventListener('click', function (e) { e.preventDefault(); location.href = '/api/admin/export?' + qs(); });
    load();
  }
  function qs() { var f = $('#flt'), p = new URLSearchParams(); new FormData(f).forEach(function (v, k) { if (v) p.set(k, v); }); p.set('page', PAGE); return p.toString(); }
  function load() {
    get('/api/admin/leads?' + qs()).then(function (j) {
      $('#res').innerHTML = '<p class="note">' + j.total + ' lead' + (j.total === 1 ? '' : 's') + '</p>' + (j.leads.length ? '<div class="tblw"><table class="tbl">' + HEAD + '<tbody>' + j.leads.map(function (l) { return row(l); }).join('') + '</tbody></table></div>' : '<p class="muted">No leads match these filters.</p>') +
        (j.total > 50 ? '<p style="margin-top:12px">' + (PAGE ? '<button class="btn btn-g" id="pv">Previous</button> ' : '') + ((PAGE + 1) * 50 < j.total ? '<button class="btn btn-g" id="nx">Next</button>' : '') + '</p>' : '');
      var pv = $('#pv'), nx = $('#nx'); if (pv) pv.onclick = function () { PAGE--; load(); }; if (nx) nx.onclick = function () { PAGE++; load(); };
    });
  }
  function open(id) {
    get('/api/admin/lead?id=' + id).then(function (j) {
      var l = j.lead;
      side.innerHTML = '<button class="btn btn-g" id="cl" style="float:right">Close</button><h2>' + esc(l.name) + '</h2><p><a href="tel:' + esc(l.phone) + '">' + esc(l.phone) + '</a> · <a href="https://wa.me/' + esc(l.phone.replace('+', '')) + '" target="_blank">WhatsApp</a><br><a href="mailto:' + esc(l.email) + '">' + esc(l.email) + '</a>' + (l.email_verified_at ? ' (confirmed)' : ' (not confirmed)') + '</p>' +
        '<div class="kpis"><div><b>' + l.score + '</b><span>Score</span></div><div><b style="font-size:17px">' + esc(l.intent) + '</b><span>Intent</span></div><div><b style="font-size:17px">' + l.days + '</b><span>Active days</span></div></div>' +
        '<p class="small muted">Signed up ' + d(l.created_at) + ' from ' + esc(l.source_page || 'unknown page') + (l.utm_source ? ', campaign ' + esc(l.utm_source + ' / ' + l.utm_campaign) : '') + '</p>' +
        '<label class="small" for="st">Status</label><br><select id="st">' + j.statuses.map(function (s) { return '<option' + (s === l.status ? ' selected' : '') + '>' + s + '</option>'; }).join('') + '</select> ' +
        '<input id="ow" type="text" placeholder="Owner" value="' + esc(l.owner) + '" style="width:160px"><br><label class="small" for="nt" style="display:block;margin-top:10px">Notes</label><textarea id="nt" rows="4" style="width:100%">' + esc(l.notes) + '</textarea><button class="btn btn-y" id="sv" style="margin-top:8px">Save</button> <span id="svd" class="small muted"></span>' +
        (j.watch.length ? '<h3 style="margin-top:20px">Watchlist</h3><p>' + j.watch.map(function (w) { return '<span class="pill">' + esc(w.label || w.ref) + '</span>'; }).join('') + '</p>' : '') +
        '<h3 style="margin-top:20px">Activity</h3><div class="tl">' + j.events.map(function (e) { var u = e.type === 'view_project' || e.type === 'watch_project' ? '/p/' + e.ref + '/' : e.page; return '<div><small>' + d(e.ts) + '</small> ' + esc(EV[e.type] || e.type) + (e.label ? ': ' + (u ? '<a href="' + esc(u) + '" target="_blank">' + esc(e.label) + '</a>' : esc(e.label)) : '') + '</div>'; }).join('') + '</div>';
      side.classList.add('on');
      $('#cl').onclick = function () { side.classList.remove('on'); };
      $('#sv').onclick = function () { post('/api/admin/lead', { id: l.id, status: $('#st').value, owner: $('#ow').value, notes: $('#nt').value }).then(function (r) { $('#svd').textContent = r.ok ? 'Saved' : 'Couldn’t save. Try again.'; }); };
    });
  }
  fetch('/api/admin/stats', { credentials: 'same-origin' }).then(function (r) { if (r.ok) shell(); });
  $('#lg').addEventListener('submit', function (e) {
    e.preventDefault();
    post('/api/admin/login', { key: $('#key').value }).then(function (j) { if (j.ok) shell(); else $('.err').textContent = j.error || 'That access key isn’t right.'; });
  });
})();
