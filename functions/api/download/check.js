import { json, currentUser } from '../../../lib/core.js';
export async function onRequestGet({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false, need: 'signup' }, 401);
  if (!u.email_verified_at) return json({ ok: false, need: 'email' });
  return json({ ok: true });
}
