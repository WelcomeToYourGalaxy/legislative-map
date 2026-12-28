import json,os,time,urllib.request,urllib.parse,sys
UA={'User-Agent':'story-map-build/1.0 (research script)','Accept':'application/sparql-results+json'}
def sparql(q,tries=3):
    for t in range(tries):
        try:
            req=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':q}).encode(),headers=UA)
            return json.load(urllib.request.urlopen(req,timeout=120))['results']['bindings']
        except Exception as e:
            print('retry',t,str(e)[:80],flush=True); time.sleep(8*(t+1))
    return None
QI=json.load(open('qiso.json')); IQ={v:k for k,v in QI.items()}
G=json.load(open('gap3.json')) if os.path.exists('gap3.json') else {}
for iso in sys.argv[1:]:
    if iso in G or iso not in IQ: continue
    r=sparql('SELECT DISTINCT ?p ?pLabel ?posLabel ?gLabel ?s ?e ?tLabel ?ts WHERE { { ?pos wdt:P17 wd:'+IQ[iso]+' } UNION { ?pos wdt:P1001 wd:'+IQ[iso]+' } UNION { ?pos wdt:P361/wdt:P17 wd:'+IQ[iso]+' } ?pos wdt:P279* wd:Q4175034 . ?p p:P39 ?st . ?st ps:P39 ?pos . OPTIONAL{?st pq:P580 ?s} OPTIONAL{?st pq:P582 ?e} OPTIONAL{?st pq:P2937 ?t . OPTIONAL{?t wdt:P580 ?ts}} OPTIONAL{?st pq:P4100 ?g} FILTER((BOUND(?s) && YEAR(?s)>=2019) || (BOUND(?ts) && YEAR(?ts)>=2019)) FILTER NOT EXISTS {?p wdt:P570 ?d} SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul,es,fr,de,pt,ru,da,hr,sr" } }')
    if r is None: continue
    G[iso]=[[x['pLabel']['value'],x['p']['value'].rsplit('/',1)[1],x['posLabel']['value'],x.get('gLabel',{}).get('value',''),x.get('s',{}).get('value','')[:10],x.get('e',{}).get('value','')[:10],x.get('tLabel',{}).get('value',''),x.get('ts',{}).get('value','')[:10]] for x in r]
    json.dump(G,open('gap3.json','w'),ensure_ascii=False); print(iso,len(r),flush=True); time.sleep(1.5)
