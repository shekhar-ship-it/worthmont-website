// Receives the website lead form, checks Cloudflare Turnstile, then passes the lead
// to the Google Apps Script web app that writes it to the WORTHMONT WEBSITE LEADS sheet
// and emails the team. Secrets live in Cloudflare Pages settings, never in the page.
// Env: TURNSTILE_SECRET, LEAD_KEY, LEAD_WEBHOOK
const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json' } });

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return json({ ok: false, error: 'Bad request.' }, 400); }
  if (d.website) return json({ ok: true }); // honeypot: bots fill hidden fields

  const s = (v, n = 300) => String(v ?? '').trim().slice(0, n);
  const lead = {
    name: s(d.name, 120), email: s(d.email, 160), phone: s(d.phone, 40),
    country: s(d.country, 80), budget: s(d.budget, 60), goal: s(d.goal, 80),
    timeline: s(d.timeline, 60), message: s(d.message, 2000), page: s(d.page, 300),
    utm_source: s(d.utm_source, 120), utm_campaign: s(d.utm_campaign, 160),
    utm_medium: s(d.utm_medium, 120), utm_content: s(d.utm_content, 160), fbclid: s(d.fbclid, 300),
  };
  if (!lead.name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(lead.email) || lead.phone.replace(/\D/g, '').length < 7)
    return json({ ok: false, error: 'Please check your name, email and phone number.' }, 400);

  const fd = new FormData();
  fd.append('secret', env.TURNSTILE_SECRET || '');
  fd.append('response', s(d.token, 2048));
  const ip = request.headers.get('CF-Connecting-IP');
  if (ip) fd.append('remoteip', ip);
  const check = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: fd })
    .then(r => r.json()).catch(() => ({ success: false }));
  if (!check.success) return json({ ok: false, error: 'The security check failed. Please try again.' }, 403);

  if (!env.LEAD_WEBHOOK) return json({ ok: false, error: 'The form is not connected yet. Please WhatsApp us.' }, 503);
  const res = await fetch(env.LEAD_WEBHOOK, {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ key: env.LEAD_KEY, ...lead }), redirect: 'follow',
  }).catch(() => null);
  let ok = false;
  if (res) { try { ok = (await res.json()).ok === true; } catch {} }
  if (!ok) return json({ ok: false, error: 'We could not save your details. Please try again or WhatsApp us.' }, 502);
  return json({ ok: true });
}

export const onRequest = () => json({ ok: false, error: 'Method not allowed.' }, 405);
