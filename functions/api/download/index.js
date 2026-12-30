// CSV downloads of sales records, for signed-in users with a confirmed email.
import { json, currentUser, logEvent } from '../../../lib/core.js';
export async function onRequestGet({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false, error: 'Sign up or log in to download.' }, 401);
  if (!u.email_verified_at) return json({ ok: false, error: 'Confirm your email to download.' }, 403);
  const q = new URL(request.url).searchParams, kind = q.get('kind'), ref = q.get('ref') || '';
  if (!/^(p|a)$/.test(kind) || !/^\d{1,7}$/.test(ref)) return json({ ok: false, error: 'Unknown download.' }, 400);
  const r = await env.ASSETS.fetch(new URL(`/d/${kind}/${ref}.json`, request.url));
  if (!r.ok) return json({ ok: false, error: 'No sales to download.' }, 404);
  const rows = await r.json();
  const head = ['Date', 'Price (AED)', 'Size (sq ft)', 'Bedrooms', 'Type', 'Off-plan', kind === 'p' ? 'Building' : 'Project or building'];
  const q2 = v => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const csv = [head.join(',')].concat(rows.map(x => [x[0], x[1], x[2], x[3], x[4], x[5] ? 'Yes' : 'No', x[6]].map(q2).join(','))).join('\n') +
    '\n\nSource: Dubai Land Department open data via Data.Dubai. Downloaded from dxbretracker.com\n';
  await logEvent(env, u.id, 'download', kind + ':' + ref, '', '');
  return new Response(csv, { headers: { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': `attachment; filename="dxbretracker-${kind === 'p' ? 'project' : 'area'}-${ref}-sales.csv"`, 'Cache-Control': 'no-store' } });
}
