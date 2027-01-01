"""Builds site/project-tracker/index.html from DLD's open-data project export (content/dld_projects_*.csv)."""
import re, json, glob, os, html as H
from datetime import datetime
from site_header import header

ROOT = os.path.dirname(os.path.abspath(__file__))
import csv
REG = sorted(glob.glob(os.path.join(ROOT, 'content', 'dld_register_*.csv')))[-1]
SRC = sorted(glob.glob(os.path.join(ROOT, 'content', 'dld_projects_*.csv')))[-1]
EN = json.load(open(os.path.join(ROOT, 'content', 'dld_english_names.json')))
REG_D = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(REG)).group(1)
SRC_D = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(SRC)).group(1)
STAMP = max(REG_D, SRC_D)
AR = re.compile('[\u0600-\u06FF]')

# 1) Latest DLD open-data export (English, has inspection dates). Quotes inside fields aren't escaped.
t = open(SRC, encoding='utf-8-sig').read().replace('\r', '')
hdr, body = t.split('\n', 1)
COLS = hdr.split(',')
starts = [m.start() for m in re.finditer(r'(?m)^"\d+","', body)]
NEW = {}
for a, b in zip(starts, starts[1:] + [len(body)]):
    f = body[a:b].strip()[1:-1].split('","')
    if len(f) == len(COLS):
        d = dict(zip(COLS, f)); NEW[d['PROJECT_NUMBER']] = d
DEV_EN = {d['DEVELOPER_NUMBER']: d['DEVELOPER_EN'] for d in NEW.values()}
# 2) Full DLD projects register (Dubai Pulse format; names mostly Arabic, translated in content/dld_english_names.json)
REGROWS = list(csv.DictReader(open(REG, encoding='utf-8-sig', newline='')))

AKA = {  # official DLD area name -> name investors search for
    'Marsa Dubai': 'Dubai Marina', 'Burj Khalifa': 'Downtown Dubai', 'Madinat Al Mataar': 'Dubai South',
    'Hadaeq Sheikh Mohammed Bin Rashid': 'Dubai Hills Estate', 'Al Khairan First': 'Dubai Creek Harbour',
    'Al Hebiah Third': 'DAMAC Hills', 'Palm Deira': 'Dubai Islands', 'Madinat Dubai Almelaheyah': 'Dubai Maritime City',
    'Al Barsha South Fourth': 'JVC', 'Palm Jabal Ali': 'Palm Jebel Ali',
}
KEEP = {'DAMAC', 'KASCO', 'ASAK', 'LLC', 'L.L.C', 'FZE', 'FZCO', 'DWC', 'DWC-LLC', 'PJSC', 'P.J.S.C', 'P.J.S.C.', 'S.O.C', 'SOC', 'PSC', 'DHCC', 'DIRC', 'PCFC', 'SPV', 'JHK', 'HRE', 'ADE', 'GPD', 'MR', 'MRY', 'NBCC', 'DSI', 'BK', 'GFS', 'JA', 'CR', 'R', 'II', 'III', 'IV', 'O&F', 'AMIS', 'EPD', 'IGP', 'AHD', 'KMY', 'PCI', 'MHL', 'DHG', 'JGE', 'VHS', 'NYX', 'ELPG', 'PPS', 'MMM', 'HNB', 'DEBS', 'HMB', 'AYS', 'SOL', 'NAMO', 'BT', 'DPC'}


def tidy(s):
    s = re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()
    if s.upper() != s:
        return s
    SM = {'BY': 'by', 'AT': 'at', 'AL': 'Al', 'OF': 'of', 'THE': 'The', 'AND': 'and', 'IN': 'in', 'ON': 'on', 'EZZ': 'Ezz', 'BR': 'Br'}
    out = []
    for w in s.split(' '):
        if w in SM:
            out.append(SM[w]); continue
        out.append(w if w in KEEP or any(c.isdigit() for c in w) or len(w) <= 3 else w[:1] + w[1:].lower())
    return ' '.join(out)


def co(s):  # consistent company suffixes
    s = re.sub(r'\bL\.?\s?L\.?\s?C\b\.?', 'LLC', s, flags=re.I)
    s = re.sub(r'\(?\bP\.?\s?J\.?\s?S\.?\s?C\b\.?\)?', 'PJSC', s, flags=re.I)
    s = re.sub(r'\bS\.O\.C\b\.?', 'SOC', s, flags=re.I)
    s = re.sub(r'\bLLC LLC\b', 'LLC', s)
    return re.sub(r'\s+', ' ', s).strip(' ,')


def en(s):  # translate a DLD Arabic name; never let Arabic through
    s = re.sub(r'\s+', ' ', (s or '').replace('\xa0', ' ')).strip()
    if not s:
        return ''
    if AR.search(s):
        return EN['names'].get(s, '')
    return tidy(s)


WORDS = {'ريزيدنس': 'Residence', 'ريزيدنسز': 'Residences', 'رزيدنس': 'Residence', 'رزيدنسز': 'Residences', 'تاور': 'Tower', 'برج': 'Tower',
         'فيلا': 'Villa', 'فلل': 'Villas', 'فيلاز': 'Villas', 'من': 'by', 'بواسطة': 'by', 'باي': 'by', 'ذا': 'The', 'المرحلة': 'Phase',
         'هايتس': 'Heights', 'جاردنز': 'Gardens', 'غاردنز': 'Gardens', 'بارك': 'Park', 'فيوز': 'Views', 'هاوس': 'House', 'سكوير': 'Square',
         'داماك': 'DAMAC', 'عزيزي': 'Azizi', 'بن غاطي': 'Binghatti', 'شوبا': 'Sobha', 'إعمار': 'Emaar', 'اعمار': 'Emaar', 'دانوب': 'Danube',
         'سامانا': 'Samana', 'امتياز': 'Imtiaz', 'إلينغتون': 'Ellington', 'نخيل': 'Nakheel', 'دبي': 'Dubai', 'جميرا': 'Jumeirah'}
LET = dict(zip('اأإآبتثجحخدذرزسشصضطظعغفقكلمنهةويىئؤءگڤپ',
               ['a', 'a', 'e', 'aa', 'b', 't', 'th', 'j', 'h', 'kh', 'd', 'dh', 'r', 'z', 's', 'sh', 's', 'd', 't', 'z', 'a', 'gh', 'f', 'q', 'k',
                'l', 'm', 'n', 'h', 'a', 'o', 'i', 'a', 'e', 'o', '', 'g', 'v', 'p']))
UNTRANSLATED = []


def translit(s, n=''):  # last resort for a name nobody has translated yet; logged for review
    out = s
    for a, e in sorted(WORDS.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(a, f' {e} ')
    out = re.sub('[\u0600-\u06FF]+', lambda m: (lambda t: t[:1].upper() + t[1:])(''.join(LET.get(c, '') for c in m.group(0))), out)
    out = re.sub(r"[^\w&'().,\- ]", ' ', out)
    out = re.sub(r'\s+', ' ', out).strip()
    UNTRANSLATED.append(f'{n}\t{s}\t{out}')
    return out


def clean(s):
    s = re.sub(r'\s+', ' ', (s or '').replace('?', '–')).strip()
    return '' if AR.search(s) else s


def num(v):
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def d(v):
    v = (v or '').strip()
    return v[:10] if v[:4].isdigit() else ''


ST = {'ACTIVE': 'Active', 'FINISHED': 'Completed', 'NOT_STARTED': 'Not started', 'PENDING': 'Pending',
      'CONDITIONAL_ACTIVATING': 'Conditional', 'FRIEZED': 'Frozen', 'CANCELLED': 'Cancelled'}

P = {}
for r in REGROWS:
    n = r['project_number'].strip()
    nm = r['project_name']
    name = tidy(NEW[n]['PROJECT_EN']) if n in NEW else (EN['projects'].get(n) or en(nm) or (translit(re.sub(r'\s+', ' ', nm).strip(), n) if AR.search(nm) else '') or f'DLD project {n}')
    dev = co(tidy(DEV_EN[r['developer_number']])) if r['developer_number'] in DEV_EN else ''  # register's developer_name holds the master developer, so only trust names matched by developer number
    area = clean(r['area_name_en'])
    P[n] = {'n': int(n), 'dn': r['developer_number'].strip(), 'p': name, 'dv': dev, 'md': co(en(r['master_developer_name'])), 'a': area,
            'k': AKA.get(area, ''), 'm': clean(r['master_project_en']), 's': ST.get(r['project_status'], r['project_status'].title()),
            'pc': num(r['percent_completed']), 'i': '', 'sd': d(r['project_start_date']), 'ed': d(r['project_end_date']),
            'cd': d(r['completion_date']), 'xd': d(r['cancellation_date']), 'v': None,
            'eb': en(r['escrow_agent_name']), 'u': int(num(r['no_of_units']) or 0), 'vl': int(num(r['no_of_villas']) or 0),
            'b': int(num(r['no_of_buildings']) or 0), 'z': clean(r['zoning_authority_en']),
            'ds': clean(r['project_description_en'])[:300], 'src': REG_D}
for n, r in NEW.items():  # the English export adds names, inspection dates and values; its figures win only if it is the newer file
    x = P.get(n, {'n': int(n), 'md': '', 'cd': '', 'xd': '', 'eb': '', 'b': 0})
    area = r['AREA_EN'].strip()
    if n in P and SRC_D < REG_D:
        x.update({'p': tidy(r['PROJECT_EN']), 'dv': co(tidy(r['DEVELOPER_EN'])), 'i': '', 'v': num(r['PROJECT_VALUE']),
                  'ds': x.get('ds') or clean(r['DESCRIPTION_EN'])[:300]})
        continue
    x.update({'dn': r['DEVELOPER_NUMBER'].strip(), 'p': tidy(r['PROJECT_EN']), 'dv': co(tidy(r['DEVELOPER_EN'])), 'a': area, 'k': AKA.get(area, ''),
              'm': clean(r['MASTER_PROJECT_EN']) or x.get('m', ''), 's': ST.get(r['PROJECT_STATUS'], r['PROJECT_STATUS'].title()),
              'pc': num(r['PERCENT_COMPLETED']), 'i': d(r['INSPECTION_DATE']), 'sd': d(r['START_DATE']), 'ed': d(r['END_DATE']),
              'v': num(r['PROJECT_VALUE']), 'u': int(r['CNT_UNIT'] or 0), 'vl': int(r['CNT_VILLA'] or 0),
              'z': r['ZONE_EN'].strip() or x.get('z', ''), 'ds': clean(r['DESCRIPTION_EN'])[:300] or x.get('ds', ''), 'src': SRC_D})
    if not x.get('eb') and r['ESCROW_ACCOUNT_NUMBER'].strip():
        x['eb'] = 'Registered'
    P[n] = x
P = sorted(P.values(), key=lambda x: x['p'].lower())
# clean up known DLD data-entry anomalies so nothing on the page contradicts itself
FIX = {'completed_pct': 0, 'bad_end': 0, 'bad_completion': 0, 'placeholder_value': 0, 'late': 0}
for x in P:
    if x['s'] == 'Completed' and (x['pc'] is None or x['pc'] < 100):
        x['pc'] = 100.0; FIX['completed_pct'] += 1
    if x['pc'] is not None:
        x['pc'] = max(0.0, min(100.0, x['pc']))
    if x['sd'] and x['ed'] and x['ed'] <= x['sd']:
        x['ed'] = ''; FIX['bad_end'] += 1
    if x.get('sd') and x.get('cd') and x['cd'] < x['sd']:
        x['cd'] = ''; FIX['bad_completion'] += 1
    if x.get('v') is not None and x['v'] < 5e6:
        x['v'] = None; FIX['placeholder_value'] += 1
    x['late'] = 1 if x['s'] == 'Active' and x['ed'] and x['ed'] < STAMP and (x['pc'] or 0) < 100 else 0
    FIX['late'] += x['late']
print('fixes:', FIX)
open(os.path.join(ROOT, 'content', 'untranslated_names.txt'), 'w').write('\n'.join(UNTRANSLATED) + ('\n' if UNTRANSLATED else ''))
if UNTRANSLATED:
    print('names transliterated automatically (please review):', len(UNTRANSLATED))
for x in P:
    for k, v in x.items():
        assert not (isinstance(v, str) and AR.search(v)), (x['n'], k, v)

# developer track record from the full register, by DLD developer number
TR = {}
for x in P:
    t = TR.setdefault(x['dn'], [0, 0])
    if x['s'] == 'Completed': t[0] += 1
    elif x['s'] in ('Active', 'Not started', 'Pending', 'Conditional'): t[1] += 1
for x in P:
    x['tr'] = TR[x['dn']]
    x.pop('dn')
known = sum(1 for x in P if x['dv'])
active = [x for x in P if x['s'] == 'Active']
stats = {'total': len(P), 'active': len(active), 'done': sum(x['s'] == 'Completed' for x in P),
         'devs': len(TR), 'units': sum(x['u'] + x['vl'] for x in active)}
stamp_h = datetime.strptime(STAMP, '%Y-%m-%d').strftime('%-d %B %Y')
reg_h = datetime.strptime(REG_D, '%Y-%m-%d').strftime('%-d %B %Y')
src_h = datetime.strptime(SRC_D, '%Y-%m-%d').strftime('%-d %B %Y')
DESC = {x['n']: x.pop('ds') for x in P if x.get('ds')}

CSS = r"""
:root{--bg:#071326;--bg2:#0A1A33;--card:#0E2140;--ln:rgba(214,230,245,.12);--tx:#E8F0F8;--mu:#9FB4CC;--ac:#8FB8E0;--ac2:#A9CBEA;--wm:#D6E6F5;--serif:"Cormorant Garamond",Georgia,serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.6 Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
.hero{padding:150px 0 40px;position:relative}
.k{font-size:12px;font-weight:600;letter-spacing:.26em;text-transform:uppercase;color:var(--ac);margin:0 0 16px}
h1{font-family:var(--serif);font-weight:500;font-size:clamp(42px,6vw,80px);line-height:1;margin:0}h1 em{color:var(--ac2)}
.lede{max-width:620px;color:#BFD5EA;margin:22px 0 0;font-size:17px}
.pilot{display:inline-flex;gap:8px;align-items:center;margin-top:22px;padding:7px 14px;border:1px solid rgba(214,230,245,.25);border-radius:999px;font-size:13px;color:#D6E3F1}
.pilot b{color:#fff;font-weight:600}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--ln);border:1px solid var(--ln);border-radius:16px;overflow:hidden;margin-top:40px}
.stats div{background:var(--bg2);padding:20px 22px}.stats b{display:block;font-family:var(--serif);font-size:38px;font-weight:500;line-height:1.1;color:#fff}.stats span{font-size:13px;color:var(--mu)}
.tools{position:sticky;top:82px;z-index:30;background:rgba(7,19,38,.94);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-bottom:1px solid var(--ln);padding:16px 0;margin-top:36px}
.tools .wrap{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
.q{flex:1 1 320px;position:relative}.q svg{position:absolute;left:16px;top:50%;transform:translateY(-50%);width:18px;height:18px;stroke:var(--ac);fill:none;stroke-width:2}
.q input{width:100%;height:50px;border-radius:999px;border:1px solid rgba(214,230,245,.25);background:var(--bg2);color:#fff;font:16px Inter,sans-serif;padding:0 18px 0 46px;outline:none}
.q input:focus{border-color:var(--ac)}.q input::placeholder{color:#7E95B0}
select{height:50px;border-radius:999px;border:1px solid rgba(214,230,245,.25);background:var(--bg2);color:#E8F0F8;font:14px Inter,sans-serif;padding:0 36px 0 18px;appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%238FB8E0' stroke-width='1.8'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 16px center;cursor:pointer}
.cnt{font-size:13px;color:var(--mu);margin:22px 0 10px}
.list{display:flex;flex-direction:column;gap:10px;padding-bottom:40px}
.row{all:unset;box-sizing:border-box;display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) 210px 20px;gap:22px;align-items:center;padding:18px 22px;border:1px solid var(--ln);border-radius:14px;background:var(--bg2);cursor:pointer;transition:border-color .2s,background .2s}
.row:hover,.row:focus-visible{border-color:rgba(214,230,245,.4);background:#0D2043}.row:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
.nm{font-family:var(--serif);font-size:23px;line-height:1.15;color:#fff}.dv{font-size:13px;color:var(--mu);margin-top:3px}
.ar{font-size:14px;color:#D6E3F1}.ar small{display:block;color:var(--mu);font-size:12.5px}
.pg{display:flex;flex-direction:column;gap:6px}.pg .t{display:flex;justify-content:space-between;font-size:13px;color:var(--mu)}.pg .t b{color:#fff;font-weight:600;font-size:15px}
.bar{height:6px;border-radius:6px;background:rgba(214,230,245,.1);overflow:hidden}.bar i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,#5E8FC4,#A9CBEA)}
.tag{display:inline-block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-weight:600;padding:3px 9px;border-radius:999px;border:1px solid}
.tag.s-active{color:#A7E3C3;border-color:rgba(167,227,195,.35)}.tag.s-completed{color:#A9CBEA;border-color:rgba(169,203,234,.4)}.tag.s-pending,.tag.s-not-started,.tag.s-conditional{color:#F0D39A;border-color:rgba(240,211,154,.35)}.tag.s-cancelled,.tag.s-frozen{color:#F2A9A9;border-color:rgba(242,169,169,.35)}
.chev{width:18px;height:18px;stroke:var(--ac);fill:none;stroke-width:2;transition:transform .25s}.row[aria-expanded=true] .chev{transform:rotate(90deg)}
.det{display:none;margin:-4px 0 4px;border:1px solid var(--ln);border-top:0;border-radius:0 0 14px 14px;background:#0B1C38;padding:22px}
.det.on{display:block}
.dg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px 22px}.dg div span{display:block;font-size:12px;color:var(--mu);letter-spacing:.04em}.dg div b{font-weight:500;color:#fff;font-size:15px}
.ds{color:#BFD5EA;font-size:14px;margin:18px 0 0}
.acts{display:flex;gap:12px;flex-wrap:wrap;margin-top:20px}
.btn{display:inline-flex;align-items:center;gap:8px;padding:11px 20px;border-radius:999px;font-size:14px;font-weight:600;text-decoration:none}
.b1{color:#0A1A33;background:#D6E6F5}.b1:hover{background:#fff}.b2{border:1px solid rgba(214,230,245,.35);color:#E8F0F8}.b2:hover{border-color:#fff}
.more{all:unset;cursor:pointer;display:block;margin:8px auto 60px;padding:12px 26px;border:1px solid rgba(214,230,245,.3);border-radius:999px;font-size:14px;font-weight:600}
.more[hidden]{display:none}select{min-width:0;max-width:100%;text-overflow:ellipsis}
.empty{padding:50px 0;text-align:center;color:var(--mu)}
.note{border-top:1px solid var(--ln);padding:40px 0 30px;color:var(--mu);font-size:13.5px;max-width:880px}.note b{color:#D6E3F1}
.cta{border:1px solid var(--ln);border-radius:22px;padding:56px 40px;margin:20px 0 70px;text-align:center;background:var(--bg2)}
.cta h2{font-family:var(--serif);font-weight:500;font-size:clamp(30px,4vw,48px);margin:0;line-height:1.1}.cta h2 em{color:var(--ac2)}.cta p{color:#BFD5EA;max-width:560px;margin:14px auto 26px}
.ft{border-top:1px solid var(--ln);padding:26px 0 40px;font-size:13px;color:var(--mu)}.ft .wrap{display:flex;flex-wrap:wrap;gap:10px 30px;justify-content:space-between}
@media(max-width:900px){.row{grid-template-columns:minmax(0,1fr) 20px;gap:12px}.row .ar{grid-column:1}.row .pg{grid-column:1}.chev{grid-row:1;grid-column:2}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.dg{grid-template-columns:repeat(2,minmax(0,1fr))}.tools{top:71px}}
@media(max-width:600px){.tools .wrap{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.tools .q{grid-column:1/-1}.tools select{width:100%}.hero{padding:118px 0 28px}.nm{font-size:21px}.stats b{font-size:30px}.cta{padding:40px 22px}.tools .wrap{gap:8px}select{font-size:13px;padding:0 26px 0 12px;height:42px;background-position:right 10px center}.q input{height:46px}}
"""


CSS += r"""
.tr{margin-top:18px;padding:14px 16px;border:1px solid var(--ln);border-radius:12px;font-size:14px;color:#D6E3F1}.tr b{color:#fff}
.src{font-size:12px;color:var(--mu);margin-top:14px}
.lm{position:fixed;inset:0;z-index:200;background:rgba(4,12,26,.82);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:20px}
.lm[hidden]{display:none}
.lb{position:relative;width:min(520px,100%);max-height:calc(100vh - 40px);overflow:auto;background:#0B1C38;border:1px solid rgba(214,230,245,.2);border-radius:20px;padding:30px 28px 26px}
.lb h3{font-family:var(--serif);font-weight:500;font-size:30px;line-height:1.1;margin:0 0 6px}.lb h3 em{color:var(--ac2)}
.lb .pj{display:flex;gap:10px;align-items:center;margin:14px 0 18px;padding:12px 14px;border-radius:12px;background:rgba(143,184,224,.08);border:1px solid rgba(143,184,224,.2);font-size:14px}.lb .pj b{color:#fff;font-weight:600}.lb .pj span{color:var(--mu);font-size:12.5px;display:block}
.lb .x{all:unset;cursor:pointer;position:absolute;top:14px;right:14px;width:36px;height:36px;border-radius:999px;display:flex;align-items:center;justify-content:center;color:#E8F0F8;border:1px solid rgba(214,230,245,.25)}
.lb .x svg{width:16px;height:16px;stroke:currentColor;stroke-width:2;fill:none}
.lb .g2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.lb label{display:block;font-size:12.5px;color:var(--mu);margin-bottom:5px}
.lb input,.lb textarea{width:100%;box-sizing:border-box;background:var(--bg2);border:1px solid rgba(214,230,245,.22);border-radius:10px;color:#fff;font:15px Inter,sans-serif;padding:11px 12px;outline:none}
.lb textarea{min-height:86px;resize:vertical}.lb input:focus,.lb textarea:focus{border-color:var(--ac)}
.lb .f{margin-bottom:12px}.lb .hp{position:absolute;left:-9999px}
.lb .er{display:none;color:#F2A9A9;font-size:13.5px;margin:6px 0 10px}
.lb .go{all:unset;box-sizing:border-box;cursor:pointer;width:100%;text-align:center;padding:14px;border-radius:999px;background:#D6E6F5;color:#0A1A33;font-weight:600;font-size:15px;margin-top:6px}.lb .go:hover{background:#fff}.lb .go[disabled]{opacity:.6;cursor:wait}
.lb .fine{font-size:12px;color:var(--mu);margin:12px 0 0;text-align:center}
.lb .ok{text-align:center;padding:20px 0}.lb .ok h3{margin-bottom:10px}.lb .ok p{color:#BFD5EA}
body.lm-open{overflow:hidden}
@media(max-width:520px){.lb{padding:26px 20px 22px}.lb .g2{grid-template-columns:1fr}}
"""

JS = r"""
(function(){
var D=__DATA__,L=document.querySelector('.list'),q=document.getElementById('q'),fs=document.getElementById('fs'),fa=document.getElementById('fa'),so=document.getElementById('so'),cnt=document.querySelector('.cnt'),more=document.querySelector('.more'),shown=40,cur=[],DS=null,byN={};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function norm(s){return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ')}
D.forEach(function(x){x._s=norm([x.p,x.dv,x.md,x.a,x.k,x.m,x.n].join(' '));byN[x.n]=x});
var areas={};D.forEach(function(x){if(x.a)areas[x.a]=x.k?x.k+' ('+x.a+')':x.a});
Object.keys(areas).sort(function(a,b){return areas[a].localeCompare(areas[b])}).forEach(function(a){var o=document.createElement('option');o.value=a;o.textContent=areas[a];fa.appendChild(o)});
function fmtD(s){if(!s)return '—';var d=new Date(s+'T00:00:00');return d.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})}
function fmtV(v){if(!v)return '—';return v>=1e9?'AED '+(v/1e9).toFixed(2)+'B':v>=1e6?'AED '+Math.round(v/1e6)+'M':'AED '+Math.round(v).toLocaleString()}
function pct(x){return x.pc==null?'Not inspected':(Math.round(x.pc*10)/10)+'%'}
function sc(s){return 's-'+s.toLowerCase().replace(/ /g,'-')}
function size(x){return x.vl&&!x.u?x.vl.toLocaleString()+' villas / townhouses':x.u?x.u.toLocaleString()+' units'+(x.vl?' + '+x.vl.toLocaleString()+' villas':''):'—'}
function row(x){return '<button class="row" type="button" aria-expanded="false" data-n="'+x.n+'"><div><div class="nm">'+esc(x.p)+'</div><div class="dv">'+(x.dv?esc(x.dv):x.md?'Master developer: '+esc(x.md):'Developer not listed')+'</div></div>'+
'<div class="ar">'+esc(x.k||x.a||'—')+'<small>'+(x.k?esc(x.a):x.m?esc(x.m):'&nbsp;')+'</small></div>'+
'<div class="pg"><div class="t"><span class="tag '+sc(x.s)+'">'+x.s+'</span><b>'+pct(x)+'</b></div><div class="bar"><i style="width:'+Math.min(100,x.pc||0)+'%"></i></div></div>'+
'<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button><div class="det" id="d'+x.n+'"></div>'}
function det(x){var done=x.s==='Completed',cell=function(l,v){return '<div><span>'+l+'</span><b>'+v+'</b></div>'};
var g=cell('DLD project number',x.n)+cell('Completion (DLD inspected)',pct(x))+cell(x.i?'Last inspection':'Status',x.i?fmtD(x.i):x.s)+cell(x.i?'Status':'Size',x.i?x.s:size(x))+
cell('Construction start',fmtD(x.sd))+cell(done?'Completed':'Planned completion',fmtD(done&&x.cd?x.cd:x.ed)+(x.late?' <small style="color:#F0D39A;font-weight:500">(date passed)</small>':''))+(x.i?cell('Size',size(x)):cell('Buildings',x.b||'—'))+cell('Escrow',esc(x.eb||'Not yet assigned'))+
cell('Master developer',esc(x.md||'—'))+cell('Master project',esc(x.m||'—'))+cell('Area (DLD name)',esc(x.a||'—'))+(x.v?cell('Project value',fmtV(x.v)):cell('Authority',esc(x.z||'—')));
var t=x.tr||[0,0],trk=(t[0]+t[1])?'<div class="tr"><b>'+(x.dv?esc(x.dv):'This developer')+'</b> on DLD records: <b>'+t[0]+'</b> completed project'+(t[0]==1?'':'s')+' and <b>'+t[1]+'</b> in progress.</div>':'';
var ds=DS&&DS[x.n]?'<p class="ds">'+esc(DS[x.n])+'</p>':'';
return '<div class="dg">'+g+'</div>'+ds+trk+'<div class="acts"><button class="btn b1 ask" type="button" data-n="'+x.n+'">Get in touch about this project</button><a class="btn b2" href="https://dubailand.gov.ae/en/eservices/real-estate-project-status-landing/real-estate-project-status/?projectNumber='+x.n+'" target="_blank" rel="noopener">Verify on DLD ↗</a></div><p class="src">Source: DLD open data, '+fmtD(x.src)+'.</p>'}
function run(){var t=norm(q.value).trim().split(' ').filter(Boolean),s=fs.value,a=fa.value,o=so.value;
cur=D.filter(function(x){return(!s||(s==='live'?['Active','Not started','Pending','Conditional'].indexOf(x.s)>-1:x.s===s))&&(!a||x.a===a)&&t.every(function(w){return x._s.indexOf(w)>-1})});
var by={pc:function(x,y){return(y.pc||0)-(x.pc||0)},i:function(x,y){return(y.i||y.src||'').localeCompare(x.i||x.src||'')},ed:function(x,y){return(x.ed||'9').localeCompare(y.ed||'9')},sd:function(x,y){return(y.sd||'').localeCompare(x.sd||'')},p:function(x,y){return x.p.localeCompare(y.p)}};
if(o==='ed')cur=cur.filter(function(x){return x.s!=='Completed'&&x.ed});
cur.sort(by[o]||by.p);shown=40;draw()}
function draw(){var sl=cur.slice(0,shown);L.innerHTML=sl.length?sl.map(row).join(''):'<div class="empty">No projects match. Try a developer, area or DLD project number.</div>';
cnt.textContent=cur.length.toLocaleString()+' project'+(cur.length===1?'':'s')+(cur.length>shown?' · showing '+shown:'');more.hidden=cur.length<=shown}
function open1(b){var n=b.dataset.n,d=document.getElementById('d'+n),on=!d.classList.contains('on');
if(on){var fill=function(){d.innerHTML=det(byN[n])};fill();if(!DS){fetch('desc.json').then(function(r){return r.json()}).then(function(j){DS=j;if(d.classList.contains('on'))fill()}).catch(function(){})}}
d.classList.toggle('on',on);b.setAttribute('aria-expanded',on)}
L.addEventListener('click',function(e){var a=e.target.closest('.ask');if(a){openLead(byN[a.dataset.n]);return}var b=e.target.closest('.row');if(b)open1(b)});
more.addEventListener('click',function(){shown+=40;draw()});
var tm;q.addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(run,120)});[fs,fa,so].forEach(function(e){e.addEventListener('change',run)});
var u=new URLSearchParams(location.search);if(u.get('q'))q.value=u.get('q');run();
if(/^#p\d+$/.test(location.hash)){var x=byN[location.hash.slice(2)];if(x){q.value=String(x.n);run();var b=L.querySelector('.row');if(b)open1(b)}}

/* lead form */
var M=document.querySelector('.lm'),F=M.querySelector('form'),E=M.querySelector('.er'),G=M.querySelector('.go'),cp=null,wid=null,last=null;
function ts(){if(!window.turnstile)return setTimeout(ts,300);if(wid===null)wid=turnstile.render('#ts',{sitekey:'0x4AAAAAAHHlf9SW8kFjz0iH',theme:'dark',size:'flexible'});else turnstile.reset(wid)}
var t0=0;function openLead(x){cp=x;t0=Date.now();last=document.activeElement;M.querySelector('.ok').hidden=true;F.hidden=false;E.style.display='none';G.disabled=false;G.textContent='Send my enquiry';
M.querySelector('.pj').innerHTML=x?'<div><b>'+esc(x.p)+'</b><span>DLD project '+x.n+(x.dv?' · '+esc(x.dv):'')+(x.k||x.a?' · '+esc(x.k||x.a):'')+'</span></div>':'<div><b>General enquiry</b><span>Project Tracker</span></div>';
F.message.value=x?'I would like your advice on '+x.p+'.':'';M.hidden=false;document.body.classList.add('lm-open');setTimeout(function(){F.first_name.focus()},50);ts();
if(window.gtag)gtag('event','tracker_enquiry_open',{project:x?x.n:''})}
function closeLead(){M.hidden=true;document.body.classList.remove('lm-open');if(last)last.focus()}
M.querySelector('.x').addEventListener('click',closeLead);M.addEventListener('click',function(e){if(e.target===M)closeLead()});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!M.hidden)closeLead()});
document.querySelectorAll('.ask-any').forEach(function(b){b.addEventListener('click',function(){openLead(null)})});
function fail(m){E.textContent=m;E.style.display='block';G.disabled=false;G.textContent='Send my enquiry';try{turnstile.reset(wid)}catch(e){}}
F.addEventListener('submit',function(e){e.preventDefault();var d={};new FormData(F).forEach(function(v,k){d[k]=String(v).trim()});
if(!d.first_name||!d.last_name||!d.message||!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(d.email)||d.phone.replace(/\D/g,'').length<7)return fail('Please fill in every field: first and last name, email, phone and a message.');
d.token=d['cf-turnstile-response']||'';delete d['cf-turnstile-response'];if(!d.token)return fail('Please complete the security check.');
var x=cp,ctx=x?'Project Tracker enquiry: '+x.p+' (DLD project '+x.n+'; '+(x.dv||x.md||'developer n/a')+'; '+(x.k?x.k+' / ':'')+(x.a||'')+'; '+x.s+', '+pct(x)+' complete)':'Project Tracker enquiry: general';
d.message=ctx+'\n\n'+d.message;d.t=Date.now()-t0;d.project=x?x.p+' (DLD '+x.n+')':'';d.page=location.origin+location.pathname+(x?'#p'+x.n:'');
['utm_source','utm_campaign','utm_medium','utm_content','fbclid'].forEach(function(k){var v=u.get(k);if(v)d[k]=v});
G.disabled=true;G.textContent='Sending…';
fetch('/api/lead',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}).then(function(r){return r.json().catch(function(){return{ok:false}})}).then(function(j){
if(!j.ok)return fail(j.error||'Something went wrong. Please try again.');F.reset();F.hidden=true;M.querySelector('.ok').hidden=false;
if(window.fbq)fbq('track','Lead');if(window.gtag)gtag('event','generate_lead',{project:x?x.n:''})}).catch(function(){fail('Network error. Please try again.')})});
})();
"""

data = json.dumps(P, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
LEAD = """<div class="lm" hidden><div class="lb" role="dialog" aria-modal="true" aria-labelledby="lmh">
<button class="x" type="button" aria-label="Close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
<form novalidate><h3 id="lmh">Talk to us about <em>this project</em></h3><div class="pj"></div>
<input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="g2"><div class="f"><label for="lf1">First name</label><input id="lf1" name="first_name" autocomplete="given-name" required></div><div class="f"><label for="lf2">Last name</label><input id="lf2" name="last_name" autocomplete="family-name" required></div></div>
<div class="g2"><div class="f"><label for="lf3">Email</label><input id="lf3" name="email" type="email" autocomplete="email" required></div><div class="f"><label for="lf4">Phone (with country code)</label><input id="lf4" name="phone" type="tel" autocomplete="tel" required></div></div>
<div class="f"><label for="lf5">What would you like to know?</label><textarea id="lf5" name="message" required></textarea></div>
<div id="ts"></div><p class="er" role="alert"></p>
<button class="go" type="submit">Send my enquiry</button>
</form>
<div class="ok" hidden><h3>Thank you. <em>We're on it.</em></h3><p>An advisor will look at the project and get back to you.</p></div>
</div></div>"""
page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dubai Project Tracker | Worthmont: construction progress from DLD data</title>
<meta name="description" content="Search {stats['total']:,} Dubai real estate projects by name, developer or area and see DLD-inspected construction progress, status, escrow and completion dates.">
<link rel="canonical" href="https://www.worthmont.com/project-tracker/">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit" async defer></script>
<style>{CSS}</style></head><body>
{header('../', 'tracker')}
<section class="hero"><div class="wrap">
<p class="k">Project Tracker</p>
<h1>Is it really <em>being built?</em></h1>
<p class="lede">Search every project registered with the Dubai Land Department and see how far construction has actually got, who is building it, where buyers' money is held and when it is due.</p>
<span class="pilot"><b>Updated</b> DLD open data, {stamp_h}</span>
<div class="stats"><div><b>{stats['total']:,}</b><span>projects on DLD records</span></div><div><b>{stats['active']:,}</b><span>under construction</span></div><div><b>{stats['done']:,}</b><span>completed</span></div><div><b>{stats['devs']:,}</b><span>developers</span></div></div>
</div></section>
<div class="tools"><div class="wrap">
<div class="q"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="q" type="search" autocomplete="off" placeholder="Project, developer, area or DLD number" aria-label="Search projects"></div>
<select id="fs" aria-label="Status"><option value="">All statuses</option><option value="live" selected>In progress</option><option>Active</option><option>Not started</option><option>Pending</option><option>Completed</option><option>Cancelled</option></select>
<select id="fa" aria-label="Area"><option value="">All areas</option></select>
<select id="so" aria-label="Sort"><option value="sd">Newest first</option><option value="p">A–Z</option><option value="pc">Most complete</option><option value="i">Latest inspection</option><option value="ed">Completing soonest</option></select>
</div></div>
<main class="wrap"><p class="cnt"></p><div class="list"></div><button class="more" type="button" hidden>Show more</button>
<div class="note"><p><b>How to read this.</b> Completion is the percentage recorded at DLD's last site inspection, so it can lag what you see on site. "Active" means the project is registered with DLD and under construction with an escrow account; "Pending" and "Not started" mean registration or works haven't begun. Developers often register each phase or tower as a separate project, so one launch can appear as several entries. Where a project is still active after its planned completion date, the date is marked as passed.</p>
<p><b>Source.</b> Dubai Land Department open data: the full projects register ({reg_h}) and DLD's latest project export ({src_h}), whichever is newer for each project. Project and company names are shown in English; where DLD publishes a name only in Arabic, the English name is our transliteration. Worthmont is not affiliated with DLD and this page is not an official DLD record or certificate. Always confirm on DLD's own Project Status service before you rely on a figure.</p></div>
<section class="cta"><h2>Found a project? <em>Let us vet it.</em></h2><p>Progress is one signal. We look at the developer's delivery record, the payment plan, the location and the exit, then tell you honestly whether it fits your goals.</p><button class="btn b1 ask-any" type="button" style="padding:15px 28px;font-size:15px;border:0;cursor:pointer">Get in touch</button></section>
</main>
<footer class="ft"><div class="wrap"><span>© Worthmont · RERA ORN 53438 · 1801, B2B Tower, Business Bay, Dubai, UAE · <a href="https://maps.app.goo.gl/TAesweZ5A2aGCEgd6?g_st=ic" target="_blank" rel="noopener">Get directions</a></span><span><a href="tel:+971569307073">+971 56 930 7073</a> · <a href="mailto:info@worthmont.com">info@worthmont.com</a></span></div></footer>
{LEAD}
<script>{JS.replace('__DATA__', data)}</script>
</body></html>'''
out = os.path.join(ROOT, 'site', 'project-tracker')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'index.html'), 'w').write(page)
json.dump(DESC, open(os.path.join(out, 'desc.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('tracker built:', stats, 'dev names known', known, 'html', len(page)//1024, 'KB')
