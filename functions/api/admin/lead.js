import { json, cleanText } from '../../../lib/core.js';
import { leadQuery } from '../../../lib/leads.js';
const STATUSES = ['New', 'Contacted', 'Qualified', 'Passed to sales', 'Not interested'];
export async function onRequestGet({ request, env }) {
  const id = parseInt(new URL(request.url).searchParams.get('id'), 10);
  const a = leadQuery({}, { limit: 100000 });
  const all = await env.DB.prepare(a.sql).bind(...a.args).all();
  const lead = all.results.find(r => r.id === id);
  if (!lead) return json({ ok: false, error: 'Lead not found.' }, 404);
  const [ev, wa] = await env.DB.batch([env.DB.prepare('select ts, type, ref, label, page from events where user_id = ? order by ts desc limit 300').bind(id), env.DB.prepare('select kind, ref, label, created_at from watch where user_id = ?').bind(id)]);
  return json({ ok: true, lead, events: ev.results, watch: wa.results, statuses: STATUSES });
}
export async function onRequestPost({ request, env }) {
  let b; try { b = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  if (b.status && !STATUSES.includes(b.status)) return json({ ok: false, error: 'Unknown status.' }, 400);
  await env.DB.prepare('update users set status = coalesce(?, status), owner = coalesce(?, owner), notes = coalesce(?, notes) where id = ?')
    .bind(b.status || null, b.owner == null ? null : cleanText(b.owner, 60), b.notes == null ? null : String(b.notes).slice(0, 4000), parseInt(b.id, 10)).run();
  return json({ ok: true });
}
