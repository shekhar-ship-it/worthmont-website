import { json, isAdmin } from '../../../lib/core.js';
export async function onRequest({ request, env, next }) {
  if (new URL(request.url).pathname === '/api/admin/login') return next();
  if (!(await isAdmin(env, request))) return json({ ok: false, error: 'Enter the CRM access key.' }, 401);
  return next();
}
