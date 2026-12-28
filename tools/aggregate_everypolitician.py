import csv,json,collections,pycountry,os,unicodedata,re
csv.field_size_limit(10**9)
C=json.load(open('/home/user/work/ep/countries.json'))
SP={'GB-NIR':None,'GB-SCT':None,'GB-WLS':None,'GE-AB':None,'GG-ALD':None,'AZ--NK':None,'CY-TRNC':None,'SH-HL':None,'GG-SRK':None,'SO-SOM':None,'X-SO':None,'MD-PMR':None,'XK':'XKX','UK':'GBR'}
out={}; turn={}
for x in C:
    code=x['code']
    if code in SP: iso=SP[code]
    else:
        pc=pycountry.countries.get(alpha_2=code); iso=pc.alpha_3 if pc else None
    if not iso: continue
    for l in x['legislatures']:
        per=sorted(l['legislative_periods'],key=lambda p:p.get('start_date') or '0')
        people={}; sets=[]
        for p in per:
            f='/home/user/work/ep/csv/%s__%s__%s.csv'%(code,l['slug'],p['slug'])
            if not os.path.exists(f): continue
            y0=(p.get('start_date') or '')[:4]; y1=(p.get('end_date') or '')[:4]
            ids=set()
            for r in csv.DictReader(open(f,encoding='utf-8')):
                i=r['id']; ids.add(i)
                e=people.setdefault(i,{'n':r['name'].strip(),'g':'','y0':y0,'y1':'','q':r.get('wikidata','')})
                if r.get('group') and r['group'].lower() not in('unknown','none',''): e['g']=r['group'].strip()
                if y0 and (not e['y0'] or y0<e['y0']): e['y0']=y0
                ye=(r.get('end_date') or '')[:4] or y1 or y0
                if ye>e['y1']: e['y1']=ye
                e['last']=p['slug']
            sets.append((p.get('start_date') or '',p['name'],ids))
        # turnover over last up to 3 transitions between comparable terms
        tr=[]
        for a,b in zip(sets,sets[1:]):
            if len(a[2])>=20 and len(b[2])>=20 and 0.6<=len(a[2])/len(b[2])<=1.67:
                tr.append(1-len(a[2]&b[2])/len(b[2]))
        tr=tr[-3:]
        last=sets[-1] if sets else None
        out.setdefault(iso,[]).append({'house':l['name'],'type':l.get('type',''),'lastterm':last[1] if last else '','laststart':last[0] if last else '','turn':round(sum(tr)/len(tr),3) if tr else None,'ntr':len(tr),
            'people':[[e['n'],e['g'],e['y0'],e['y1'],e['q'],1 if (last and i in last[2]) else 0] for i,e in people.items()]})
json.dump(out,open('ep.json','w'),ensure_ascii=False)
print(len(out),sum(len(h['people']) for v in out.values() for h in v))
for k in ['DNK','USA','GBR','HRV','SRB','KWT','PRK','CUB','IND']:
    print(k,[(h['house'],len(h['people']),h['lastterm'],h['laststart'],h['turn'],h['ntr']) for h in out.get(k,[])])
