"""Downloads recorded votes of the Chilean Chamber of Deputies from its open data service (opendata.camara.cl).

  python3 -I fetch_cl_votes.py OUTDIR 2022 2023 2024 2025 2026

Writes y<year>.json (the list of votes), v/<id>.json per vote: {id, date, title, rows:[[deputy id, name, vote code]]}
(1 for, 0 against, 2 abstained, 3 excused, 4 did not vote) and deputies.json: {id: [name, [[party, start, end]]]}."""
import sys, json, os, time, urllib.request, xml.etree.ElementTree as ET, concurrent.futures as cf
OUT = sys.argv[1]; os.makedirs(OUT + '/v', exist_ok=True); B = 'https://opendata.camara.cl/camaradiputados/WServices/'; NS = '{http://opendata.camara.cl/camaradiputados/v1}'
def get(u):
    for k in range(5):
        try: return ET.fromstring(urllib.request.urlopen(urllib.request.Request(B + u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=120).read())
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
t = lambda e, k: ((e.findtext(NS + k) if e is not None else '') or '').strip()
todo = []
for y in sys.argv[2:]:
    r = get('WSLegislativo.asmx/retornarVotacionesXAnno?prmAnno=' + y)
    for v in (r if r is not None else []): todo.append((t(v, 'Id'), t(v, 'Fecha'), t(v, 'Descripcion')))
print('votes', len(todo), flush=True)
def one(x):
    i, date, desc = x; f = f'{OUT}/v/{i}.json'
    if os.path.exists(f): return
    d = get('WSLegislativo.asmx/retornarVotacionDetalle?prmVotacionId=' + i)
    if d is None: return
    rows = []
    for v in d.iter(NS + 'Voto'):
        dp = v.find(NS + 'Diputado'); o = v.find(NS + 'OpcionVoto')
        rows.append([t(dp, 'Id'), ' '.join(x for x in (t(dp, 'Nombre'), t(dp, 'ApellidoPaterno'), t(dp, 'ApellidoMaterno')) if x), o.get('Valor') if o is not None else ''])
    art = ' '.join((e.text or '') for e in d.iter(NS + 'Articulo'))[:300]
    json.dump({'id': i, 'date': date[:10], 'title': desc + ' ' + art, 'rows': rows}, open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, todo))
dep = {}
r = get('WSDiputado.asmx/retornarDiputados')
for d in (r if r is not None else []):
    ms = [[t(m.find(NS + 'Partido'), 'Nombre'), t(m, 'FechaInicio')[:10], t(m, 'FechaTermino')[:10]] for m in d.iter(NS + 'Militancia')]
    dep[t(d, 'Id')] = [' '.join(x for x in (t(d, 'Nombre'), t(d, 'ApellidoPaterno'), t(d, 'ApellidoMaterno')) if x), ms]
json.dump(dep, open(OUT + '/deputies.json', 'w'), ensure_ascii=False); print('done', len(dep), flush=True)
