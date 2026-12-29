"""Downloads recorded votes of the Mexican Chamber of Deputies, 66th legislature, from its vote pages (sitl.diputados.gob.mx).

  python3 -I fetch_mx_votes.py OUTDIR [LAST_PERIOD=16]

Writes one file per vote, v<period>_<n>.json: {id, date, title, rows:[[deputy id, name, party, vote]]}."""
import sys, json, os, re, time, html, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]; LAST = int(sys.argv[2]) if len(sys.argv) > 2 else 16; os.makedirs(OUT, exist_ok=True); B = 'https://sitl.diputados.gob.mx/LXVI_leg/'
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(B + u, headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90).read().decode('utf-8', 'replace')
        except Exception as e:
            if k == 4: print('fail', u, e, flush=True); return None
            time.sleep(3 * (k + 1))
txt = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '|', re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', '', h, flags=re.S))))
MES = {m: i + 1 for i, m in enumerate('Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre'.split())}
ROW = re.compile(r'iddipt=(\d+)&pert=\d+"[^>]*>([^<]*)</a>.*?Estiloparrafoc"><span class="Estiloparrafoc">([^<]*)</span>', re.S)
todo = []
for p in range(1, LAST + 1):
    h = get(f'votacionesxperiodonplxvi.php?pert={p}') or ''
    for n in sorted(set(re.findall(r'votaciont=(\d+)', h)), key=int): todo.append((p, n))
print('votes', len(todo), flush=True)
def one(x):
    p, n = x; f = f'{OUT}/v{p}_{n}.json'
    if os.path.exists(f): return
    h = get(f'estadistico_votacionnplxvi.php?votaciont={n}')
    if h is None: return
    rows = []; title = ''; date = ''
    for pt in sorted(set(re.findall(r'listados_votacionesnplxvi\.php\?partidot=(\d+)&votaciont=' + n, h)), key=int):
        l = get(f'listados_votacionesnplxvi.php?partidot={pt}&votaciont={n}')
        if l is None: return
        t = txt(l); m = re.search(r'SESI.N DEL (\d+)-([A-Za-z]+)-(\d{4}) \| \| ([^|]*)\|\| \|\| \| ([^|]*)\|', t)
        party = pt
        if m: date = f'{m.group(3)}-{MES.get(m.group(2), 0):02d}-{int(m.group(1)):02d}'; title = m.group(4).strip(); party = m.group(5).strip() or pt
        rows += [[i, html.unescape(nm).strip(), party, v.strip()] for i, nm, v in ROW.findall(l)]
    json.dump({'id': f'{p}_{n}', 'date': date, 'title': title, 'rows': rows}, open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, todo))
print('done', flush=True)
