"""Downloads recorded votes of the Italian Senate from its open-data SPARQL service (dati.senato.it/sparql).

  python3 fetch_it_senate.py DIR [LEGISLATURE]

Writes DIR/sittings.json {sitting uri: date}, DIR/s_<n>.json per sitting:
{"votes": {vote uri: [label, [bill titles]]}, "rows": [[vote uri, kind, senator uri]]}, and DIR/senators.json:
{senator uri: [name, [[group uri, from, to]]]} with DIR/groups.json {group uri: name}."""
import sys, os, json, time, csv, io, urllib.request, urllib.parse
D = sys.argv[1]; LEG = sys.argv[2] if len(sys.argv) > 2 else '19'; os.makedirs(D, exist_ok=True)
P = 'PREFIX osr: <http://dati.senato.it/osr/> PREFIX ocd: <http://dati.camera.it/ocd/> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> '
def q(query):
    url = 'https://dati.senato.it/sparql?' + urllib.parse.urlencode({'query': P + query, 'format': 'text/csv'})
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'story-map-build/1.0'}), timeout=180) as r:
                t = r.read().decode('utf-8'); time.sleep(.3)
            if t.lstrip().startswith('<'): raise RuntimeError('html answer')
            return list(csv.reader(io.StringIO(t)))[1:]
        except Exception as e:
            if n == 4: print('failed', e, query[:120], flush=True); return None
            time.sleep(10 * (n + 1))
def paged(query):
    out = []; off = 0
    while True:
        r = q(f'{query} LIMIT 10000 OFFSET {off}')
        if r is None: return None
        out += r; off += 10000
        if len(r) < 10000: return out
sit = dict(q(f'SELECT ?s ?d WHERE {{ ?s a osr:SedutaAssemblea ; osr:legislatura {LEG} ; osr:dataSeduta ?d }}'))
json.dump(sit, open(f'{D}/sittings.json', 'w'))
for s in sorted(sit, key=lambda u: int(u.rsplit('/', 1)[1]), reverse=len(sys.argv) > 3):      # a third argument walks the sittings newest first
    f = f"{D}/s_{s.rsplit('/', 1)[1]}.json"
    if os.path.exists(f): continue
    meta = paged(f'SELECT ?v ?l ?t WHERE {{ ?v a osr:Votazione ; osr:seduta <{s}> . OPTIONAL {{ ?v rdfs:label ?l }} OPTIONAL {{ ?v osr:oggetto ?o . ?o osr:relativoA ?b . ?b osr:titolo ?t }} }} ORDER BY ?v ?t')
    if meta is None: continue
    votes = {}
    for v, l, t in meta:
        votes.setdefault(v, [l, []])
        if t and t not in votes[v][1]: votes[v][1].append(t)
    rows = []; bad = False
    for k in ('favorevole', 'contrario', 'astenuto', 'presenteNonVotante', 'inCongedoMissione') if votes else ():
        r = q(f'SELECT ?v ?m WHERE {{ ?v osr:seduta <{s}> ; osr:{k} ?m }}')
        if r is not None and len(r) >= 10000:          # the service caps an answer at 10,000 rows: ask vote by vote instead
            r = []
            for v in votes:
                x = q(f'SELECT ?m WHERE {{ <{v}> osr:{k} ?m }}')
                if x is None: bad = True; break
                r += [[v, m[0]] for m in x]
        if r is None or bad: bad = True; break
        rows += [[v, k, m] for v, m in r]
    if bad: continue
    json.dump({'votes': votes, 'rows': rows}, open(f, 'w'), ensure_ascii=False); print(sit[s], len(votes), len(rows), flush=True)
sen = {}
for m, n, g, i, e in paged(f'SELECT ?m ?n ?g ?i ?e WHERE {{ ?m ocd:aderisce ?a ; rdfs:label ?n . ?a osr:legislatura {LEG} ; osr:gruppo ?g ; osr:inizio ?i . OPTIONAL {{ ?a osr:fine ?e }} }} ORDER BY ?m ?i ?g') or []:
    sen.setdefault(m, [n, []]); x = [g, i, e]
    if x not in sen[m][1]: sen[m][1].append(x)
json.dump(sen, open(f'{D}/senators.json', 'w'), ensure_ascii=False)
grp = {}                                               # a group's name is kept on its "denominazione" records; the latest one is used
for g, t, i in q('SELECT DISTINCT ?g ?t ?i WHERE { ?a osr:legislatura ' + LEG + ' ; osr:gruppo ?g . ?g osr:denominazione ?d . ?d osr:titolo ?t . OPTIONAL { ?d osr:inizio ?i } } ORDER BY ?g ?i') or []: grp[g] = {'titolo': t}
json.dump(grp, open(f'{D}/groups.json', 'w'), ensure_ascii=False)
