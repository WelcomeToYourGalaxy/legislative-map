"""Downloads recorded votes of the Estonian Riigikogu from its open API (api.riigikogu.ee).

  python3 -I fetch_ee_votes.py OUTDIR [START=2023-04-01]

Writes one file per vote, v<number>.json: {id, date, title, rows:[[member uuid, name, faction, decision code]]}."""
import sys, json, os, time, datetime, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]; START = sys.argv[2] if len(sys.argv) > 2 else '2023-04-01'; os.makedirs(OUT, exist_ok=True); B = 'https://api.riigikogu.ee/api/votings'
def get(u):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90))
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
d0 = datetime.date.fromisoformat(START); today = datetime.date.today(); todo = []
while d0 <= today:
    d1 = min(d0 + datetime.timedelta(days=60), today)
    for s in get(f'{B}?startDate={d0}&endDate={d1}&lang=EN') or []:
        for v in s.get('votings', []):
            if (v.get('type') or {}).get('code') == 'AVALIK': todo.append((v['uuid'], v['votingNumber'], v.get('description') or '', v.get('startDateTime') or s.get('sittingDateTime') or ''))
    d0 = d1 + datetime.timedelta(days=1)
print('votes', len(todo), flush=True)
def one(t):
    u, n, desc, dt = t; f = f'{OUT}/v{n}.json'
    if os.path.exists(f): return
    d = get(f'{B}/{u}?lang=EN')
    if d is None: return
    json.dump({'id': n, 'date': dt[:10], 'title': desc + ' ' + ' '.join((x.get('title') or '') for x in (d.get('relatedDrafts') or [])),
               'rows': [[x['uuid'], x['fullName'], (x.get('faction') or {}).get('name') or '', (x.get('decision') or {}).get('code') or ''] for x in d.get('voters', [])]}, open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, todo))
print('done', flush=True)
