"""Weekly: pulls DLD's projects register from the Dubai Pulse API and saves it as content/dld_register_<date>.csv.
Needs env: DUBAI_PULSE_KEY, DUBAI_PULSE_SECRET, DP_URL (the dataset's API endpoint from your Dubai Pulse approval)."""
import csv, json, os, glob, sys, urllib.request, urllib.parse, urllib.error
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = os.path.join(ROOT, 'content', 'sync_status.json')


def status(ok, **kw):  # a small, secret-free record of the last run, committed with the site
    json.dump({'ok': ok, 'at': datetime.now(timezone.utc).isoformat(timespec='seconds'), **kw}, open(STATUS, 'w'), indent=1)


def fail(msg):
    status(False, error=msg)
    print('FAILED:', msg)
    sys.exit(2)


def _hook(t, v, tb):  # anything unexpected (network errors, odd responses) is recorded too
    status(False, error=f'{t.__name__}: {str(v)[:300]}')
    sys.__excepthook__(t, v, tb)


sys.excepthook = _hook
TOKEN_URL = 'https://api.dubaipulse.gov.ae/oauth/client_credential/accesstoken?grant_type=client_credentials'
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


key, secret = env('DUBAI_PULSE_KEY'), os.environ.get('DUBAI_PULSE_SECRET', '').strip()
if secret:
    body = urllib.parse.urlencode({'client_id': key, 'client_secret': secret}).encode()
    req = urllib.request.Request(TOKEN_URL, data=body, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            tok = json.loads(r.read().decode())['access_token']
    except urllib.error.HTTPError as e:
        fail(f'Dubai Pulse refused the key and secret (HTTP {e.code}): {e.read().decode()[:300]}')
else:
    print('No DUBAI_PULSE_SECRET set, so trying the key on its own as the access token.')
    tok = key

rows, limit, base = [], 1000, env('DP_URL')
for offset in range(0, 200000, limit):
    q = urllib.parse.urlencode({'limit': limit, 'offset': offset, 'order_by': 'project_number'})
    url = base + ('&' if '?' in base else '?') + q
    try:
        j = get(url, {'Authorization': f'Bearer {tok}'})
    except urllib.error.HTTPError as e:
        if e.code not in (401, 403):
            fail(f'Dubai Pulse data request failed (HTTP {e.code}): {e.read().decode()[:300]}')
        try:
            j = get(url, {'Authorization': tok})
        except urllib.error.HTTPError as e2:
            fail(f'Dubai Pulse refused access (HTTP {e2.code}): {e2.read().decode()[:300]}')
    page = j if isinstance(j, list) else j.get('results') or j.get('data') or j.get('records') or (j.get('result') or {}).get('records') or j.get('result') or []
    if not isinstance(page, list):
        fail(f'Unexpected API response: {str(j)[:300]}')
    rows += page
    print(f'offset {offset}: {len(page)} rows')
    if len(page) < limit:
        break

if len(rows) < 1000:
    fail(f'Only {len(rows)} rows came back, so the current data was kept.')
low = [{str(k).lower(): ('' if v is None else v) for k, v in r.items()} for r in rows]
stamp = max((str(r.get('load_timestamp', ''))[:10] for r in low if str(r.get('load_timestamp', ''))[:4].isdigit()), default=str(date.today()))
out = os.path.join(ROOT, 'content', f'dld_register_{stamp}.csv')
for old in glob.glob(os.path.join(ROOT, 'content', 'dld_register_*.csv')):
    if old != out:
        os.remove(old)
with open(out, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction='ignore', quoting=csv.QUOTE_ALL)
    w.writeheader()
    for r in low:
        w.writerow({c: r.get(c, '') for c in COLS})
status(True, projects=len(low), data_as_of=stamp)
print(f'saved {len(low)} projects to {os.path.basename(out)} (data as of {stamp})')
