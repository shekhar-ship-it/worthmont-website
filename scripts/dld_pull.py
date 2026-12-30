"""Weekly: pulls DLD's projects register from the Dubai Pulse API and saves it as content/dld_register_<date>.csv.
Needs env: DUBAI_PULSE_KEY (your Data.Dubai API key) and DP_URL (the dataset's API endpoint)."""
import csv, json, os, glob, sys, urllib.request, urllib.parse, urllib.error
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = os.path.join(ROOT, 'content', 'sync_status.json')


def status(ok, **kw):  # a small, secret-free record of the last run, committed with the site
    json.dump({'ok': ok, 'at': datetime.now(timezone.utc).isoformat(timespec='seconds'), **kw}, open(STATUS, 'w'), indent=1)


def fail(msg):
    status(False, error=msg, endpoint=globals().get('base', ''), api_calls=globals().get('calls', 0))
    print('FAILED:', msg)
    sys.exit(2)


def _hook(t, v, tb):  # anything unexpected (network errors, odd responses) is recorded too
    status(False, error=f'{t.__name__}: {str(v)[:300]}')
    sys.__excepthook__(t, v, tb)


sys.excepthook = _hook
COLS = ['area_id', 'area_name_ar', 'area_name_en', 'cancellation_date', 'completion_date', 'developer_id', 'developer_name',
        'developer_number', 'escrow_agent_id', 'escrow_agent_name', 'master_developer_id', 'master_developer_name',
        'master_developer_number', 'master_project_ar', 'master_project_en', 'no_of_buildings', 'no_of_lands', 'no_of_units',
        'no_of_villas', 'percent_completed', 'project_classification_ar', 'project_classification_id', 'project_description_ar',
        'project_description_en', 'project_end_date', 'project_id', 'project_name', 'project_number', 'project_start_date',
        'project_status', 'project_status_ar', 'project_type_ar', 'project_type_id', 'property_id', 'zoning_authority_ar',
        'zoning_authority_en', 'zoning_authority_id', 'load_timestamp']


def env(k):
    v = os.environ.get(k, '').strip()
    if not v:
        fail(f'Missing secret {k}. Add it in GitHub: Settings > Secrets and variables > Actions.')
    return v


def get(url, headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))


# Data.Dubai (which replaced Dubai Pulse): the API key goes in the x-gateway-apikey header. No token, no secret, no expiry.
key = env('DUBAI_PULSE_KEY')
HDR = {'x-gateway-apikey': key, 'Accept': 'application/json'}
import re
rows, limit = [], 1000
m = re.search(r'https://apis\.data\.dubai/open/[^/?\s]+/[^/?\s]+?-open-api', env('DP_URL'))
base = m.group(0) if m else env('DP_URL').split('?')[0].strip()
if 'dubaipulse' in base or not base.startswith('https://'):
    base = 'https://apis.data.dubai/open/dld/dld_projects-open-api'
print('endpoint:', base)
offset, limit, calls = 0, 500, 0  # Data.Dubai allows 100 calls a week per account, so keep pages large but not so large the gateway times out
while offset < 200000:
    url = base + ('&' if '?' in base else '?') + urllib.parse.urlencode({'limit': limit, 'offset': offset})
    calls += 1
    if calls > 25:
        fail('Stopped after 25 calls to protect the weekly API quota.')
    try:
        j = get(url, HDR)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors='replace')[:400]
        if e.code in (408, 504) and limit > 125:
            limit //= 2
            print(f'gateway timed out, retrying with pages of {limit}')
            continue
        fail(f'Data.Dubai refused the request (HTTP {e.code}) at offset {offset}: {body}')
    except urllib.error.URLError as e:
        fail(f'Could not reach Data.Dubai: {e.reason}')
    page = j if isinstance(j, list) else j.get('results') or j.get('data') or j.get('records') or (j.get('result') or {}).get('records') or j.get('result') or []
    if not isinstance(page, list):
        fail(f'Unexpected API response: {str(j)[:300]}')
    rows += page
    print(f'offset {offset}: {len(page)} rows')
    if len(page) < limit:
        break
    offset += limit

if len(rows) < 1000:
    fail(f'Only {len(rows)} rows came back, so the current data was kept.')
def norm(v):  # the API returns whole numbers as 1532.0; the register files use 1532
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return v


low = [{str(k).lower(): norm(v) for k, v in r.items()} for r in rows]
stamp = max((str(r.get('load_timestamp', ''))[:10] for r in low if str(r.get('load_timestamp', ''))[:4].isdigit()), default=str(date.today()))
out = os.path.join(ROOT, 'content', f'dld_register_{stamp}.csv')
for old in glob.glob(os.path.join(ROOT, 'content', 'dld_register_*.csv')):
    if old != out:
        try:
            os.remove(old)
        except OSError:  # e.g. a folder where deleting isn't allowed; the newest file is still picked up
            pass
with open(out, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction='ignore', quoting=csv.QUOTE_ALL)
    w.writeheader()
    for r in low:
        w.writerow({c: r.get(c, '') for c in COLS})
status(True, projects=len(low), data_as_of=stamp, endpoint=base, api_calls=calls)
print(f'saved {len(low)} projects to {os.path.basename(out)} (data as of {stamp})')
