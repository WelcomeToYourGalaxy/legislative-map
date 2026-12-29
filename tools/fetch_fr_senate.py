"""Downloads public ballots (scrutins publics) of the French Senate from www.senat.fr and the senators' list from data.senat.fr.

  python3 fetch_fr_senate.py DIR [FIRST_SESSION] [LAST_SESSION]

A session is named by the year it opens in (2025 is the session of October 2025 to September 2026).
Writes DIR/scrutins.json: [{id, session, n, title, votes: {matricule: 'p' | 'c' | 'a' | 'n'}}] and DIR/senators.json."""
import sys, os, re, json, time, html, urllib.request
D = sys.argv[1]; A = int(sys.argv[2]) if len(sys.argv) > 2 else 2023; Z = int(sys.argv[3]) if len(sys.argv) > 3 else 2026; os.makedirs(D, exist_ok=True)
def get(url):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'story-map-build/1.0'}), timeout=60) as r: time.sleep(.2); return r.read().decode('utf-8', 'replace')
        except Exception as e:
            if getattr(e, 'code', 0) == 404: return ''
            if n == 3: print('failed', url, e, flush=True); return ''
            time.sleep(5 * (n + 1))
out = json.load(open(f'{D}/scrutins.json')) if os.path.exists(f'{D}/scrutins.json') else []; have = {x['id'] for x in out}
for y in range(A, Z + 1):
    page = get(f'https://www.senat.fr/scrutin-public/scr{y}.html')
    for m in re.finditer(r'href="[^"]*scr%d-(\d+)\.html"[^>]*>(.*?)</a>(.*?)(?=<a |</p>|</li>)' % y, page, re.S):
        n = int(m.group(1)); sid = f'{y}-{n}'
        if sid in have: continue
        title = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', m.group(3)))).strip(' :-')
        j = get(f'https://www.senat.fr/scrutin-public/{y}/scr{y}-{n}.json')
        if not j: continue
        d = get(f'https://www.senat.fr/scrutin-public/{y}/scr{y}-{n}.html') if n % 25 == 1 else ''
        dm = re.search(r's\u00e9ance du (\d+)(?:er)? (\S+) (\d{4})', html.unescape(d))
        out.append({'id': sid, 'session': y, 'n': n, 'title': title, 'day': ' '.join(dm.groups()) if dm else '', 'votes': {v['matricule']: v['vote'] for v in json.loads(j).get('votes', [])}}); have.add(sid)
    json.dump(out, open(f'{D}/scrutins.json', 'w'), ensure_ascii=False); print(y, len(out), flush=True)
open(f'{D}/senators.json', 'w').write(get('https://data.senat.fr/data/senateurs/ODSEN_GENERAL.json'))
if out and not out[-1]['day']:                      # the date of the last ballot, so the period covered can be stated
    d = get(f"https://www.senat.fr/scrutin-public/{out[-1]['session']}/scr{out[-1]['session']}-{out[-1]['n']}.html")
    dm = re.search(r's\u00e9ance du (\d+)(?:er)? (\S+) (\d{4})', html.unescape(d)); out[-1]['day'] = ' '.join(dm.groups()) if dm else ''
    json.dump(out, open(f'{D}/scrutins.json', 'w'), ensure_ascii=False)
