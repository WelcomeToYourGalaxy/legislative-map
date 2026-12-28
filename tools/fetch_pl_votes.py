"""Downloads every recorded vote of a term of the Polish Sejm from its open API (api.sejm.gov.pl).

  python3 -I fetch_pl_votes.py OUTDIR [TERM=10]

Writes one file per sitting, s<sitting>.json, a list of {n, date, title, topic, kind, votes:[[MP, name, club, vote]]}."""
import sys, json, os, time, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]; TERM = sys.argv[2] if len(sys.argv) > 2 else '10'; os.makedirs(OUT, exist_ok=True)
B = f'https://api.sejm.gov.pl/sejm/term{TERM}/votings'
def get(u):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90))
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
days = get(B); sittings = sorted({d['proceeding'] for d in days}); print('sittings', len(sittings), 'votes', sum(d['votingsNum'] for d in days), flush=True)
def one(s):
    f = f'{OUT}/s{s}.json'
    if os.path.exists(f): return
    res = []
    for v in get(f'{B}/{s}') or []:
        if v.get('kind') != 'ELECTRONIC': continue
        d = get(f"{B}/{s}/{v['votingNumber']}")
        if not d: return                                   # leave the sitting for the next run
        res.append({'n': v['votingNumber'], 'date': v['date'], 'title': v.get('title', ''), 'topic': v.get('topic', ''), 'desc': v.get('description', ''),
                    'votes': [[x['MP'], x['firstName'] + ' ' + x['lastName'], x.get('club', ''), x['vote']] for x in d.get('votes', [])]})
    json.dump(res, open(f, 'w'), ensure_ascii=False); print(s, len(res), flush=True)
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, sittings))
print('done', flush=True)
