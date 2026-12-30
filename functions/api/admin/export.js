import { leadQuery, interests } from '../../../lib/leads.js';
export async function onRequestGet({ request, env }) {
  const p = Object.fromEntries(new URL(request.url).searchParams);
  const a = leadQuery(p, { limit: 20000 });
  const rows = (await env.DB.prepare(a.sql).bind(...a.args).all()).results;
  const ints = await interests(env, rows.slice(0, 2000).map(r => r.id));
  const q = v => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const d = s => s ? new Date(s * 1000).toISOString().slice(0, 10) : '';
  const head = ['Name', 'Email', 'Phone', 'Signed up', 'Email confirmed', 'Score', 'Intent', 'Status', 'Owner', 'Last active', 'Interests', 'First page', 'UTM source', 'UTM campaign', 'Notes'];
  const csv = [head.join(',')].concat(rows.map(r => [r.name, r.email, r.phone, d(r.created_at), r.email_verified_at ? 'Yes' : 'No', r.score, r.intent, r.status, r.owner, d(r.last_ts), (ints[r.id] || []).join('; '), r.source_page, r.utm_source, r.utm_campaign, r.notes].map(q).join(','))).join('\n');
  return new Response(csv, { headers: { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': 'attachment; filename="dxbretracker-leads.csv"', 'Cache-Control': 'no-store' } });
}
