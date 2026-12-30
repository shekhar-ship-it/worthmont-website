// Receives the website lead form, checks Cloudflare Turnstile, then passes the lead
// to the Google Apps Script web app that emails it to the team. Secrets live in Cloudflare Pages settings, never in the page.
// Env: TURNSTILE_SECRET, LEAD_KEY, LEAD_WEBHOOK
const json = (o, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json' } });

export async function onRequestPost({ request, env }) {
  let d;
  try { d = await request.json(); } catch { return json({ ok: false, error: 'Bad request.' }, 400); }
  if (d.website) return json({ ok: true }); // honeypot: bots fill hidden fields
  // timing trap: real people take more than a couple of seconds to fill the form
  const ms = Number(d.t);
  if (d.t !== undefined && (!Number.isFinite(ms) || ms < 2500)) return json({ ok: true });

  const s = (v, n = 300) => String(v ?? '').trim().slice(0, n);
  const lead = {
    first_name: s(d.first_name, 80), last_name: s(d.last_name, 80), email: s(d.email, 160),
    phone: s(d.phone, 40), message: s(d.message, 2600), page: s(d.page, 300), project: s(d.project, 200),
    utm_source: s(d.utm_source, 120), utm_campaign: s(d.utm_campaign, 160),
    utm_medium: s(d.utm_medium, 120), utm_content: s(d.utm_content, 160), fbclid: s(d.fbclid, 300),
  };
  // content checks: link spam and junk names are dropped quietly so bots learn nothing
  const links = (lead.message.match(/https?:\/\/|www\./gi) || []).length;
  const junkName = (n) => /https?:|www\.|@|[<>{}\[\]]/i.test(n) || !/\p{L}/u.test(n) || (n.match(/\d/g) || []).length > 2;
  if (links > 1 || junkName(lead.first_name) || junkName(lead.last_name)) return json({ ok: true });
  if (!lead.first_name || !lead.last_name || !lead.message ||
      !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(lead.email) || lead.phone.replace(/\D/g, '').length < 7)
    return json({ ok: false, error: 'Please fill in every field: first and last name, email, phone and a message.' }, 400);

  const fd = new FormData();
  fd.append('secret', env.TURNSTILE_SECRET || '');
  fd.append('response', s(d.token, 2048));
  const ip = request.headers.get('CF-Connecting-IP');
  if (ip) fd.append('remoteip', ip);
  const check = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: fd })
    .then(r => r.json()).catch(() => ({ success: false }));
  if (!check.success) return json({ ok: false, error: 'The security check failed. Please try again.' }, 403);
  const host = String(check.hostname || '');
  if (host && !/(^|\.)worthmont\.com$|\.worthmont\.pages\.dev$/.test(host))
    return json({ ok: false, error: 'The security check failed. Please try again.' }, 403);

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
