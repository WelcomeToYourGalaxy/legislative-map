"""Downloads every recorded division of the Canadian House of Commons for the given parliaments (ourcommons.ca open data).

  python3 -I fetch_ca_votes.py OUTDIR 44-1 45-1

Writes votes_<parl>-<session>.json: a list of {n, date, subject, bill, rows:[[person id, name, caucus, vote]]}."""
import sys, json, os, time, urllib.request, xml.etree.ElementTree as ET, concurrent.futures as cf
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); B = 'https://www.ourcommons.ca/members/en/votes'
def get(u):
    for k in range(5):
        try: return ET.fromstring(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90).read())
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
t = lambda e, k: (e.findtext(k) or '').strip()
for ps in sys.argv[2:]:
    p, s = ps.split('-'); f = f'{OUT}/votes_{ps}.json'
    if os.path.exists(f) and os.path.getsize(f) > 10: continue
    lst = get(f'{B}/xml?parlSession={ps}&output=XML'); votes = [v for v in lst if t(v, 'ParliamentNumber') == p and t(v, 'SessionNumber') == s]; print(ps, len(votes), flush=True)
    def one(v):
        n = t(v, 'DecisionDivisionNumber'); d = get(f'{B}/{p}/{s}/{n}/xml')
        if d is None: return None
        return {'n': int(n), 'date': t(v, 'DecisionEventDateTime'), 'subject': t(v, 'DecisionDivisionSubject'), 'bill': t(v, 'BillNumberCode'),
                'rows': [[t(x, 'PersonId'), t(x, 'PersonOfficialFirstName') + ' ' + t(x, 'PersonOfficialLastName'), t(x, 'CaucusShortName'), t(x, 'VoteValueName')] for x in d]}
    with cf.ThreadPoolExecutor(5) as ex: res = list(ex.map(one, votes))
    if None in res: print('incomplete', ps, flush=True); continue
    json.dump(res, open(f, 'w'), ensure_ascii=False)
print('done', flush=True)
