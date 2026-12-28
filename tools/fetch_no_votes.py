"""Downloads Storting votes from data.stortinget.no for the cases that belong to the four topics.
  python3 -I fetch_no_votes.py OUTDIR 2021-2022 2022-2023 ..."""
import sys, json, os, time, re, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def get(u):
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request('https://data.stortinget.no/eksport/' + u + '&format=json', headers={'User-Agent': 'story-map-build/1.0'}), timeout=120))
        except Exception as e: time.sleep(4 * (t + 1))
    return None
def topics(s):
    em = ' '.join(e['navn'] for e in (s.get('emne_liste') or [])).lower(); k = (s.get('komite') or {}).get('navn') or ''; t = []
    if k == 'Energi- og miljøkomiteen' or re.search(r'miljø|klima|naturvern|forurens', em): t.append('env')
    if k == 'Arbeids- og sosialkomiteen' or re.search(r'arbeidsliv|arbeidsmiljø|trygd|sosial', em): t.append('lab')
    if re.search(r'innvandr|asyl|flyktning|utlending', em): t.append('immig')
    if re.search(r'likestilling|diskriminer', em): t.append('eq')
    return t
cases = json.load(open(OUT + '/cases.json')) if os.path.exists(OUT + '/cases.json') else {}
for ses in sys.argv[2:]:
    d = get('saker?sesjonid=' + ses)
    for s in (d or {}).get('saker_liste', []):
        t = topics(s)
        if t: cases[str(s['id'])] = {'t': t, 'title': s.get('korttittel') or '', 'ses': ses}
    print(ses, len(cases), flush=True)
json.dump(cases, open(OUT + '/cases.json', 'w'), ensure_ascii=False)
def one(sid):
    f = f'{OUT}/s{sid}.json'
    if os.path.exists(f): return
    res = []
    for v in (get('voteringer?sakid=' + sid) or {}).get('sak_votering_liste', []):
        if not v.get('personlig_votering'): continue
        r = get('voteringsresultat?VoteringId=%s' % v['votering_id'])
        rows = [[x['representant']['id'], x['representant']['fornavn'] + ' ' + x['representant']['etternavn'], (x['representant'].get('parti') or {}).get('id', ''), x['votering']] for x in (r or {}).get('voteringsresultat_liste', [])]
        res.append({'id': v['votering_id'], 'date': v.get('votering_tid'), 'rows': rows})
    json.dump(res, open(f, 'w'), ensure_ascii=False)
import concurrent.futures as cf
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, list(cases)))
print('done', flush=True)
