import { sha256, now } from '../../../lib/core.js';
export async function onRequestGet({ request, env }) {
  const t = new URL(request.url).searchParams.get('t') || '';
  const r = t.length === 64 ? await env.DB.prepare('select * from email_tokens where token_hash = ? and expires_at > ?').bind(await sha256(t), now()).first() : null;
  if (!r) return new Response('This link has expired. Go back to DXB RE Tracker and request a new one.', { status: 400, headers: { 'Content-Type': 'text/plain' } });
  await env.DB.batch([env.DB.prepare('update users set email_verified_at = ? where id = ?').bind(now(), r.user_id), env.DB.prepare('delete from email_tokens where user_id = ?').bind(r.user_id),
    env.DB.prepare('insert into events (user_id, ts, type) values (?, ?, ?)').bind(r.user_id, now(), 'email_verified')]);
  return Response.redirect(new URL('/?verified=1', request.url).toString(), 302);
}
