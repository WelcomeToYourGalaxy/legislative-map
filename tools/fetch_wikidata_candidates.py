import json,os,time,urllib.request,urllib.parse
UA={'User-Agent':'story-map-build/1.0 (research script)','Accept':'application/sparql-results+json'}
def sparql(q,tries=3):
    for t in range(tries):
        try:
            req=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':q}).encode(),headers=UA)
            return json.load(urllib.request.urlopen(req,timeout=150))['results']['bindings']
        except Exception as e:
            print('retry',t,str(e)[:80],flush=True); time.sleep(8*(t+1))
    return None
QI=json.load(open('/home/user/work/mem/qiso.json'))
r=sparql('SELECT ?c (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p p:P3602 ?st . ?st ps:P3602 ?el . ?el wdt:P585 ?d ; wdt:P17 ?c . FILTER(YEAR(?d)>=2015) } GROUP BY ?c')
cs=[(x['c']['value'].rsplit('/',1)[1],int(x['n']['value'])) for x in r]
C=json.load(open('cand.json')) if os.path.exists('cand.json') else {}
for q,n in sorted(cs,key=lambda x:x[1]):
    iso=QI.get(q)
    if not iso or iso in C: continue
    rows=[]; ok=True
    for yr in ([None] if n<8000 else range(2015,2028)):
        f='FILTER(YEAR(?d)>=2015)' if yr is None else 'FILTER(YEAR(?d)=%d)'%yr
        r=sparql('SELECT ?p ?pLabel ?el ?elLabel ?d ?gLabel WHERE { ?el wdt:P17 wd:'+q+' ; wdt:P585 ?d . '+f+' ?p p:P3602 ?st . ?st ps:P3602 ?el . FILTER NOT EXISTS {?p wdt:P570 ?x} OPTIONAL{?st pq:P102 ?g} SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul,es,fr,de,pt,ru,nl,id,cs" } }')
        if r is None: ok=False; continue
        rows+=[[x['pLabel']['value'],x['p']['value'].rsplit('/',1)[1],x['elLabel']['value'],x['d']['value'][:10],x.get('gLabel',{}).get('value','')] for x in r]
        time.sleep(1.5)
    if ok or rows:
        C[iso]=rows; json.dump(C,open('cand.json','w'),ensure_ascii=False); print(iso,n,len(rows),flush=True)
