"""Downloads recorded votes of the Danish Folketing from its open data service (oda.ft.dk).

  python3 -I fetch_dk_votes.py OUTDIR [SINCE=2022-11-01]

Writes votes.json: [{id, date, title, type, rows:[[actor id, vote type id]]}] (1 for, 2 against, 3 absent, 4 neither)
and actors.json: {id: [name, party short name]}."""
import sys, json, os, re, time, urllib.request, urllib.parse, concurrent.futures as cf
OUT = sys.argv[1]; SINCE = sys.argv[2] if len(sys.argv) > 2 else '2022-11-01'; os.makedirs(OUT + '/v', exist_ok=True); B = 'https://oda.ft.dk/api/'
def get(path, **q):
    q['$format'] = 'json'; u = B + urllib.parse.quote(path) + '?' + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)
    for k in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=120))
        except Exception as e:
            if k == 5: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
def pages(path, **q):
    res = []; skip = 0
    while True:
        d = get(path, **q, **{'$skip': skip, '$top': 100})
        if d is None: return None
        res += d['value']
        if len(d['value']) < 100: return res
        skip += 100
votes = pages('Afstemning', **{'$filter': f"opdateringsdato ge datetime'{SINCE}T00:00:00' and typeid eq 1", '$expand': 'Sagstrin/Sag,Møde', '$orderby': 'id'})
print('votes', len(votes), flush=True)
def one(a):
    f = f"{OUT}/v/{a['id']}.json"
    if os.path.exists(f): return
    st = pages('Stemme', **{'$filter': f"afstemningid eq {a['id']}", '$orderby': 'id'})
    if st is None: return
    sag = ((a.get('Sagstrin') or {}).get('Sag') or {})
    json.dump({'id': a['id'], 'date': ((a.get('Møde') or {}).get('dato') or a['opdateringsdato'])[:10], 'title': (sag.get('titel') or '') + ' ' + (sag.get('titelkort') or ''), 'resume': sag.get('resume') or '',
               'nr': sag.get('nummer') or '', 'rows': [[s['aktørid'], s['typeid']] for s in st]}, open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, votes))
ids = set()
for a in votes:
    f = f"{OUT}/v/{a['id']}.json"
    if os.path.exists(f): ids |= {r[0] for r in json.load(open(f))['rows']}
act = json.load(open(OUT + '/actors.json')) if os.path.exists(OUT + '/actors.json') else {}
for i in sorted(ids):
    if str(i) in act: continue
    d = get(f'Aktør({i})')
    if d is None: continue
    bio = d.get('biografi') or ''; m = re.search(r'<partyShortname>([^<]*)<', bio) or re.search(r'<party>([^<]*)<', bio)
    act[str(i)] = [d.get('navn') or '', m.group(1).strip() if m else '']
json.dump(act, open(OUT + '/actors.json', 'w'), ensure_ascii=False); print('done', len(ids), flush=True)
