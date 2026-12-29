"""Downloads recorded votes of the Finnish Eduskunta from its open data service (avoindata.eduskunta.fi).

  python3 -I fetch_fi_votes.py OUTDIR [SINCE=2023-04-01]

Writes votes.json (the vote table, Finnish-language rows) and v/<id>.json per vote: [[person number, name, group, vote]]."""
import sys, json, os, time, urllib.request, urllib.parse, concurrent.futures as cf
OUT = sys.argv[1]; SINCE = sys.argv[2] if len(sys.argv) > 2 else '2023-04-01'; os.makedirs(OUT + '/v', exist_ok=True); B = 'https://avoindata.eduskunta.fi/api/v1/tables/'
def get(t, **q):
    u = B + t + '/rows?' + urllib.parse.urlencode(q)
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90))
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
rows = []; p = 0
while True:
    d = get('SaliDBAanestys', perPage=100, page=p); rows += d['rowData']; p += 1
    if not d['hasMore']: break
c = d['columnNames']; g = lambda r, k: (r[c.index(k)] or '').strip()
votes = [{'id': g(r, 'AanestysId'), 'date': g(r, 'IstuntoPvm')[:10], 'title': g(r, 'KohtaOtsikko') + ' ' + g(r, 'AanestysOtsikko'), 'doc': g(r, 'AanestysValtiopaivaasia')} for r in rows if g(r, 'KieliId') == '1' and g(r, 'IstuntoPvm')[:10] >= SINCE]
json.dump(votes, open(OUT + '/votes.json', 'w'), ensure_ascii=False); print('votes', len(votes), flush=True)
def one(v):
    f = f"{OUT}/v/{v['id']}.json"
    if os.path.exists(f): return
    res = []; p = 0
    while True:
        d = get('SaliDBAanestysEdustaja', perPage=100, page=p, columnName='AanestysId', columnValue=v['id'])
        if d is None: return
        cc = d['columnNames']; res += [[(r[cc.index(k)] or '').strip() for k in ('EdustajaHenkiloNumero', 'EdustajaEtunimi', 'EdustajaSukunimi', 'EdustajaRyhmaLyhenne', 'EdustajaAanestys')] for r in d['rowData']]; p += 1
        if not d['hasMore']: break
    json.dump([[r[0], r[1] + ' ' + r[2], r[3], r[4]] for r in res], open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, votes))
print('done', flush=True)
