import json,os,urllib.request,time,concurrent.futures as cf
c=json.load(open('countries.json')); os.makedirs('csv',exist_ok=True)
jobs=[]
for x in c:
    for l in x['legislatures']:
        for p in l['legislative_periods']:
            u=p['csv_url'].replace('cdn.rawgit.com','raw.githubusercontent.com')
            jobs.append((u, 'csv/%s__%s__%s.csv'%(x['code'],l['slug'],p['slug'])))
def get(j):
    u,f=j
    if os.path.exists(f) and os.path.getsize(f)>0: return 1
    for t in range(4):
        try:
            d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'story-map-build/1.0'}),timeout=60).read()
            open(f,'wb').write(d); return 1
        except Exception as e: time.sleep(3*(t+1))
    print('FAIL',u,flush=True); return 0
with cf.ThreadPoolExecutor(4) as ex: r=list(ex.map(get,jobs))
print(len(jobs),sum(r),flush=True)
