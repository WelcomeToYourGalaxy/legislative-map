import urllib.request, urllib.parse, json, os, time, csv, io, sys
def get(p):
    u='https://data.riksdagen.se/voteringlista/?'+urllib.parse.urlencode(p)
    for t in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'story-map-build/1.0'}),timeout=120).read().decode('utf-8-sig')
        except Exception as e: time.sleep(4*(t+1))
    return None
os.makedirs('bet',exist_ok=True); n=0
for rm in ['2022/23','2023/24','2024/25','2025/26','2026/27']:
    g=json.loads(get({'rm':rm,'sz':'5000','utformat':'json','gruppering':'bet'}))['voteringlista']['votering']
    pts_by={}
    for b in g: pts_by.setdefault(b['bet'],[]).append(b['punkt'])
    for bet,plist in pts_by.items():
        if not any(bet.startswith(x) for x in ('MJU','AU','SfU','SoU')): continue
        f='bet/%s_%s.csv'%(rm.replace('/','_'),bet)
        if os.path.exists(f): continue
        d=get({'rm':rm,'bet':bet,'sz':'10000','utformat':'csv','gruppering':''})
        if d is None: print('FAIL',rm,bet,flush=True); continue
        if d.count('\n')>=10000:   # too many rows: fetch by point
            parts=[get({'rm':rm,'bet':bet,'punkt':p,'sz':'10000','utformat':'csv','gruppering':''}) or '' for p in plist]
            d=parts[0]+''.join(x.split('\n',1)[1] if '\n' in x else '' for x in parts[1:]) if parts else d
        open(f,'w').write(d); n+=1; time.sleep(0.3)
    print(rm,len(pts_by),n,flush=True)
