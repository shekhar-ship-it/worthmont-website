// Analysis files under /g/ are served only to signed-in users. Raw records under /d/ stay public.
import { currentUser, json } from '../../lib/core.js';
export async function onRequest({ request, env, next }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false, error: 'Sign up or log in to see this analysis.' }, 401);
  const res = await next();
  const r = new Response(res.body, res);
  r.headers.set('Cache-Control', 'private, no-store');
  return r;
}
