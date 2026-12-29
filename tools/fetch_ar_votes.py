"""Downloads recorded votes of the Argentine Chamber of Deputies from its public vote site (votaciones.hcdn.gob.ar).

  python3 -I fetch_ar_votes.py OUTDIR FIRST_ID LAST_ID        (5050 is about December 2023)

Writes one file per vote, v<id>.json: {id, date, title, rows:[[photo id, name, bloc, vote]]}. A number with no vote is skipped."""
import sys, json, os, re, time, html, urllib.request, urllib.error, concurrent.futures as cf
OUT, A, Z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
def get(i):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(f'https://votaciones.hcdn.gob.ar/votacion/{i}', headers={'User-Agent': 'story-map-build/1.0 (research script)'}), timeout=90).read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): return ''
            err = e
        except Exception as e: err = e
        if k == 4: print('fail', i, err, flush=True); return None
        time.sleep(3 * (k + 1))
ROW = re.compile(r'<tr(?: hidden)?><td>(?:<a href="/assets/diputados/([^"]*)">.*?</a>)?</td><th scope="row">(.*?)</th><td>(.*?)</td><td>(.*?)</td><td><span[^>]*>(.*?)</span></td></tr>', re.S)
def one(i):
    f = f'{OUT}/v{i}.json'
    if os.path.exists(f): return
    h = get(i)
    if h is None: return
    rows = [[m[0], html.unescape(m[1]).strip(), html.unescape(m[2]).strip(), m[4].strip()] for m in ROW.findall(h)]
    t = re.search(r'<h1>(.*?)</h1>', h, re.S); d = re.search(r'(\d{2})/(\d{2})/(20\d{2}) - \d{2}:\d{2}', h)
    json.dump({'id': i, 'date': f'{d.group(3)}-{d.group(2)}-{d.group(1)}' if d else '', 'title': html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip() if t else '', 'rows': rows} if rows else {}, open(f, 'w'), ensure_ascii=False)
with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, range(A, Z + 1)))
print('done', flush=True)
