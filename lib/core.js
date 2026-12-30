// Shared helpers for dxbretracker Pages Functions. Bindings: DB (D1). Vars: STAGING ("1" on staging), TURNSTILE_SECRET, ADMIN_KEY_HASH.
export const json = (obj, status = 200, headers = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...headers } });

export async function sha256(s) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
}
export function randHex(n = 32) { const a = new Uint8Array(n); crypto.getRandomValues(a); return [...a].map(x => x.toString(16).padStart(2, '0')).join(''); }
export function randCode() { const a = new Uint32Array(1); crypto.getRandomValues(a); return String(100000 + (a[0] % 900000)); }
export const now = () => Math.floor(Date.now() / 1000);

export function cookie(req, name) {
  const m = (req.headers.get('Cookie') || '').match(new RegExp('(?:^|;\\s*)' + name + '=([^;]+)'));
  return m ? m[1] : '';
}
export function setCookie(name, val, maxAge) {
  return `${name}=${val}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
}

// UAE numbers typed locally (050 123 4567) become +971501234567; everything else keeps its country code.
export function normPhone(raw) {
  let d = String(raw || '').replace(/[^\d+]/g, '');
  if (d.startsWith('+')) d = d.slice(1);
  else if (d.startsWith('00')) d = d.slice(2);
  else if (d.startsWith('0') && d.length === 10) d = '971' + d.slice(1);
  d = d.replace(/\D/g, '');
  return d.length >= 9 && d.length <= 15 ? '+' + d : '';
}
export const cleanText = (s, n = 120) => String(s || '').replace(/[\u0000-\u001f<>]/g, '').trim().slice(0, n);

export async function currentUser(env, req) {
  const sid = cookie(req, 'sid');
  if (!sid || sid.length !== 64) return null;
  const h = await sha256(sid);
  return await env.DB.prepare(`select u.* from sessions s join users u on u.id = s.user_id where s.token_hash = ? and s.expires_at > ?`).bind(h, now()).first();
}
export async function isAdmin(env, req) {
  const t = cookie(req, 'adm');
  if (!t || t.length !== 64) return false;
  const r = await env.DB.prepare(`select 1 from admin_sessions where token_hash = ? and expires_at > ?`).bind(await sha256(t), now()).first();
  return !!r;
}
export async function verifyTurnstile(env, token, ip) {
  if (!env.TURNSTILE_SECRET) return env.STAGING === '1';
  if (!token) return false;
  const f = new FormData(); f.append('secret', env.TURNSTILE_SECRET); f.append('response', token); if (ip) f.append('remoteip', ip);
  try { const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: f }); const j = await r.json(); return !!j.success; } catch (e) { return false; }
}
export function publicUser(u, watch = []) {
  return { name: u.name, email: u.email, phone: u.phone, email_verified: !!u.email_verified_at, watch };
}
export async function watchList(env, uid) {
  const r = await env.DB.prepare('select kind, ref from watch where user_id = ?').bind(uid).all();
  return r.results.map(w => w.kind + ':' + w.ref);
}
export async function logEvent(env, uid, type, ref = '', label = '', page = '') {
  await env.DB.batch([
    env.DB.prepare('insert into events (user_id, ts, type, ref, label, page) values (?, ?, ?, ?, ?, ?)').bind(uid, now(), type, cleanText(ref, 80), cleanText(label, 160), cleanText(page, 200)),
    env.DB.prepare('update users set last_seen_at = ? where id = ?').bind(now(), uid),
  ]);
}
