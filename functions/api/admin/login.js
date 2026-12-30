// The CRM is behind its own access key (only its hash is stored, in ADMIN_KEY_HASH). Five wrong tries per hour per connection.
import { json, sha256, randHex, now, setCookie } from '../../../lib/core.js';
export async function onRequestPost({ request, env }) {
  const ip = request.headers.get('CF-Connecting-IP') || '', t = now();
  const n = await env.DB.prepare('select count(*) c from admin_attempts where ip = ? and ts > ?').bind(ip, t - 3600).first();
  if (n.c >= 5) return json({ ok: false, error: 'Too many wrong keys. Try again in an hour.' }, 429);
  let b; try { b = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  if (!env.ADMIN_KEY_HASH || (await sha256(String(b.key || '').trim())) !== env.ADMIN_KEY_HASH) {
    await env.DB.prepare('insert into admin_attempts (ip, ts) values (?, ?)').bind(ip, t).run();
    return json({ ok: false, error: 'That access key isn’t right.' }, 403);
  }
  const tok = randHex(32);
  await env.DB.prepare('insert into admin_sessions (token_hash, created_at, expires_at) values (?, ?, ?)').bind(await sha256(tok), t, t + 12 * 3600).run();
  return json({ ok: true }, 200, { 'Set-Cookie': setCookie('adm', tok, 12 * 3600) });
}
