"""dxbretracker data build.
Inputs : data/tx.duckdb (table tx, loaded from the DLD transactions CSVs) and data/projects.json (the Project Tracker's cleaned register).
Outputs: site/d/...  raw, public (sales records exactly as registered)
         site/g/...  analysis, served only to signed-in users (functions/g/_middleware.js enforces this)
         data/entities.json  names, slugs and raw facts the page builder needs
"""
import duckdb, json, os, re, shutil, math
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, 'site')
c = duckdb.connect(os.path.join(ROOT, 'data', 'tx.duckdb'))
P = {p['n']: p for p in json.load(open(os.path.join(ROOT, 'data', 'projects.json')))}
for p in P.values():  # the tracker page carries confirmed developer names, so group by name
    p['dn'] = p.get('dv') or ''
c.execute("create or replace table proj as select * from read_json_auto(?)", [os.path.join(ROOT, 'data', 'projects.json')])

# ---------- names ----------
AKA = {'Marsa Dubai': 'Dubai Marina', 'Burj Khalifa': 'Downtown Dubai', 'Madinat Al Mataar': 'Dubai South',
       'Hadaeq Sheikh Mohammed Bin Rashid': 'Dubai Hills Estate', 'Al Khairan First': 'Dubai Creek Harbour',
       'Al Hebiah Third': 'DAMAC Hills', 'Palm Deira': 'Dubai Islands', 'Madinat Dubai Almelaheyah': 'Dubai Maritime City',
       'Al Barsha South Fourth': 'JVC', 'Palm Jabal Ali': 'Palm Jebel Ali', 'Al Thanyah Fifth': 'JLT', 'Al Merkadh': 'Meydan',
       'Wadi Al Safa 3': 'Majan'}  # only names investors use for the whole DLD area; otherwise the dominant community (80%+) or the official name
BRANDS = ['Emaar', 'DAMAC', 'Sobha', 'Binghatti', 'Azizi', 'Danube', 'Nakheel', 'Meraas', 'Ellington', 'Omniyat', 'Select Group', 'Aldar',
          'Samana', 'Nshama', 'Deyaar', 'Imtiaz', 'Dubai Properties', 'Wasl', 'Object 1', 'Tiger', 'Reportage', 'Sobha', 'Arada', 'Majid Al Futtaim',
          'Al Habtoor', 'Prestige One', 'Damac', 'Iman', 'Pantheon', 'Vincitore', 'Ora', 'Aark', 'Beyond', 'Expo City', 'Taraf', 'Peace Homes', 'Leos',
          'Gemini', 'Mag', 'MAG', 'Condor', 'Seven Tides', 'Al Zarooni', 'Nabni', 'Siadah', 'Union Properties', 'Arabian Gulf']


def tidy(s):
    s = re.sub(r'\s+', ' ', (s or '').replace('\xa0', ' ')).strip()
    if s and s.upper() == s:
        keep = {'DAMAC', 'JVC', 'JVT', 'JLT', 'DMCC', 'DIFC', 'IMPZ', 'DWC', 'MBR', 'II', 'III', 'IV', 'LLC'}
        s = ' '.join(w if w in keep or any(ch.isdigit() for ch in w) else '-'.join(x.capitalize() for x in w.split('-')) for w in s.split(' '))
    return s


def slug(s):
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s.lower())).strip('-')[:70] or 'x'


def AR(s):
    return bool(re.search('[\u0600-\u06ff]', s or ''))


# ---------- the analysis base: market sales only ----------
c.execute("""create or replace table s as
select *, ppsm/10.7639 ppsf, sqm*10.7639 sqft, year(d) y, quarter(d) q, date_trunc('month', d) m,
 case when ptype='Unit' and psub in ('Flat','Hotel Apartment') then 'Apartment'
      when ptype='Villa' then 'Villa'
      when ptype='Unit' and psub in ('Office','Shop','Show Rooms') then 'Commercial'
      when ptype='Land' then 'Land' else 'Other' end seg
from tx where grp='Sales' and proc in ('Sell','Sell - Pre registration','Delayed Sell','Sale On Payment Plan')
 and d between '2008-01-01' and current_date and price >= 50000 and sqm >= 10""")
# outliers: keep in raw lists, drop from analysis (price per sq m beyond 4x either side of its area/segment/year median)
c.execute("""create or replace table s as select s.*, (ppsm between md/4 and md*4 and ppsm between 500 and 300000) ok
 from s join (select area_id, seg, y, median(ppsm) md from s group by all) x using (area_id, seg, y)""")
LAST = c.execute("select max(d) from s").fetchone()[0]
print('sales', c.execute("select count(*), count(*) filter (where ok) from s").fetchone(), 'last', LAST)

# area labels: an investor-recognised name, else the dominant community, else DLD's official name
areas = {}
for aid, name, n, top, share in c.execute("""select area_id, any_value(area), sum(n), arg_max(community, n), max(n)*1.0/sum(n) from
  (select area_id, area, community, count(*) n from s where y >= 2021 group by all) group by area_id""").fetchall():
    lab = AKA.get(name) or (tidy(top) if top and share >= 0.8 and 'master' not in top.lower() and not AR(top) else tidy(name))
    areas[aid] = {'id': aid, 'official': name, 'name': lab}
seen = set()
for a in sorted(areas.values(), key=lambda a: a['name']):
    sl = slug(a['name']); sl = sl if sl not in seen else slug(a['name'] + ' ' + a['official']); seen.add(sl); a['slug'] = sl

# developers: by DLD developer number, using names the Project Tracker could confirm
devs = {}
for p in P.values():
    if p.get('dv') and p.get('dn'):
        devs.setdefault(p['dn'], {'dn': p['dn'], 'name': p['dv'], 'projects': []})['projects'].append(p['n'])
ALIAS = {'Dubai Hills Estate': 'Emaar', 'Dubai Creek Harbour': 'Emaar', 'Island Oasis Properties': 'DAMAC'}  # project companies buyers know by the parent brand


def brand(nm):
    for b in BRANDS:
        if re.match(re.escape(b) + r'\b', nm, re.I):
            return {'Damac': 'DAMAC', 'Mag': 'MAG'}.get(b, b)
    nm = re.sub(r'\s+Owned by .*$', '', nm, flags=re.I)
    for k, v in ALIAS.items():
        if nm.lower().startswith(k.lower()):
            return v
    return re.sub(r'\s+(L\.?L\.?C|FZE|FZCO|FZ-LLC|PJSC|P\.J\.S\.C\.?|\(.*?\))\.?$', '', nm).strip()


merged = {}
for d in devs.values():  # group legal entities under the brand buyers know (Emaar Development, Emaar Properties -> Emaar)
    b = brand(d['name'])
    m = merged.setdefault(b, {'dn': b, 'name': b, 'short': b, 'entities': [], 'projects': []})
    m['entities'].append(d['name']); m['projects'] += d['projects']
devs = merged
for p in P.values():
    if p.get('dv'):
        p['dn'] = brand(p['dv'])
seen = set()
for d in sorted(devs.values(), key=lambda d: -len(d['projects'])):
    sl = slug(d['short']); sl = sl if sl not in seen else slug(d['short'] + ' dev'); seen.add(sl); d['slug'] = sl
c.execute("create or replace table devmap as select * from (values " + ','.join(f"({p['n']},'{p['dn'].replace("'", "''")}')" for p in P.values() if p.get('dv') and p.get('dn')) + ") t(proj, dn)")

# ---------- helpers ----------
def rows(sql, *a):
    return c.execute(sql, list(a)).fetchall()


def r0(v, nd=0):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else (round(v, nd) if nd else int(round(v)))


def write(path, obj):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    json.dump(obj, open(full, 'w'), ensure_ascii=False, separators=(',', ':'))


for sub in ('d', 'g'):
    shutil.rmtree(os.path.join(SITE, sub), ignore_errors=True)

TYPE = "coalesce(psub, ptype)"
RAWCOLS = f"strftime(d, '%Y-%m-%d'), price::bigint, round(sqft)::int, coalesce(rooms,''), {TYPE}, (reg='Off-Plan Properties')::int"
MIN_N = 5  # never publish a median built from fewer than five sales

# ---------- raw: per project (full history) ----------
proj_sales = defaultdict(list)
for r in rows(f"select proj, {RAWCOLS}, coalesce(bldg,'') from s where proj is not null order by d desc, price desc"):
    proj_sales[r[0]].append(list(r[1:]))
for n, lst in proj_sales.items():
    for r in lst:
        r[6] = tidy(r[6])
    write(f'd/p/{n}.json', lst)
print('project raw files', len(proj_sales))

# ---------- raw: per area (last 12 months) ----------
for aid, *_ in rows("select distinct area_id from s"):
    lst = [list(r[:6]) + [tidy(r[6])] for r in rows(f"select {RAWCOLS}, coalesce(proj_name, bldg, '') from s where area_id=? and d > ?::date - interval 365 day order by d desc, price desc limit 4000", aid, LAST)]
    write(f'd/a/{aid}.json', lst)

# ---------- raw: latest registered sales (home page ledger) ----------
latest = [list(r[:6]) + [tidy(r[6])] + list(r[7:]) for r in rows(f"select {RAWCOLS}, coalesce(proj_name, bldg, ''), area_id, proj from s order by d desc, price desc limit 300")]
write('d/latest.json', latest)

# ---------- analysis builders ----------
def quarterly_ppsf(where, *a):
    out = defaultdict(dict)
    for seg, y, q, md, n in rows(f"select seg, y, q, median(ppsf), count(*) from s where ok and {where} and seg in ('Apartment','Villa') group by all having count(*) >= {MIN_N} order by y, q", *a):
        out[seg][f'{y} Q{q}'] = [r0(md), n]
    return out


def monthly_volume(where, *a, months=36):
    return [[str(m)[:7], n, r0(v / 1e6)] for m, n, v in rows(
        f"select m, count(*), sum(price) from s where {where} and d > ?::date - interval {months} month group by m order by m", *a, LAST)]


def yearly(where, *a):
    return [[y, n, r0(v / 1e6), r0(md), r0(op * 100)] for y, n, v, md, op in rows(
        f"select y, count(*), sum(price), median(ppsf) filter (where ok), avg((reg='Off-Plan Properties')::int) from s where {where} group by y order by y", *a)]


def by_rooms(where, *a):
    return [[rm, n, r0(mp), r0(mf), r0(ms)] for rm, n, mp, mf, ms in rows(
        f"""select rooms, count(*), median(price), median(ppsf), median(sqft) from s where ok and {where} and rooms is not null
        and d > ?::date - interval 12 month group by rooms having count(*) >= {MIN_N} order by count(*) desc limit 10""", *a, LAST)]


def bands(where, *a):
    edges = [0, 500e3, 1e6, 1.5e6, 2e6, 3e6, 5e6, 10e6, 1e12]
    labs = ['Under 500K', '500K–1M', '1–1.5M', '1.5–2M', '2–3M', '3–5M', '5–10M', '10M+']
    cnt = dict(rows(f"""select case {' '.join(f'when price < {edges[i+1]} then {i}' for i in range(len(labs)))} end b, count(*)
        from s where {where} and d > ?::date - interval 12 month group by b""", *a, LAST))
    return [[labs[i], cnt.get(i, 0)] for i in range(len(labs))]


def change(series):  # latest four quarters vs the four before, from a quarterly series
    ks = list(series)
    if len(ks) < 8:
        return None
    def med(keys):
        vals = sorted(series[k][0] for k in keys)
        return vals[len(vals) // 2]
    now, before = med(ks[-4:]), med(ks[-8:-4])
    return r0((now / before - 1) * 100, 1) if before else None


# ---------- analysis: projects ----------
area_q = {aid: quarterly_ppsf('area_id=?', aid) for aid in areas}
G = 0
for n in proj_sales:
    w = 'proj=?'
    first = rows("select min(d), max(d), count(*), count(*) filter (where reg='Off-Plan Properties') from s where proj=?", n)[0]
    if first[2] < 3:
        continue
    q = quarterly_ppsf(w, n)
    p = P.get(n, {})
    aid = rows("select mode(area_id) from s where proj=?", n)[0][0]
    launch = rows(f"select median(ppsf) from (select ppsf from s where ok and proj=? order by d limit 20)", n)[0][0]
    recent = rows(f"select median(ppsf), count(*) from s where ok and proj=? and d > ?::date - interval 12 month", n, LAST)[0]
    write(f'g/p/{n}.json', {
        'ppsf_q': q, 'area_ppsf_q': area_q.get(aid, {}), 'area': areas.get(aid, {}).get('name'),
        'yearly': yearly(w, n), 'rooms': by_rooms(w, n), 'monthly': monthly_volume(w, n, months=24),
        'launch_ppsf': r0(launch), 'recent_ppsf': r0(recent[0]) if recent[1] >= MIN_N else None,
        'since_launch_pct': r0((recent[0] / launch - 1) * 100, 1) if launch and recent[1] >= MIN_N else None,
        'yoy_pct': change(q.get('Apartment') or q.get('Villa') or {}),
        'first_sale': str(first[0]), 'last_sale': str(first[1]), 'sales': first[2], 'offplan_sales': first[3],
    })
    G += 1
print('project analysis files', G)

# ---------- analysis: areas ----------
for aid, a in areas.items():
    w = 'area_id=?'
    top = [[pn, tidy(nm), cnt, r0(md)] for pn, nm, cnt, md in rows(f"""select proj, any_value(proj_name), count(*), median(ppsf) filter (where ok)
        from s where area_id=? and proj is not null and d > ?::date - interval 12 month group by proj order by count(*) desc limit 15""", aid, LAST)]
    comm = [[tidy(cm), cnt] for cm, cnt in rows("select community, count(*) from s where area_id=? and community is not null and y >= 2021 group by 1 order by 2 desc limit 8", aid)]
    q = area_q[aid]
    write(f'g/a/{aid}.json', {'ppsf_q': q, 'yearly': yearly(w, aid), 'monthly': monthly_volume(w, aid), 'rooms': by_rooms(w, aid),
                              'bands': bands(w, aid), 'top_projects': top, 'communities': comm,
                              'yoy_apartment_pct': change(q.get('Apartment', {})), 'yoy_villa_pct': change(q.get('Villa', {}))})

# ---------- analysis: developers ----------
TODAY = str(LAST)
for dn, d in devs.items():
    ps = [P[n] for n in d['projects']]
    done = [p for p in ps if p['s'] == 'Completed' and p.get('cd') and p.get('ed')]
    ontime = [p for p in done if p['cd'] <= p['ed']]
    delays = sorted((int((__import__('datetime').date.fromisoformat(p['cd']) - __import__('datetime').date.fromisoformat(p['ed'])).days / 30.4)) for p in done if p['cd'] > p['ed'])
    late_now = [p for p in ps if p.get('late')]
    live = [p for p in ps if p['s'] in ('Active', 'Not started', 'Pending', 'Conditional')]
    w = "proj in (select proj from devmap where dn=?)"
    top = [[pn, tidy(nm), cnt, r0(md), r0(v / 1e6)] for pn, nm, cnt, md, v in rows(f"""select proj, any_value(proj_name), count(*), median(ppsf) filter (where ok), sum(price)
        from s where {w} and d > ?::date - interval 12 month group by proj order by count(*) desc limit 15""", dn, LAST)]
    ar = [[areas[aid]['name'], cnt] for aid, cnt in rows(f"select area_id, count(*) from s where {w} and y >= 2022 group by 1 order by 2 desc limit 8", dn)]
    write(f"g/d/{d['slug']}.json", {
        'yearly': yearly(w, dn), 'monthly': monthly_volume(w, dn, months=24), 'top_projects': top, 'areas': ar, 'ppsf_q': quarterly_ppsf(w, dn),
        'delivery': {'completed_with_dates': len(done), 'on_time': len(ontime), 'late_completed': len(done) - len(ontime),
                     'median_delay_months': delays[len(delays) // 2] if delays else 0, 'live': len(live), 'past_due_now': len(late_now),
                     'past_due_projects': [[p['n'], p['p'], p['ed'], p['pc']] for p in sorted(late_now, key=lambda p: p['ed'])[:20]]}})

# ---------- analysis: whole market ----------
mk_top = [[areas[aid]['name'], areas[aid]['slug'], cnt, r0(v / 1e6), r0(md)] for aid, cnt, v, md in rows(
    "select area_id, count(*), sum(price), median(ppsf) filter (where ok) from s where d > ?::date - interval 12 month group by 1 order by 2 desc limit 20", LAST)]
mk_dev = [[devs[dn]['short'], devs[dn]['slug'], cnt, r0(v / 1e6)] for dn, cnt, v in rows(
    "select dn, count(*), sum(price) from s join devmap using (proj) where d > ?::date - interval 12 month group by 1 order by 2 desc limit 20", LAST)]
mover = []
for aid, a in areas.items():
    ch = change(area_q[aid].get('Apartment', {}))
    vol = rows("select count(*) from s where area_id=? and d > ?::date - interval 12 month", aid, LAST)[0][0]
    if ch is not None and vol >= 500:
        mover.append([a['name'], a['slug'], ch, vol])
mover.sort(key=lambda x: -x[2])
write('g/market.json', {'monthly': monthly_volume('true', months=60), 'yearly': yearly('true'), 'top_areas': mk_top, 'top_developers': mk_dev,
                        'movers_up': mover[:10], 'movers_down': mover[-10:][::-1], 'ppsf_q': quarterly_ppsf('true'), 'bands': bands('true'), 'as_of': TODAY})


# ---------- rents (Ejari contracts) ----------
PILOT = [3713, 2717, 2066, 2482, 2948, 1937, 2884, 2047, 3349, 3226]
HAS_RENT = c.execute("select count(*) from information_schema.tables where table_name = 'rent'").fetchone()[0] > 0
rent_proj_cnt = {}
if HAS_RENT:
    c.execute("create or replace table r as select * from rent where sd <= ?", [LAST])
    rent_proj_cnt = dict(rows("select proj, count(*) from r where proj is not null group by 1"))
    def rent_q(where, *a):
        out = defaultdict(dict)
        for seg, y, q, md, n in rows(f"select seg, year(sd), quarter(sd), median(rent / sqft), count(*) from r where {where} and sqft > 100 and rent / sqft between 5 and 1000 group by all having count(*) >= {MIN_N} order by 2, 3", *a):
            out[seg][f'{y} Q{q}'] = [r0(md, 1), n]
        return out
    def rent_rooms(where, *a):
        return {rm: [r0(md), n] for rm, md, n in rows(f"select rooms, median(rent), count(*) from r where {where} and rooms is not null and sd > ?::date - interval 12 month group by 1 having count(*) >= {MIN_N}", *a, LAST)}
    def price_rooms(where, *a):
        return {rm: [r0(md), n] for rm, md, n in rows(f"select rooms, median(price), count(*) from s where ok and {where} and rooms is not null and d > ?::date - interval 24 month group by 1 having count(*) >= {MIN_N}", *a, LAST)}
    def yields(rr, pr):
        out = []
        for rm in sorted(set(rr) & set(pr), key=lambda x: (0 if x == 'Studio' else int(x[0]) if x[0].isdigit() else 9)):
            out.append([rm, rr[rm][0], rr[rm][1], pr[rm][0], pr[rm][1], r0(rr[rm][0] / pr[rm][0] * 100, 1)])
        return out
    for n in PILOT:
        fn = os.path.join(SITE, f'g/p/{n}.json')
        if not os.path.exists(fn):
            continue
        g = json.load(open(fn))
        aid = rows("select mode(area_id) from s where proj=?", n)[0][0]
        own_rr, own_pr = rent_rooms('proj=?', n), price_rooms('proj=?', n)
        area_rr = rent_rooms('area_id=?', aid)
        g['rent'] = {'contracts': rent_proj_cnt.get(n, 0), 'rent_psf_q': rent_q('proj=?', n), 'area_rent_psf_q': rent_q('area_id=?', aid),
                     'rooms': [[rm, v[0], v[1]] for rm, v in sorted(own_rr.items())], 'yield': yields(own_rr, own_pr),
                     # off-plan projects have no tenants yet: estimate from rents in the same area against this project's own prices
                     'est_yield': [] if own_rr else yields(area_rr, own_pr), 'area': areas.get(aid, {}).get('name')}
        json.dump(g, open(fn, 'w'), ensure_ascii=False, separators=(',', ':'))
        lst = [[str(a), r0(b), r0(cq) if cq else None, rm or '', pt, rg] for a, b, cq, rm, pt, rg in rows(
            "select sd, rent, sqft, rooms, case when seg='Villa' then 'Villa' else 'Apartment' end, reg from r where proj=? order by sd desc limit 3000", n)]
        if lst:
            write(f'd/r/{n}.json', lst)
    print('rent analysis for pilot projects', len(PILOT))

# ---------- entities for the page builder (raw facts only) ----------
cnt_area = dict(rows("select area_id, count(*) from s where d > ?::date - interval 12 month group by 1", LAST))
cnt_proj = dict(rows("select proj, count(*) from s where proj is not null group by 1"))
proj_area = dict(rows("select proj, mode(area_id) from s where proj is not null group by 1"))
pname_tx = dict(rows("select proj, mode(proj_name) from s where proj is not null and proj_name is not null group by 1"))
dev_of = {n: dn for dn, d in devs.items() for n in d['projects']}
projects = []
for n, p in P.items():
    nm = p['p'] if not p['p'].startswith('DLD project') else tidy(pname_tx.get(n, p['p']))
    aid = proj_area.get(n)
    projects.append({'n': n, 'name': nm, 'slug': f"{n}-{slug(nm)}", 'status': p['s'], 'pc': p['pc'], 'start': p['sd'], 'end': p['ed'], 'done': p.get('cd', ''),
                     'late': p.get('late', 0), 'units': p.get('u', 0), 'villas': p.get('vl', 0), 'escrow': p.get('eb', ''), 'inspected': p.get('i', ''),
                     'dev': devs[dev_of[n]]['slug'] if n in dev_of else '', 'master_dev': p.get('md', ''),
                     'area': areas[aid]['slug'] if aid in areas else '', 'area_name': areas[aid]['name'] if aid in areas else (p.get('k') or p.get('a', '')),
                     'sales': cnt_proj.get(n, 0), 'rents': rent_proj_cnt.get(n, 0), 'pilot': n in PILOT, 'analysis': os.path.exists(os.path.join(SITE, f'g/p/{n}.json'))})
json.dump({'as_of': TODAY, 'areas': [dict(a, sales_12m=cnt_area.get(a['id'], 0)) for a in areas.values()],
           'devs': [{'dn': d['dn'], 'name': d['name'], 'short': d['short'], 'slug': d['slug'], 'projects': d['projects'], 'entities': d['entities']} for d in devs.values()],
           'projects': projects}, open(os.path.join(ROOT, 'data', 'entities.json'), 'w'), ensure_ascii=False)
print('areas', len(areas), 'developers', len(devs), 'projects', len(projects))
