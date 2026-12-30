"""Builds the dxbretracker.com pages from data/entities.json (run build_data.py first).
Raw DLD facts go into the HTML; analysis is fetched by the page from /g/... and only signed-in users get it."""
import json, os, html, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, 'site')
E = json.load(open(os.path.join(ROOT, 'data', 'entities.json')))
STAGING = os.environ.get('STAGING', '1') == '1'
TS_SITEKEY = os.environ.get('TS_SITEKEY', '1x00000000000000000000AA')  # Cloudflare's public test key on staging
AS_OF = E['as_of']
esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)
AREAS = {a['slug']: a for a in E['areas']}
DEVS = {d['slug']: d for d in E['devs']}
PROJ = {p['n']: p for p in E['projects']}
LIVE = ('Active', 'Not started', 'Pending', 'Conditional')


def dt(s):
    if not s:
        return '–'
    try:
        return date.fromisoformat(s[:10]).strftime('%-d %b %Y')
    except ValueError:
        return s


def n(v):
    return '–' if v in (None, '') else f'{v:,.0f}'


def write(path, body):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w').write(body)


NAV = [('Areas', '/areas/'), ('Developers', '/developers/'), ('Projects', '/projects/'), ('Market report', '/market/')]


def page(path, title, desc, body, kind='', ref='', label='', cur=''):
    nav = ''.join(f'<a href="{u}"{" aria-current=page" if u == cur else ""}>{t}</a>' for t, u in NAV)
    stg = '<div class="stg">Staging preview. Sign-up codes and email links are shown on screen instead of being sent.</div>' if STAGING else ''
    robots = '<meta name="robots" content="noindex">' if STAGING else ''
    write(path, f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">{robots}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css?v={AS_OF}"><link rel="icon" href="/assets/icon.svg" type="image/svg+xml"></head>
<body data-kind="{kind}" data-ref="{esc(ref)}" data-label="{esc(label)}" data-ts="{TS_SITEKEY}">{stg}
<header class="top"><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i><b>DXB RE Tracker</b></a>
<button class="menu-t" aria-expanded="false" aria-label="Menu">Menu</button><nav class="nav">{nav}</nav><div class="acct"></div></div></header>
{body}
<footer><div class="wrap"><a class="pw" href="https://www.worthmont.com/" target="_blank" rel="noopener"><span>Powered by</span><b>WORTHMONT</b></a><p>Sales records, rental contracts, project status and construction progress come from Dubai Land Department open data, published through Data.Dubai. Data last updated {dt(AS_OF)}. DXB RE Tracker is not affiliated with or endorsed by Dubai Land Department or the Government of Dubai.</p>
<p>Prices are registered transaction values. Analysis is our own and is not a valuation or financial advice. Run by Worthmont Properties LLC, RERA ORN 53438. <a href="/privacy/">Privacy</a></p></div></footer>
<script src="/assets/app.js?v={AS_OF}" defer></script></body></html>''')


def search_box(ph='Search a project, area or developer'):
    return f'<div class="search"><input type="search" placeholder="{ph}" aria-label="{ph}" autocomplete="off"><div class="sr"></div></div>'


def raw_table(url, col7, title='Sales records', note=''):
    c7 = f'<th>{col7}</th>' if col7 else ''
    return f'''<section class="sec" data-raw="{url}"><h2>{title}</h2><p class="note">{note or "Every sale as registered with Dubai Land Department."} <span class="cnt"></span></p>
<div class="filters"><select name="t" aria-label="Property type"></select><select name="b" aria-label="Bedrooms"></select><select name="y" aria-label="Year"></select></div>
<div class="tblw"><table class="tbl"><thead><tr><th>Date</th><th>Type</th><th>Bedrooms</th><th class="r">Size (sq ft)</th><th class="r">Price (AED)</th><th class="r">AED per sq ft</th>{c7}</tr></thead><tbody><tr><td colspan="7" class="muted">Loading sales…</td></tr></tbody></table></div>
<button class="btn btn-g more" hidden>Show more sales</button></section>'''


def rent_table(url):
    return f'''<section class="sec" data-raw="{url}" data-rawkind="rent"><h2>Rental contracts</h2><p class="note">Every residential tenancy registered with Ejari for this project, newest first. <span class="cnt"></span></p>
<div class="filters"><select name="t" aria-label="Property type"></select><select name="b" aria-label="Bedrooms"></select><select name="y" aria-label="Year"></select></div>
<div class="tblw"><table class="tbl"><thead><tr><th>Start date</th><th>Type</th><th>Bedrooms</th><th class="r">Size (sq ft)</th><th class="r">Annual rent (AED)</th><th class="r">AED per sq ft a year</th><th>Contract</th></tr></thead><tbody><tr><td colspan="7" class="muted">Loading contracts…</td></tr></tbody></table></div>
<button class="btn btn-g more" hidden>Show more contracts</button></section>'''


def scatter(url, name):
    return f'''<section class="sec"><h2>Price trend</h2><p class="note">Every registered sale in {esc(name)}, plotted by date and price per sq ft. Hover over a point for the sale.</p>
<div class="filters"><select name="b" aria-label="Bedrooms"></select></div><div data-scatter="{url}"><p class="muted">Loading sales…</p></div>
<p class="note small members-note" style="margin:10px 0 0">Signed-in members also see the quarterly median line and how it compares with the area.</p></section>'''


LOGOS = {k: f'/assets/logos/{k}.png' for k in ('emaar', 'sobha', 'damac', 'binghatti', 'nakheel', 'aldar')}


def devlogo(dev):
    if not dev:
        return ''
    inner = f'<img src="{LOGOS[dev["slug"]]}" alt="{esc(dev["short"])}">' if dev['slug'] in LOGOS else f'<span>{esc(dev["short"])}<small>Developer</small></span>'
    return f'<a class="devlogo" href="/developer/{dev["slug"]}/" title="{esc(dev["short"])} projects">{inner}</a>'


def gated(url, kind, title, unlocks):
    return f'<section class="sec"><div data-g="{url}" data-kind="{kind}" data-title="{esc(title)}" data-unlocks="{esc("|".join(unlocks))}"></div></section>'


def build_bar(p):
    pc = p['pc']
    if p['status'] in ('Cancelled',):
        return ''
    done = p['status'] == 'Completed'
    w = 100 if done else (pc or 0)
    lab = 'Completed' if done else ('Not inspected yet' if pc is None else f'{pc:.0f}% built')
    right = f'Completed {dt(p["done"])}' if done and p['done'] else (f'Planned completion {dt(p["end"])}' + (' (date passed)' if p['late'] else '') if p['end'] else '')
    insp = f' · last inspected {dt(p["inspected"])}' if p['inspected'] and not done else ''
    return f'<div class="build"><div class="bar{" done" if done else ""}" role="img" aria-label="{esc(lab)}"><span style="width:{w:.0f}%"></span></div><div class="lab"><span><b>{esc(lab)}</b>{esc(insp)}</span><span>{esc(right)}</span></div></div>'


def mini(p):
    done = p['status'] == 'Completed'
    w = 100 if done else (p['pc'] or 0)
    return f'<span class="mini{" done" if done else ""}" aria-hidden="true"><span style="width:{w:.0f}%"></span></span>'


def proj_rows(ps):
    out = []
    for p in ps:
        st = esc(p['status']) + (' <span class="tag late">Date passed</span>' if p['late'] else '')
        pc = '100%' if p['status'] == 'Completed' else ('–' if p['pc'] is None else f'{p["pc"]:.0f}%')
        out.append(f'<tr><td><a href="/p/{p["n"]}/">{esc(p["name"])}</a></td><td>{st}</td><td>{mini(p)}{pc}</td><td>{dt(p["end"])}</td><td class="r">{n(p["units"] + p["villas"]) if (p["units"] or p["villas"]) else "–"}</td></tr>')
    return '<div class="tblw"><table class="tbl"><thead><tr><th>Project</th><th>Status</th><th>Construction</th><th>Planned completion</th><th class="r">Units</th></tr></thead><tbody>' + ''.join(out) + '</tbody></table></div>'


order = lambda p: (p['status'] not in LIVE, p['status'] != 'Completed', -(p['sales'] or 0))

# ---------- project pages ----------
for p in E['projects']:
    dev = DEVS.get(p['dev'])
    area = AREAS.get(p['area'])
    devhtml = f'<a href="/developer/{dev["slug"]}/">{esc(dev["short"])}</a>' if dev else (f'{esc(p["master_dev"])} (master developer)' if p['master_dev'] else '–')
    areahtml = f'<a href="/area/{area["slug"]}/">{esc(area["name"])}</a>' if area else esc(p['area_name'] or '–')
    facts = [('Status', esc(p['status'])), ('Developer', devhtml), ('Area', areahtml), ('Construction started', dt(p['start'])),
             ('Planned completion', dt(p['end']) + (' (date passed)' if p['late'] else '')), ('Units', n(p['units']) if p['units'] else '–'),
             ('Villas', n(p['villas']) if p['villas'] else None), ('Escrow bank', esc(p['escrow']) if p['escrow'] else None)]
    fh = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts if v is not None)
    crumb = f'<a href="/projects/">Projects</a>' + (f' / <a href="/area/{area["slug"]}/">{esc(area["name"])}</a>' if area else '')
    pilot = p.get('pilot')
    title = f'<div class="crumb">{crumb}</div><h1>{esc(p["name"])}</h1>'
    if pilot:
        title = f'<div class="headrow"><div>{title}</div>{devlogo(dev)}</div>'
    body = f'''<div class="head"><div class="wrap">{title}
<p class="sub">DLD project {p["n"]}{", " + esc(area["name"]) if area else ""}. Construction status from Dubai Land Department inspections, with every registered sale{" and rental contract" if pilot and p.get("rents") else ""}.</p>
{build_bar(p)}<dl class="facts">{fh}</dl>
<div style="margin-top:18px;display:flex;gap:10px;flex-wrap:wrap"><button class="btn btn-b" data-act="watch" data-kind="project" data-ref="{p["n"]}" data-label="{esc(p["name"])}" aria-pressed="false">Add to watchlist</button>
<button class="btn btn-g" data-act="download" data-kind="p" data-ref="{p["n"]}">Download sales (CSV)</button></div></div></div><main><div class="wrap">'''
    if pilot and p['sales'] >= 5:
        body += scatter(f'/d/p/{p["n"]}.json', p['name'])
    if p['analysis']:
        extra = (['Rent per sq ft over time and gross rental yield by bedroom'] if p.get('rents') else ['Estimated rental yield from rents across the area']) if pilot else []
        body += gated(f'/g/p/{p["n"]}.json', 'project', f'Price trends and {"rental yields" if pilot else "sales analysis"} for {p["name"]}',
                      ['Price per sq ft by quarter, compared with the area', 'Price change since its first sales and over the last year',
                       'Median price, price per sq ft and size by bedroom'] + extra + ['Sales per month and year, with off-plan share'])
    if p['sales']:
        body += raw_table(f'/d/p/{p["n"]}.json', 'Building')
    if pilot and p.get('rents'):
        body += rent_table(f'/d/r/{p["n"]}.json')
    else:
        body += '<section class="sec"><h2>Sales records</h2><p class="muted">No sales registered for this project yet.</p></section>'
    body += '</div></main>'
    page(f'p/{p["n"]}/index.html', f'{p["name"]}: construction progress and sale prices | DXB RE Tracker',
         f'{p["name"]} in {p["area_name"] or "Dubai"}: DLD construction status, planned completion and every registered sale price.', body, 'project', p['n'], p['name'], '/projects/')

# ---------- area pages ----------
by_area = {}
for p in E['projects']:
    by_area.setdefault(p['area'], []).append(p)
for a in E['areas']:
    ps = sorted(by_area.get(a['slug'], []), key=order)
    live = [p for p in ps if p['status'] in LIVE]
    alias = f' Officially {esc(a["official"])}.' if a['official'] != a['name'] else ''
    body = f'''<div class="head"><div class="wrap"><div class="crumb"><a href="/areas/">Areas</a></div><h1>{esc(a["name"])}</h1>
<p class="sub">Registered sales and projects in {esc(a["name"])}, Dubai.{alias}</p>
<div style="margin-top:18px;display:flex;gap:10px;flex-wrap:wrap"><button class="btn btn-b" data-act="watch" data-kind="area" data-ref="{a["id"]}" data-label="{esc(a["name"])}" aria-pressed="false">Add to watchlist</button>
<button class="btn btn-g" data-act="download" data-kind="a" data-ref="{a["id"]}">Download last 12 months of sales (CSV)</button></div></div></div><main><div class="wrap">'''
    body += gated(f'/g/a/{a["id"]}.json', 'area', f'{a["name"]} market analysis',
                  ['Apartment and villa price per sq ft by quarter since 2015', 'Price change over the last year', 'Sales per month and year, value and off-plan share',
                   'Most-sold projects, bedroom mix and price bands'])
    if a['sales_12m']:
        body += raw_table(f'/d/a/{a["id"]}.json', 'Project or building', 'Sales in the last 12 months', 'Every sale registered in the last 12 months, newest first.')
    if ps:
        rest = [p for p in ps if p not in live]
        body += f'<section class="sec"><h2>Projects in progress in {esc(a["name"])}</h2><p class="note">{len(live)} in progress, {len(ps)} registered with DLD in total.</p>{proj_rows(live) if live else "<p class=muted>No projects in progress.</p>"}' + (f'<details style="margin-top:16px"><summary>Completed and other projects ({len(rest)})</summary>{proj_rows(rest)}</details>' if rest else '') + '</section>'
    body += '</div></main>'
    page(f'area/{a["slug"]}/index.html', f'{a["name"]} property prices and sales | DXB RE Tracker',
         f'Registered property sales in {a["name"]}, Dubai, with projects under construction and their progress.', body, 'area', a['id'], a['name'], '/areas/')

# ---------- developer pages ----------
for d in E['devs']:
    ps = sorted([PROJ[x] for x in d['projects'] if x in PROJ], key=order)
    live = [p for p in ps if p['status'] in LIVE]
    ents = '' if d['entities'] == [d['short']] else f'<p class="sub small">Registered companies: {esc(", ".join(sorted(d["entities"])))}.</p>'
    body = f'''<div class="head"><div class="wrap"><div class="crumb"><a href="/developers/">Developers</a></div><h1>{esc(d["short"])}</h1>
<p class="sub">Projects registered with Dubai Land Department by {esc(d["short"])}, with their construction status and sales.</p>{ents}
<div style="margin-top:18px"><button class="btn btn-b" data-act="watch" data-kind="developer" data-ref="{d["slug"]}" data-label="{esc(d["short"])}" aria-pressed="false">Add to watchlist</button></div></div></div><main><div class="wrap">'''
    body += gated(f'/g/d/{d["slug"]}.json', 'developer', f'{d["short"]} track record',
                  ['How often its projects finished by their planned date, and typical delays', 'Live projects running past their planned completion date',
                   'Sales volume, value and price per sq ft across its projects', 'Its most-sold projects and the areas it sells in'])
    rest = [p for p in ps if p not in live]
    body += f'<section class="sec"><h2>Projects in progress</h2><p class="note">{len(live)} in progress, {len(ps)} registered in total.</p>{proj_rows(live) if live else "<p class=muted>No projects in progress.</p>"}' + (f'<details style="margin-top:16px"><summary>Completed and other projects ({len(rest)})</summary>{proj_rows(rest)}</details>' if rest else '') + '</section></div></main>'
    page(f'developer/{d["slug"]}/index.html', f'{d["short"]} projects, delivery record and sales | DXB RE Tracker',
         f'{d["short"]} projects in Dubai: construction status, delivery record and registered sales.', body, 'developer', d['slug'], d['short'], '/developers/')

# ---------- indexes ----------
areas_sorted = sorted(E['areas'], key=lambda a: -a['sales_12m'])
cols = ''.join(f'<a href="/area/{a["slug"]}/">{esc(a["name"])}{" <small>" + esc(a["official"]) + "</small>" if a["official"] != a["name"] else ""}</a>' for a in sorted(E['areas'], key=lambda a: a['name'].lower()))
page('areas/index.html', 'Dubai areas: property prices and sales | DXB RE Tracker', 'Every area in Dubai with registered property sales and projects.',
     f'<div class="head"><div class="wrap"><h1>Areas</h1><p class="sub">Every area in Dubai with registered sales. Names are the ones buyers use, with Dubai Land Department’s official name beside them where it differs.</p><div style="margin-top:18px">{search_box("Search an area")}</div></div></div><main><div class="wrap"><section class="sec"><div class="cols">{cols}</div></section></div></main>',
     cur='/areas/')
devs_sorted = sorted(E['devs'], key=lambda d: -len(d['projects']))
dcols = ''.join(f'<a href="/developer/{d["slug"]}/">{esc(d["short"])} <small>{len(d["projects"])} projects</small></a>' for d in sorted(E['devs'], key=lambda d: d['short'].lower()))
page('developers/index.html', 'Dubai developers: projects and delivery records | DXB RE Tracker', 'Dubai developers with their registered projects, construction status and sales.',
     f'<div class="head"><div class="wrap"><h1>Developers</h1><p class="sub">Developers whose projects are registered with Dubai Land Department, grouped under the brand names buyers know.</p><div style="margin-top:18px">{search_box("Search a developer")}</div></div></div><main><div class="wrap"><section class="sec"><div class="cols">{dcols}</div></section></div></main>',
     cur='/developers/')
live_ps = sorted([p for p in E['projects'] if p['status'] in LIVE], key=lambda p: -(p['sales'] or 0))
page('projects/index.html', 'Dubai projects under construction | DXB RE Tracker', 'Every off-plan project in Dubai with DLD construction progress and planned completion.',
     f'<div class="head"><div class="wrap"><h1>Projects</h1><p class="sub">{len(live_ps):,} projects in progress across Dubai, with construction progress from Dubai Land Department inspections. Search for any of the {len(E["projects"]):,} registered projects, including completed ones.</p><div style="margin-top:18px">{search_box("Search a project")}</div></div></div><main><div class="wrap"><section class="sec"><h2>In progress, most sold first</h2>{proj_rows(live_ps[:400])}<p class="note small" style="margin-top:12px">Showing the 400 most-sold. Use search to find the rest.</p></section></div></main>',
     cur='/projects/')
page('market/index.html', 'Dubai property market report | DXB RE Tracker', 'Monthly Dubai property market report built from every registered sale.',
     '<div class="head"><div class="wrap"><h1>Dubai market report</h1><p class="sub">Built from every sale registered with Dubai Land Department, updated as new data arrives.</p></div></div><main><div class="wrap">' +
     gated('/g/market.json', 'market', 'The full Dubai market report', ['Sales per month for the last 5 years and price per sq ft since 2015', 'Busiest areas and top developers over the last 12 months', 'Areas where prices rose and fell most', 'Off-plan share of the market']) + '</div></main>',
     'market', 'market', 'Market report', '/market/')

# ---------- home ----------
pop = ''.join(f'<a href="/area/{a["slug"]}/">{esc(a["name"])}</a>' for a in areas_sorted[:18])
popd = ''.join(f'<a href="/developer/{d["slug"]}/">{esc(d["short"])}</a>' for d in devs_sorted[:12])
home = f'''<section class="hero"><div class="wrap"><h1>Every Dubai property transaction, in one place</h1>
<p>Every sale and rental registered with Dubai Land Department, next to each project’s construction progress. Search a building, a community or a developer.</p>{search_box()}</div></section>
<main><div class="wrap">
{raw_table("/d/latest.json", "Project or building", "Latest registered sales", "The most recent sales registered with Dubai Land Department, as recorded.")}
<section class="sec"><h2>Free with sign-up</h2><p class="note">Raw sales records are open to everyone. Sign up to see what they add up to.</p>
<div class="unlock"><div><h3>Price trends</h3><p class="muted">Price per sq ft by quarter for every area and project, and how it compares with the area around it.</p></div>
<div><h3>Developer track records</h3><p class="muted">How often each developer finished on time, how late it ran, and which live projects are past their date.</p></div>
<div><h3>Reports and downloads</h3><p class="muted">The Dubai market report, bedroom and price-band breakdowns, and sales records as CSV.</p></div></div>
<p style="margin-top:18px"><button class="btn btn-y" data-act="signup">Sign up free</button></p></section>
<div class="grid2"><section class="sec"><h2>Busiest areas</h2><div class="cols" style="columns:2 160px">{pop}</div><p class="small" style="margin-top:10px"><a href="/areas/">All areas</a></p></section>
<section class="sec"><h2>Developers</h2><div class="cols" style="columns:2 160px">{popd}</div><p class="small" style="margin-top:10px"><a href="/developers/">All developers</a></p></section></div>
</div></main>'''
page('index.html', 'DXB RE Tracker: every Dubai property transaction in one place', 'Every Dubai property sale and rental registered with Dubai Land Department, with the construction progress of every project.', home, 'home', '', 'Home', '/')

page('privacy/index.html', 'Privacy | DXB RE Tracker', 'How DXB RE Tracker uses your details.', '''<div class="head"><div class="wrap"><h1>Privacy</h1></div></div><main><div class="wrap"><section class="sec" style="max-width:780px">
<p>DXB RE Tracker is run by Worthmont Properties LLC, a real estate brokerage in Dubai (RERA ORN 53438).</p>
<h3>What we collect</h3><p>When you sign up we keep your name, email and mobile number, the pages and reports you look at while signed in, and your watchlist.</p>
<h3>How we use it</h3><p>To give you access to the analysis and downloads, to send the codes and links that keep your account secure, and, because you agreed when signing up, for Worthmont Properties to contact you about property by phone, WhatsApp or email.</p>
<h3>What we don’t do</h3><p>We don’t sell your details or share them with developers or other agencies.</p>
<h3>Your choices</h3><p>To stop being contacted, or to have your account and details deleted, email <a href="mailto:hello@worthmont.com">hello@worthmont.com</a> and we’ll do it within 30 days.</p>
</section></div></main>''')

# ---------- search index (names only) ----------
idx = []
for a in areas_sorted:
    idx.append([a['name'], f'/area/{a["slug"]}/', 'Area', a['official'] if a['official'] != a['name'] else '', (a['name'] + ' ' + a['official']).lower()])
for d in devs_sorted:
    idx.append([d['short'], f'/developer/{d["slug"]}/', 'Developer', '', (d['short'] + ' ' + ' '.join(d['entities'])).lower()])
for p in sorted(E['projects'], key=lambda p: -(p['sales'] or 0)):
    idx.append([p['name'], f'/p/{p["n"]}/', 'Project', p['area_name'] or '', (p['name'] + ' ' + str(p['n']) + ' ' + (p['area_name'] or '')).lower()])
os.makedirs(os.path.join(SITE, 'd'), exist_ok=True)
json.dump(idx, open(os.path.join(SITE, 'd', 'search.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
write('assets/icon.svg', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><defs><pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#f5c518"/><rect width="3" height="8" fill="#14213d"/></pattern></defs><rect width="32" height="32" rx="4" fill="url(#h)"/></svg>')
write('_headers', '/g/*\n  Cache-Control: private, no-store\n/d/*\n  Cache-Control: public, max-age=3600\n/assets/*\n  Cache-Control: public, max-age=86400\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n')
print('pages built', sum(len(f) for _, _, f in os.walk(SITE)), 'files')
