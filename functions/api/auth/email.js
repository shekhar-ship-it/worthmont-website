// Sends (on staging: shows) the one-click link that confirms the user's email. Needed before downloads.
import { json, sha256, randHex, now, currentUser } from '../../../lib/core.js';
export async function onRequestPost({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false, error: 'Log in first.' }, 401);
  if (u.email_verified_at) return json({ ok: true, already: true });
  const tok = randHex(32);
  await env.DB.prepare('insert into email_tokens (token_hash, user_id, expires_at) values (?, ?, ?)').bind(await sha256(tok), u.id, now() + 86400).run();
  const link = new URL('/api/auth/email-verify?t=' + tok, request.url).toString();
  if (env.STAGING === '1') return json({ ok: true, staging_link: link });
  return json({ ok: false, error: 'Email sending isn’t switched on yet. Try again later.' }, 503);
}
