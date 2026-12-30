import { json } from '../../../lib/core.js';
import { leadQuery, interests } from '../../../lib/leads.js';
export async function onRequestGet({ request, env }) {
  const p = Object.fromEntries(new URL(request.url).searchParams), page = Math.max(0, parseInt(p.page || '0', 10) || 0);
  const a = leadQuery(p, { limit: 50, offset: page * 50 }), c = leadQuery(p, { count: true });
  const [rows, cnt] = await env.DB.batch([env.DB.prepare(a.sql).bind(...a.args), env.DB.prepare(c.sql).bind(...c.args)]);
  const ints = await interests(env, rows.results.map(r => r.id));
  return json({ ok: true, total: cnt.results[0].c, page, leads: rows.results.map(r => ({ ...r, interests: ints[r.id] || [] })) });
}
