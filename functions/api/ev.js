// Activity from signed-in users feeds the lead score in the CRM.
import { json, currentUser, logEvent } from '../../lib/core.js';
const TYPES = new Set(['view_project', 'view_area', 'view_developer', 'view_market', 'view_home']);
export async function onRequestPost({ request, env }) {
  const u = await currentUser(env, request);
  if (!u) return json({ ok: false }, 401);
  let b; try { b = await request.json(); } catch (e) { return json({ ok: false }, 400); }
  if (!TYPES.has(b.type)) return json({ ok: false }, 400);
  await logEvent(env, u.id, b.type, b.ref, b.label, b.page);
  return json({ ok: true });
}
