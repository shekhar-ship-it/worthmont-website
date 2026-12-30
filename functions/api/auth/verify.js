// Step 2: check the code, create the account if new, and start a 90-day session.
import { json, sha256, randHex, now, setCookie, publicUser, watchList } from '../../../lib/core.js';
export async function onRequestPost({ request, env }) {
  let b; try { b = await request.json(); } catch (e) { return json({ ok: false, error: 'Something went wrong. Try again.' }, 400); }
  const id = String(b.id || ''), code = String(b.code || '');
  const o = await env.DB.prepare('select * from otps where id = ?').bind(id).first();
  const t = now();
  if (!o || o.used || o.expires_at < t) return json({ ok: false, error: 'This code has expired. Request a new one.' });
  if (o.attempts >= 5) return json({ ok: false, error: 'Too many wrong codes. Request a new one.' });
  if ((await sha256(id + code)) !== o.code_hash) {
    await env.DB.prepare('update otps set attempts = attempts + 1 where id = ?').bind(id).run();
    return json({ ok: false, error: 'That code doesn’t match. Check it and try again.' });
  }
  await env.DB.prepare('update otps set used = 1 where id = ?').bind(id).run();
  let u = await env.DB.prepare('select * from users where phone = ?').bind(o.phone).first();
  if (!u) {
    const m = JSON.parse(o.meta || '{}');
    await env.DB.prepare(`insert into users (name, email, phone, created_at, phone_verified_at, consent_at, source_page, referrer, utm_source, utm_medium, utm_campaign, last_seen_at)
      values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`).bind(o.name, o.email, o.phone, t, t, t, m.page || '', m.ref || '', (m.utm || {}).s || '', (m.utm || {}).m || '', (m.utm || {}).c || '', t).run();
    u = await env.DB.prepare('select * from users where phone = ?').bind(o.phone).first();
    await env.DB.prepare('insert into events (user_id, ts, type, ref, label, page) values (?, ?, ?, ?, ?, ?)').bind(u.id, t, 'signup', '', '', m.page || '').run();
  } else {
    await env.DB.prepare('insert into events (user_id, ts, type, ref, label, page) values (?, ?, ?, ?, ?, ?)').bind(u.id, t, 'login', '', '', '').run();
  }
  const sid = randHex(32);
  await env.DB.prepare('insert into sessions (token_hash, user_id, created_at, expires_at) values (?, ?, ?, ?)').bind(await sha256(sid), u.id, t, t + 90 * 86400).run();
  return json({ ok: true, user: publicUser(u, await watchList(env, u.id)) }, 200, { 'Set-Cookie': setCookie('sid', sid, 90 * 86400) });
}
