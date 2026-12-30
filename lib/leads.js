// Lead scoring and filters for the built-in CRM. Score: what a person did while signed in, weighted toward buying signals.
import { now } from './core.js';
export const HOT = 20;
const BASE = `with ev as (
  select user_id,
    count(distinct case when type = 'view_project' then ref end) pv,
    count(distinct case when type = 'view_area' then ref end) av,
    count(distinct case when type = 'view_developer' then ref end) dv,
    sum(type = 'view_market') mv, sum(type = 'download') dl, sum(type like 'watch_%') wa,
    max(ts) last_ts, count(distinct date(ts, 'unixepoch')) days
  from events group by user_id),
l as (select u.*, coalesce(pv, 0) pv, coalesce(av, 0) av, coalesce(dv, 0) dv, coalesce(mv, 0) mv, coalesce(dl, 0) dl, coalesce(wa, 0) wa, coalesce(days, 1) days, coalesce(last_ts, u.created_at) last_ts,
    3 * coalesce(pv, 0) + 2 * coalesce(av, 0) + 2 * coalesce(dv, 0) + 2 * min(coalesce(mv, 0), 3) + 6 * coalesce(dl, 0) + 10 * coalesce(wa, 0)
      + 4 * (coalesce(days, 1) - 1) + case when coalesce(last_ts, u.created_at) > ?1 then 5 else 0 end score,
    case when coalesce(wa, 0) > 0 or coalesce(pv, 0) >= 3 then 'Comparing projects' when coalesce(dv, 0) >= 2 then 'Checking developers'
         when coalesce(av, 0) >= 3 then 'Researching areas' when coalesce(mv, 0) > 0 then 'Following the market' else 'Browsing' end intent
  from users u left join ev on ev.user_id = u.id)`;

export function leadQuery(p, { limit = 50, offset = 0, count = false } = {}) {
  const t = now(), args = [t - 3 * 86400], w = [];
  const add = (sql, ...v) => { w.push(sql.replace(/\?/g, () => '?' + (args.push(v.shift()), args.length))); };
  if (p.q) { const s = '%' + p.q.toLowerCase() + '%'; add('(lower(name) like ? or lower(email) like ? or phone like ?)', s, s, s); }
  if (p.status) add('status = ?', p.status);
  if (p.intent) add('intent = ?', p.intent);
  if (p.min_score) add('score >= ?', Number(p.min_score) || 0);
  if (p.verified === '1') w.push('email_verified_at is not null');
  if (p.hot === '1') add(`score >= ? and last_ts > ?`, HOT, t - 7 * 86400);
  if (p.since) add('created_at >= ?', Math.floor(new Date(p.since + 'T00:00:00+04:00').getTime() / 1000) || 0);
  if (p.interest) add(`id in (select user_id from events where lower(label) like ? union select user_id from watch where lower(label) like ?)`, '%' + p.interest.toLowerCase() + '%', '%' + p.interest.toLowerCase() + '%');
  const where = w.length ? ' where ' + w.join(' and ') : '';
  if (count) return { sql: `${BASE} select count(*) c from l${where}`, args };
  const order = { newest: 'created_at desc', seen: 'last_ts desc' }[p.sort] || 'score desc, last_ts desc';
  return { sql: `${BASE} select id, name, email, phone, created_at, email_verified_at, source_page, utm_source, utm_campaign, status, owner, notes, pv, av, dv, mv, dl, wa, days, last_ts, score, intent from l${where} order by ${order} limit ${limit} offset ${offset}`, args };
}

export async function interests(env, ids) {
  if (!ids.length) return {};
  const r = await env.DB.prepare(`select user_id, label, count(*) c from events where user_id in (${ids.map(() => '?').join(',')}) and label <> '' and type like 'view_%' group by 1, 2 order by c desc`).bind(...ids).all();
  const w = await env.DB.prepare(`select user_id, label from watch where user_id in (${ids.map(() => '?').join(',')})`).bind(...ids).all();
  const o = {};
  for (const x of w.results) (o[x.user_id] = o[x.user_id] || []).push('Watching ' + x.label);
  for (const x of r.results) { const a = (o[x.user_id] = o[x.user_id] || []); if (a.length < 5 && !a.includes('Watching ' + x.label)) a.push(x.label); }
  return o;
}
