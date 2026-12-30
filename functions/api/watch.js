import { json, currentUser, now, cleanText, logEvent } from '../../lib/core.js';
const KINDS = new Set(['project', 'area', 'developer']);
export async function onRequestPost({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false }, 401);
  let b; try { b = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  if (!KINDS.has(b.kind)) return json({ ok: false }, 400);
  const ref = cleanText(b.ref, 80), label = cleanText(b.label, 160);
  if (b.on) await env.DB.prepare('insert or ignore into watch (user_id, kind, ref, label, created_at) values (?, ?, ?, ?, ?)').bind(u.id, b.kind, ref, label, now()).run();
  else await env.DB.prepare('delete from watch where user_id = ? and kind = ? and ref = ?').bind(u.id, b.kind, ref).run();
  await logEvent(env, u.id, b.on ? 'watch_' + b.kind : 'unwatch_' + b.kind, ref, label);
  return json({ ok: true });
}
