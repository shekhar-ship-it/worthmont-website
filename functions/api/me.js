import { json, currentUser, publicUser, watchList } from '../../lib/core.js';
export async function onRequestGet({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false }, 200);
  return json({ ok: true, user: publicUser(u, await watchList(env, u.id)) });
}
