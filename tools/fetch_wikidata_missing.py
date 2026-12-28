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
QI=json.load(open('/home/user/work/mem/qiso.json')); IQ={v:k for k,v in QI.items()}
G=json.load(open('gap2.json')) if os.path.exists('gap2.json') else {}
for iso in json.load(open('miss.json')):
    if iso in G or iso not in IQ: continue
    r=sparql('SELECT ?p ?pLabel ?posLabel ?gLabel ?s ?e ?t ?tLabel ?ts WHERE { ?pos wdt:P1001 wd:'+IQ[iso]+' ; wdt:P279* wd:Q4175034 . ?p p:P39 ?st . ?st ps:P39 ?pos . OPTIONAL{?st pq:P580 ?s} OPTIONAL{?st pq:P582 ?e} OPTIONAL{?st pq:P2937 ?t . OPTIONAL{?t wdt:P580 ?ts}} OPTIONAL{?st pq:P4100 ?g} FILTER(BOUND(?t) || (BOUND(?s) && YEAR(?s)>=2015)) FILTER NOT EXISTS {?p wdt:P570 ?d} SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul,es,fr,de,pt,ru" } }')
    if r is None: G[iso]=None; continue
    G[iso]=[[x['pLabel']['value'],x['p']['value'].rsplit('/',1)[1],x['posLabel']['value'],x.get('gLabel',{}).get('value',''),x.get('s',{}).get('value','')[:10],x.get('e',{}).get('value','')[:10],x.get('tLabel',{}).get('value',''),x.get('ts',{}).get('value','')[:10]] for x in r]
    json.dump(G,open('gap2.json','w'),ensure_ascii=False); print(iso,len(r),flush=True); time.sleep(1.5)
# elections: legislative/general elections 2015+ and future
r=sparql('SELECT ?el ?elLabel ?c ?d ?kind WHERE { VALUES ?kind { wd:Q1079032 wd:Q152450 wd:Q15280243 wd:Q24333627 wd:Q40231 wd:Q669262 } ?el wdt:P31/wdt:P279? ?kind ; wdt:P17 ?c ; wdt:P585 ?d . FILTER(YEAR(?d)>=2012) ?c wdt:P31 wd:Q3624078 . SERVICE wikibase:label { bd:serviceParam wikibase:language "en" } }')
json.dump([[x['elLabel']['value'],x['el']['value'].rsplit('/',1)[1],x['c']['value'].rsplit('/',1)[1],x['d']['value'][:10],x['kind']['value'].rsplit('/',1)[1]] for x in (r or [])],open('elections.json','w'),ensure_ascii=False); print('elections',len(r or []),flush=True)
