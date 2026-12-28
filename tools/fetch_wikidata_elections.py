import json,time,urllib.request,urllib.parse
UA={'User-Agent':'story-map-build/1.0 (research script)','Accept':'application/sparql-results+json'}
def sparql(q,tries=3):
    for t in range(tries):
        try:
            req=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':q}).encode(),headers=UA)
            return json.load(urllib.request.urlopen(req,timeout=120))['results']['bindings']
        except Exception as e:
            print('retry',t,str(e)[:80],flush=True); time.sleep(8*(t+1))
    return None
out=[]
for kind in ['Q1079032','Q152450','Q15280243','Q24333627','Q669262','Q40231']:
    for sub in (['wdt:P31'] if kind=='Q40231' else ['wdt:P31','wdt:P31/wdt:P279']):
        r=sparql('SELECT ?el ?l ?c ?d WHERE { ?el '+sub+' wd:'+kind+' ; wdt:P17 ?c ; wdt:P585 ?d . FILTER(?d >= "2019-01-01T00:00:00Z"^^xsd:dateTime) ?el rdfs:label ?l . FILTER(LANG(?l)="en") }')
        print(kind,sub,len(r) if r is not None else None,flush=True)
        out+=[[x['l']['value'],x['el']['value'].rsplit('/',1)[1],x['c']['value'].rsplit('/',1)[1],x['d']['value'][:10],kind] for x in (r or [])]
        time.sleep(2)
json.dump(out,open('elections.json','w'),ensure_ascii=False); print(len(out))
