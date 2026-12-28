import json,sys,time,urllib.request,urllib.parse
UA={'User-Agent':'story-map-build/1.0 (research script)','Accept':'application/sparql-results+json'}
def sparql(q,tries=3):
    for t in range(tries):
        try:
            req=urllib.request.Request('https://query.wikidata.org/sparql',data=urllib.parse.urlencode({'query':q}).encode(),headers=UA)
            return json.load(urllib.request.urlopen(req,timeout=120))['results']['bindings']
        except Exception as e:
            print('retry',t,str(e)[:120],flush=True); time.sleep(6*(t+1))
    return None
def links(title):
    q='''SELECT DISTINCT ?item ?itemLabel ?partyLabel WHERE { SERVICE wikibase:mwapi { bd:serviceParam wikibase:endpoint "en.wikipedia.org"; wikibase:api "Generator"; mwapi:generator "links"; mwapi:titles "%s"; mwapi:gplnamespace "0"; mwapi:gpllimit "max"; wikibase:limit 2000 . ?item wikibase:apiOutputItem mwapi:item . } ?item wdt:P31 wd:Q5 . FILTER NOT EXISTS {?item wdt:P570 ?d} OPTIONAL { ?item p:P102 ?ps . ?ps ps:P102 ?party . FILTER NOT EXISTS {?ps pq:P582 ?pe} } SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul" } }'''%title.replace('"','\\"')
    return sparql(q)
def search(s):
    q='''SELECT ?title WHERE { SERVICE wikibase:mwapi { bd:serviceParam wikibase:endpoint "en.wikipedia.org"; wikibase:api "Search"; mwapi:srsearch "%s"; mwapi:srlimit "8" . ?title wikibase:apiOutput mwapi:title . } }'''%s.replace('"','\\"')
    return [x['title']['value'] for x in (sparql(q) or [])]
if __name__=='__main__':
    if sys.argv[1]=='s': print(search(sys.argv[2]))
    else:
        r=links(sys.argv[2]); print(len(r or [])); print([(x['itemLabel']['value'],x.get('partyLabel',{}).get('value','')) for x in (r or [])][:12])

def gsearch(s,n=6):
    q='''SELECT ?title ?item WHERE { SERVICE wikibase:mwapi { bd:serviceParam wikibase:endpoint "en.wikipedia.org"; wikibase:api "Generator"; mwapi:generator "search"; mwapi:gsrsearch "%s"; mwapi:gsrlimit "%d" . ?title wikibase:apiOutput mwapi:title . ?item wikibase:apiOutputItem mwapi:item . } }'''%(s.replace('"','\\"'),n)
    return [x['title']['value'] for x in (sparql(q,1) or [])]
