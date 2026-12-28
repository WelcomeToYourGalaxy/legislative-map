"""Downloads Dáil divisions and members' parties from the Oireachtas open data API (api.oireachtas.ie).

  python3 -I fetch_ie_votes.py OUTDIR [DATE_START=2020-02-01]

Writes divisions.json: [{id, date, debate, subject, ta:[codes], nil:[codes], staon:[codes]}] and members.json:
{code: {name, parties:[[party, start, end]], sits:[[house no, start, end]]}}."""
import sys, json, os, time, urllib.request, urllib.parse
OUT = sys.argv[1]; START = sys.argv[2] if len(sys.argv) > 2 else '2020-02-01'; os.makedirs(OUT, exist_ok=True); B = 'https://api.oireachtas.ie/v1/'
def get(path, **q):
    u = B + path + '?' + urllib.parse.urlencode(q)
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=120))
        except Exception as e:
            if k == 4: raise
            time.sleep(4 * (k + 1))
divs = []; skip = 0
while True:
    d = get('divisions', chamber='dail', chamber_type='house', date_start=START, limit=50, skip=skip); rs = d['results']
    if not rs: break
    for r in rs:
        x = r['division']; T = x['tallies']; codes = lambda k: [m['member']['memberCode'] for m in ((T.get(k) or {}).get('members') or [])]
        divs.append({'id': x['uri'].split('/dail/')[-1], 'date': x['date'], 'debate': (x.get('debate') or {}).get('showAs') or '', 'subject': (x.get('subject') or {}).get('showAs') or '',
                     'ta': codes('taVotes'), 'nil': codes('nilVotes'), 'staon': codes('staonVotes')})
    skip += 50; print(skip, len(divs), flush=True)
json.dump(divs, open(OUT + '/divisions.json', 'w'), ensure_ascii=False)
mem = {}
for house in sorted({d['id'].split('/')[0] for d in divs}):
    for r in get('members', chamber='dail', house_no=house, limit=300)['results']:
        m = r['member']; e = mem.setdefault(m['memberCode'], {'name': m['fullName'], 'parties': [], 'sits': []})
        for ms in m['memberships']:
            ms = ms['membership']
            if ms['house']['houseCode'] != 'dail': continue
            e['sits'].append([ms['house']['houseNo'], ms['dateRange']['start'], ms['dateRange'].get('end')])
            for p in ms['parties']: e['parties'].append([p['party']['showAs'], p['party']['dateRange']['start'], p['party']['dateRange'].get('end')])
json.dump(mem, open(OUT + '/members.json', 'w'), ensure_ascii=False); print('done', len(divs), len(mem), flush=True)
