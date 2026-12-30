import re,json,html
def strip(s):
    s=re.sub(r'<!--.*?-->','',s,flags=re.S); s=re.sub(r'<ref[^>]*/>','',s); s=re.sub(r'<ref.*?</ref>','',s,flags=re.S)
    return s
def tmpl(s):
    for _ in range(6):
        def f(m):
            parts=m.group(1).split('|'); n=parts[0].strip().lower(); a=[p for p in parts[1:] if not re.match(r'\s*\w+\s*=',p)]
            if n in('sortname',) and len(a)>=2: return a[0]+' '+a[1]
            if n in('sort','nts') and len(a)>=2: return a[1]
            if n.startswith(('party name','party link','polparty')) or n in('party','ppn','abbrev party name with color','abbrev party name with colour'): return a[0] if a else ''
            if n in('nowrap','small','center','nobr','ubl','plainlist','unbulleted list'): return ' '.join(a)
            if n in('ill','interlanguage link') and a: return a[0]
            if n in('lang','transl') and len(a)>1: return a[-1]
            return ''
        t=re.sub(r'\{\{([^{}]*)\}\}',f,s)
        if t==s: break
        s=t
    return s
def clean(s):
    s=tmpl(s); s=re.sub(r'\[\[(?:File|Image):[^\]]*\]\]','',s,flags=re.I)
    s=re.sub(r'\[\[(?:[^\[\]|]*\|)?([^\[\]]*)\]\]',r'\1',s); s=re.sub(r'\[https?:\S+ ([^\]]*)\]',r'\1',s)
    s=re.sub(r'<br\s*/?>',' / ',s); s=re.sub(r'<[^>]+>','',s); s=s.replace("'''",'').replace("''",'')
    return re.sub(r'\s+',' ',html.unescape(s)).strip(' *†‡#')
def cells(line,sep):
    out=[];d=0;cur='';i=0
    while i<len(line):
        two=line[i:i+2]
        if two in('[[','{{'): d+=1;cur+=two;i+=2;continue
        if two in(']]','}}'): d-=1;cur+=two;i+=2;continue
        if d==0 and (two=='||' or (sep=='!' and two=='!!')): out.append(cur);cur='';i+=2;continue
        cur+=line[i];i+=1
    out.append(cur); return out
def attr_split(c):
    d=0;i=0
    while i<len(c):
        two=c[i:i+2]
        if two in('[[','{{'): d+=1;i+=2;continue
        if two in(']]','}}'): d-=1;i+=2;continue
        if c[i]=='|' and d==0: return c[:i],c[i+1:]
        i+=1
    return '',c
def tables(x):
    x=strip(x); lines=x.split('\n'); res=[]; stack=[]; sec=['']*6
    for ln in lines:
        s=ln.strip()
        m=re.match(r'^(={2,6})\s*(.*?)\s*\1$',s)
        if m and not stack:
            l=len(m.group(1))-2; sec[l]=clean(m.group(2)); sec[l+1:]=['']*(len(sec)-l-1); continue
        if s.startswith('{|') or re.match(r'^:*\{\|',s): stack.append({'sec':' > '.join(a for a in sec if a),'rows':[[]]}); continue
        if not stack: continue
        t=stack[-1]
        if s.startswith('|}'): res.append(stack.pop()); continue
        if s.startswith('|-'): t['rows'].append([]); continue
        if s.startswith('|+'): continue
        if s.startswith(('|','!')):
            for c in cells(s[1:],s[0]):
                a,v=attr_split(c); rs=re.search(r'rowspan\s*=\s*"?(\d+)',a); cs=re.search(r'colspan\s*=\s*"?(\d+)',a)
                t['rows'][-1].append({'h':s[0]=='!','v':v,'rs':int(rs.group(1)) if rs else 1,'cs':int(cs.group(1)) if cs else 1,'a':a})
        elif t['rows'][-1]: t['rows'][-1][-1]['v']+='\n'+ln
    for t in res:
        grid=[];pend={}
        for r in t['rows']:
            if not r: continue
            row=[];col=0;it=iter(r);c=next(it,None)
            while c is not None or any(k>=col for k in pend):
                if col in pend:
                    n,v=pend[col];row.append(v);pend[col]=(n-1,v)
                    if n-1<=0: del pend[col]
                    col+=1;continue
                if c is None: row.append({'h':False,'v':'','t':''});col+=1;continue
                c['t']=clean(c['v'])
                for k in range(min(c['cs'],30)):
                    row.append(c)
                    if c['rs']>1: pend[col]=(c['rs']-1,c)
                    col+=1
                c=next(it,None)
            grid.append(row)
        h=0
        while h<len(grid) and grid[h] and all(c['h'] for c in grid[h]): h+=1
        heads=[]
        for j in range(max((len(r) for r in grid[:h]),default=0)):
            names=[]
            for r in grid[:h]:
                if j<len(r) and r[j]['t'] not in names: names.append(r[j]['t'])
            heads.append(' '.join(n for n in names if n))
        t['heads']=heads; t['body']=grid[h:]
    return res
