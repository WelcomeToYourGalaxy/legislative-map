import sys,json,re,os,time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); import wl
NAMES={'ABW':'Aruba','ATG':'Antigua and Barbuda','BHS':'Bahamas','BRB':'Barbados','BWA':'Botswana','COK':'Cook Islands','COM':'Comoros','CPV':'Cape Verde','CUB':'Cuba','CUW':'Curaçao','DJI':'Djibouti','DMA':'Dominica','DNK':'Folketing','GMB':'Gambia','GNB':'Guinea-Bissau','GNQ':'Equatorial Guinea','GRD':'Grenada','GUY':'Guyana','HRV':'Sabor','HTI':'Haiti','KNA':'Saint Kitts and Nevis','LBR':'Liberia','LBY':'Libya','LSO':'Lesotho','MDV':'Maldives','MKD':'North Macedonia','MOZ':'Mozambique','MRT':'Mauritania','MUS':'Mauritius','NRU':'Nauru','PLW':'Palau','PRK':"Supreme People's Assembly",'PSE':'Palestinian Legislative Council','SLE':'Sierra Leone','SRB':'Serbia','SSD':'South Sudan','STP':'São Tomé and Príncipe','SWZ':'Eswatini','SXM':'Sint Maarten','SYC':'Seychelles','SYR':'Syria','TUV':'Tuvalu','VCT':'Saint Vincent and the Grenadines','WSM':'Samoa','YEM':'Yemen','BGD':'Jatiya Sangsad','CAF':'Central African Republic','COG':'Republic of the Congo','JAM':'Jamaica','KWT':'Kuwait','LCA':'Saint Lucia','MWI':'Malawi','AND':'Andorra','FSM':'Micronesia','LIE':'Liechtenstein','MCO':'Monaco','NIU':'Niue','PNG':'Papua New Guinea','TON':'Tonga'}
ALIAS={'BHS':['Bahamian','Bahamas'],'DNK':['Folketing'],'HRV':['Sabor','Croatia'],'PRK':['Supreme People','North Korea'],'PSE':['Palestin'],'BGD':['Jatiya','Bangladesh'],'COG':['Congo'],'SWZ':['Eswatini','Swazi'],'STP':['Tomé','Tome'],'CPV':['Cape Verde','Cabo Verde'],'WSM':['Samoa'],'FSM':['Micronesia'],'PNG':['Papua'],'GMB':['Gambia'],'MKD':['Macedonia'],'SRB':['Serbia'],'KNA':['Kitts'],'VCT':['Vincent'],'LCA':['Lucia'],'ATG':['Antigua'],'GNB':['Bissau'],'GNQ':['Equatorial'],'CAF':['Central African'],'SSD':['South Sudan'],'COK':['Cook Islands'],'CUW':['Cura'],'SXM':['Sint Maarten']}
OUT=json.load(open('wp.json')) if os.path.exists('wp.json') else {}
def yr(t):
    m=re.findall(r'(19|20)(\d\d)',t); ys=[int(a+b) for a,b in m]
    return (max(ys) if ys else 0, 1 if re.search(r'present',t) else 0)
for iso in (sys.argv[1:] or list(NAMES)):
    if iso in OUT: continue
    n=NAMES[iso]; titles=set()
    for q in ['intitle:"List of" intitle:members '+n, 'intitle:"List of MPs" '+n, 'intitle:"List of" intitle:elected '+n, 'intitle:Parliament intitle:th '+n]:
        try: titles|=set(wl.gsearch(q,10))
        except Exception as e: print('search fail',e)
        time.sleep(1)
    al=ALIAS.get(iso,[n])
    def ordn(t):
        m=re.match(r'(\d+)(st|nd|rd|th) ',t); return int(m.group(1)) if m else 0
    top=max([ordn(t) for t in titles if any(a.lower() in t.lower() for a in al)] or [0])
    ok=[t for t in titles if any(a.lower() in t.lower() for a in al) and re.search(r'members|MPs|deputies|senators|\d(st|nd|rd|th) (Parliament|National Assembly|Legislature)',t) and not re.search(r'European|female|women|Senate of Canada|Privy|United Nations|Presidency',t,re.I) and (yr(t)[0]>=2021 or yr(t)[1] or (top and ordn(t)==top) or re.search(r'^List of (current )?(members|MPs|senators|deputies) (of|in) ',t) and not yr(t)[0])]
    ok.sort(key=yr,reverse=True)
    best=None; pages=[]
    for t in ok[:3]:
        r=wl.links(t) or []
        ppl={}
        for x in r:
            ppl.setdefault(x['item']['value'].rsplit('/',1)[1],[x['itemLabel']['value'],''])
            if x.get('partyLabel') and not ppl[x['item']['value'].rsplit('/',1)[1]][1]: ppl[x['item']['value'].rsplit('/',1)[1]][1]=x['partyLabel']['value']
        print(iso,'|',t,'|',len(ppl),flush=True)
        if len(ppl)>=8: pages.append({'title':t,'m':list(ppl.values())}); best=1
        time.sleep(1.5)
    OUT[iso]=pages or None
    if not best: print(iso,'none; titles seen:',sorted(titles)[:6],flush=True)
    json.dump(OUT,open('wp.json','w'),ensure_ascii=False)
