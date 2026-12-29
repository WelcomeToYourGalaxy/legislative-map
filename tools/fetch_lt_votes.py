"""Downloads recorded votes of the Lithuanian Seimas from its open data service (apps.lrs.lt/sip).

  python3 -I fetch_lt_votes.py OUTDIR 139 140 143 141 144 146 145      (session ids; these are the 2024- term)

Writes one file per sitting, p<id>.json: a list of {id, date, title, stage, what, rows:[[person id, name, group, vote]]}."""
import sys, json, os, time, urllib.request, xml.etree.ElementTree as ET, concurrent.futures as cf
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); B = 'https://apps.lrs.lt/sip/'
def get(u):
    for k in range(5):
        try: return ET.fromstring(urllib.request.urlopen(urllib.request.Request(B + u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90).read())
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
sittings = []
for s in sys.argv[2:]:
    r = get('p2b.ad_seimo_posedziai?sesijos_id=' + s)
    for e in (r.iter() if r is not None else []):
        if e.tag.startswith('SeimoPos'):
            i = [v for k, v in e.attrib.items() if k.endswith('_id')]
            if i: sittings.append(i[0])
print('sittings', len(sittings), flush=True)
def one(p):
    f = f'{OUT}/p{p}.json'
    if os.path.exists(f): return
    r = get('p2b.ad_seimo_posedzio_eiga_full?posedzio_id=' + p)
    if r is None: return
    res = []
    for q in r.iter('darbotvarkes-klausimas'):
        for b in q.iter('balsavimas'):
            if 'Balsavo' not in (b.findtext('antraste') or ''): continue          # agreed without a count
            d = get('p2b.ad_sp_balsavimo_rezultatai?balsavimo_id=' + b.get('bals_id'))
            if d is None: return
            rows = [[x.get('asmens_id'), (x.get('vardas') or '') + ' ' + (x.get('pavardė') or ''), x.get('frakcija') or '', x.get('kaip_balsavo') or ''] for x in d.iter('IndividualusBalsavimoRezultatas')]
            res.append({'id': b.get('bals_id'), 'date': (b.findtext('nuo') or '')[:10], 'title': q.findtext('pavadinimas') or '', 'stage': q.findtext('stadija') or '', 'what': b.findtext('aprasas') or '', 'rows': rows})
    json.dump(res, open(f, 'w'), ensure_ascii=False); print(p, len(res), flush=True)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, sittings))
print('done', flush=True)
