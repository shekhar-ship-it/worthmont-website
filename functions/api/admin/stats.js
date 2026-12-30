// Overview numbers for the CRM and the morning digest: sign-ups by day, where they came from, hot and cooling leads.
import { json, now } from '../../../lib/core.js';
import { leadQuery, interests, HOT } from '../../../lib/leads.js';
export async function onRequestGet({ env }) {
  const t = now(), day = 86400;
  const [days, src, tot] = await env.DB.batch([
    env.DB.prepare(`select date(created_at + 4 * 3600, 'unixepoch') d, count(*) c, sum(email_verified_at is not null) v from users where created_at > ? group by 1 order by 1`).bind(t - 30 * day),
    env.DB.prepare(`select coalesce(nullif(source_page, ''), '(unknown)') p, count(*) c from users where created_at > ? group by 1 order by 2 desc limit 15`).bind(t - 30 * day),
    env.DB.prepare(`select count(*) c, sum(email_verified_at is not null) v, sum(created_at > ?) d1, sum(created_at > ?) d7 from users`).bind(t - day, t - 7 * day),
  ]);
  const h = leadQuery({ hot: '1' }, { limit: 15 });
  const hot = (await env.DB.prepare(h.sql).bind(...h.args).all()).results;
  const c = leadQuery({ min_score: String(HOT) }, { limit: 200, });
  const cooling = (await env.DB.prepare(c.sql).bind(...c.args).all()).results.filter(r => r.last_ts < t - 3 * day && r.last_ts > t - 14 * day).slice(0, 10);
  const ints = await interests(env, hot.concat(cooling).map(r => r.id));
  const add = r => ({ ...r, interests: ints[r.id] || [] });
  return json({ ok: true, days: days.results, sources: src.results, totals: tot.results[0], hot: hot.map(add), cooling: cooling.map(add), hot_threshold: HOT });
}
