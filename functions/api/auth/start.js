// Step 1 of sign-up or log-in: check the details, stop bots, and issue a 6-digit code for the mobile number.
import { json, sha256, randHex, randCode, now, normPhone, cleanText, verifyTurnstile } from '../../../lib/core.js';
const BAD = { ok: false };
export async function onRequestPost({ request, env }) {
  let b; try { b = await request.json(); } catch (e) { return json({ ...BAD, error: 'Something went wrong. Refresh the page and try again.' }, 400); }
  const ip = request.headers.get('CF-Connecting-IP') || '';
  const mode = b.mode === 'login' ? 'login' : 'signup';
  if (b.company) return json({ ok: true, id: randHex(16), to: 'your mobile' }); // honeypot: pretend it worked
  const phone = normPhone(b.phone);
  if (!phone) return json({ ...BAD, error: 'Enter your mobile number with the country code, like +971 50 123 4567.' });
  const first = cleanText(b.first, 40), last = cleanText(b.last, 40), email = cleanText(b.email, 120).toLowerCase();
  if (mode === 'signup') {
    if (!first) return json({ ...BAD, error: 'Enter your first name.' });
    if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/.test(email)) return json({ ...BAD, error: 'Enter a valid email address.' });
    if (!b.consent) return json({ ...BAD, error: 'Tick the box to agree before signing up.' });
  }
  if (!(await verifyTurnstile(env, b.ts, ip))) return json({ ...BAD, error: 'We couldn’t confirm you’re not a bot. Complete the check and try again.' });
  const t = now();
  const lim = await env.DB.batch([
    env.DB.prepare('select count(*) c from otps where phone = ? and created_at > ?').bind(phone, t - 900),
    env.DB.prepare('select count(*) c from otps where ip = ? and created_at > ?').bind(ip, t - 3600),
  ]);
  if (lim[0].results[0].c >= 3) return json({ ...BAD, error: 'Too many codes sent to this number. Wait 15 minutes and try again.' });
  if (lim[1].results[0].c >= 10) return json({ ...BAD, error: 'Too many attempts from this connection. Try again in an hour.' });
  const byPhone = await env.DB.prepare('select id, email from users where phone = ?').bind(phone).first();
  if (mode === 'login' && !byPhone) return json({ ...BAD, error: 'No account uses that number. Sign up free instead.' });
  if (mode === 'signup' && !byPhone) {
    const byEmail = await env.DB.prepare('select id from users where email = ?').bind(email).first();
    if (byEmail) return json({ ...BAD, error: 'That email is already registered with another mobile number. Log in with that number instead.' });
  }
  const id = randHex(16), code = randCode();
  const meta = JSON.stringify({ page: cleanText(b.page, 200), ref: cleanText(b.ref, 300), utm: b.utm && typeof b.utm === 'object' ? { s: cleanText(b.utm.utm_source, 80), m: cleanText(b.utm.utm_medium, 80), c: cleanText(b.utm.utm_campaign, 120) } : {} });
  await env.DB.prepare('insert into otps (id, mode, phone, email, name, code_hash, created_at, expires_at, ip, meta) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)')
    .bind(id, byPhone ? 'login' : 'signup', phone, email, (first + ' ' + last).trim(), await sha256(id + code), t, t + 600, ip, meta).run();
  const masked = phone.slice(0, 4) + ' ••• ' + phone.slice(-4);
  if (env.STAGING === '1') return json({ ok: true, id, to: masked, staging_code: code });
  // Production: send the code by WhatsApp or SMS here (provider to be connected).
  return json({ ...BAD, error: 'Verification by SMS isn’t switched on yet. Try again later.' }, 503);
}
