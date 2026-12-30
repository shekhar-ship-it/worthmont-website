import { json, sha256, cookie, setCookie } from '../../../lib/core.js';
export async function onRequestPost({ request, env }) {
  const sid = cookie(request, 'sid');
  if (sid) await env.DB.prepare('delete from sessions where token_hash = ?').bind(await sha256(sid)).run();
  return json({ ok: true }, 200, { 'Set-Cookie': setCookie('sid', '', 0) });
}
