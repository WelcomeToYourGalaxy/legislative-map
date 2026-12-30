"""Writes ../officials/<ISO3>.json and ../officials/index.json for the Global Legislative Accountability Map.

For each country: (1) members sitting now, (2) people recorded in an earlier term who are not sitting now,
(3) people recorded as candidates at an election since 2015 who are not sitting now, (4) what V-Party says
about each party, and (5) a forecast: the election calendar, how many seats usually change hands, and what the
measured habits of the country's politics lead one to expect.

Sources: OpenSanctions PEPs and Wikidata (sitting members, built in the maps repo: legislature-members/),
EveryPolitician (terms to 2019), the Global Leadership Project (members about 2010-13), Wikidata (candidacies,
election dates, sitting members of countries the first source lacks), V-Dem v16 and V-Party.

  python3 -I build_officials.py MEMBERS_DIR WORKDIR GLP.csv VDEM_ROUND5.csv [TODAY]
WORKDIR holds gap2.json, ep.json, cand.json, elections.json, qiso.json made by the fetch scripts beside this one."""
import json, re, os, sys, glob, csv, unicodedata, collections, datetime
csv.field_size_limit(10 ** 9)
MEM, W, GLP, V5 = sys.argv[1:5]
TODAY = sys.argv[5] if len(sys.argv) > 5 else datetime.date.today().isoformat()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'officials'); os.makedirs(OUT, exist_ok=True)
J = lambda f: json.load(open(os.path.join(W, f), encoding='utf8'))
QI = J('qiso.json'); GAP = J('gap2.json'); EP = J('ep.json'); CAND = J('cand.json')
for k, v in J('gap3.json').items():      # a second, wider query for some countries
    if v: GAP[k] = (GAP.get(k) or []) + v
WP = J('wp.json') if os.path.exists(os.path.join(W, 'wp.json')) else {}
NATR = [json.load(open(f, encoding='utf8')) for f in sorted(glob.glob(os.path.join(W, 'ratings_*.json')))]   # national chambers, made by rate_<country>_members.py
EPR = J('ep_ratings.json') if os.path.exists(os.path.join(W, 'ep_ratings.json')) else {'c': {}}   # made by rate_ep_members.py
VD = {r['country_text_id']: r for r in csv.DictReader(open(V5, encoding='utf8'))}
def num(r, k):
    try:
        x = float(r.get(k, '')); return x if x == x else None
    except (TypeError, ValueError): return None
def fold(s): return re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if not unicodedata.combining(c)))
def key(name): return ' '.join(sorted(w for w in fold(name).split() if len(w) > 1))
QID = re.compile(r'Q\d+$')
RX = re.compile(r"\b(member|deput|senat|representative|mp\b|congress|legislat|parliamentarian|teachta|knesset)", re.I)
BAD = re.compile(r"\b(secretary|assistant|minister|speaker|president|chair|leader|clerk|whip|director|governor|mayor|ambassador|judge|commission|provincial|regional|state legislat|municipal|city|county|local|european parliament|pan-african|youth|former|committee|substitute|sami|alternate|attached|assigned|deputation|opposition member|lord temporal|board|panel|tribunal|authority|agency|polytechnic|caucus|constituent|transitional|temporary)\b|council,", re.I)
NOSIT = {'NER', 'MLI', 'BFA', 'GIN', 'SDN', 'MMR', 'AFG'}   # no sitting elected chamber on the build date
cap = lambda s: s[:1].upper() + s[1:]

# ---------- sitting members: the maps repo files, then Wikidata for countries those lack
cur = {}; parties = {}; names = {}
for f in sorted(glob.glob(os.path.join(MEM, '???.json'))):
    d = json.load(open(f, encoding='utf8')); iso = d['iso']; names[iso] = d.get('n', '')
    parties[iso] = d.get('parties', [])
    cur[iso] = [{'l': p['l'], 'src': p['src'], 'm': [[m[0], m[1] if len(m) > 1 else -1] for m in p['m']]} for p in d.get('posts', [])]
wd_past = collections.defaultdict(list)
NEXT = {r['iso3']: r for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'next_elections.csv'), encoding='utf8'))}
def since_year(iso):    # the year of the election before the next one due: a member who began before it may no longer sit
    nx = NEXT.get(iso, {})
    if nx.get('term_years') and nx.get('next_legislative_election'):
        y = int(nx['next_legislative_election'][:4]) - int(nx['term_years'])
        if y <= int(TODAY[:4]): return y
    return 2021
for iso, rows in GAP.items():
    if not rows or sum(len(p['m']) for p in cur.get(iso, [])): continue
    by = collections.defaultdict(list)
    for r in rows: by[r[2]].append(r)      # r = name, qid, post, party, start, end, term, term start
    for lab, rs in by.items():
        if QID.match(lab) or not RX.search(lab) or BAD.search(lab): continue
        since = since_year(iso); sit = {}; old = collections.defaultdict(dict)
        for r in rs:
            if QID.match(r[0]): continue
            begun = (r[7] or r[4])[:4]; party = r[3] if r[3] and not QID.match(r[3]) else ''
            if iso not in NOSIT and not r[5] and begun and int(begun) >= since - 1: sit[r[1]] = [r[0], party]
            else: old[(r[6] if r[6] and not QID.match(r[6]) else '') or begun or '?'][r[1]] = [r[0], party, r[4][:4], r[5][:4]]
        if len(sit) >= 4:
            plist = parties.setdefault(iso, []); pi = {p['n']: i for i, p in enumerate(plist)}; mm = []
            for m in sit.values():
                if m[1] and m[1] not in pi: pi[m[1]] = len(plist); plist.append({'n': m[1]})
                mm.append([m[0], pi.get(m[1], -1)])
            cur.setdefault(iso, []).append({'l': cap(lab), 'src': 'wd', 'm': sorted(mm, key=lambda m: fold(m[0]))})
        else:
            for q, m in sit.items(): old['recent'][q] = m + ['', '']
        for t, mem in old.items():
            if len(mem) >= 3: wd_past[iso].append((cap(lab), t, list(mem.values())))

# ---------- Wikipedia list pages, read as the people each page links to (only members who have an article)
wp_past = collections.defaultdict(list)
for iso, pages in WP.items():
    for pg in (pages or []):
        t = pg['title']; ys = [int(y) for y in re.findall(r'(?:19|20)\d\d', t)]
        mem = [m for m in pg['m'] if not QID.match(m[0])]
        since = since_year(iso)
        sitting = iso not in NOSIT and ('current' in t.lower() or (re.search(r'\bpresent\b', t) and (not ys or max(ys) >= since - 1)) or (ys and max(ys) > int(TODAY[:4])))
        if sitting and not sum(len(p['m']) for p in cur.get(iso, []) if p['src'] != 'wp' and len(p['m']) >= 0.5 * len(mem)):
            plist = parties.setdefault(iso, []); pi = {p['n']: i for i, p in enumerate(plist)}; mm = []
            for m in mem:
                if m[1] and m[1] not in pi: pi[m[1]] = len(plist); plist.append({'n': m[1]})
                mm.append([m[0], pi.get(m[1], -1)])
            cur[iso] = [p for p in cur.get(iso, []) if p['src'] != 'wd'] + [{'l': t, 'src': 'wp', 'm': sorted(mm, key=lambda m: fold(m[0]))}]
        else: wp_past[iso].append((t, [[m[0], m[1], '', ''] for m in mem]))

# ---------- earlier members
glp = collections.defaultdict(list)
GN = {'Sudan, South': 'SSD', 'Cape Verde': 'CPV', 'China, Republic of (Taiwan)': 'TWN', 'Kosovo': 'XKX', 'Libya (Libyan Arab Jamahiriya)': 'LBY', 'Congo, Democratic Republic of the': 'COD',
      'Palestinian Territory, Occupied': 'PSE', 'Timor-Leste (East Timor)': 'TLS', 'Korea, South': 'KOR', 'Turkey': 'TUR', 'United Kingdom (Great Britain)': 'GBR', 'Syria (Syrian Arab Republic)': 'SYR',
      "China, People's Republic of": 'CHN', 'Macedonia': 'MKD', 'Korea, North': 'PRK', "Cote d'Ivoire (Ivory Coast)": 'CIV'}
try:
    import pycountry
    def iso_of(n):
        if n in GN: return GN[n]
        try: return pycountry.countries.lookup(n).alpha_3
        except LookupError: return None
    for x in csv.DictReader(open(GLP, encoding='utf-8-sig', errors='replace'), delimiter=';'):
        if x.get('person_office_type_1') not in ('Member of Parliament', 'Assembly leader'): continue
        iso = iso_of(x.get('country_title', '')); nm = (x.get('person_title') or '').strip()
        if iso and nm: glp[iso].append([nm, (x.get('person_aff_party') or '').strip(), x.get('person_house') or ''])
except ImportError:
    print('pycountry missing: Global Leadership Project rows skipped')

def months(a, b):   # whole months from date a to date b, either may lack the day
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])

def forecast(iso, nm):
    r = VD.get(iso, {}); L = []; fc = {}
    nx = NEXT.get(iso, {})
    ey = num(r, 'el_year'); held = None
    if nx.get('term_years') and nx.get('next_legislative_election'):     # the election before the next one due
        y = int(nx['next_legislative_election'][:4]) - int(nx['term_years'])
        if y <= int(TODAY[:4]) and (not ey or y > ey): held = y
    if held: fc['last'] = [str(held), 'due']
    elif ey: fc['last'] = [str(int(ey)), 'vdem']
    big = num(r, 'v2ellostsl'); bic = num(r, 'v2lgbicam')
    nochamber = bic is not None and bic < 0.5 and not (held and held >= 2026)
    if nx.get('term_years'): fc['term'] = int(nx['term_years'])
    if nx.get('next_legislative_election') and nx['next_legislative_election'] >= TODAY[:7]:
        fc['next'] = ['Election to the legislature', nx['next_legislative_election']]
        left = 99 if nochamber else months(TODAY, nx['next_legislative_election']); total = fc.get('term', 0) * 12
        if nochamber: pass
        elif left <= 12: L.append(['An election is due within a year', 'Expect few hard decisions before the vote, more spending that voters can see, and members spending their time in their districts. Bills that are not passed before the chamber rises usually lapse.'])
        elif total and total - left <= 12: L.append(['A new term has just begun', 'This is when the largest laws are passed, because the winners are at full strength and the next vote is far away. Expect the government\u2019s main programme to be put through in these months.'])
        elif total: L.append(['The middle of the term', 'About ' + str(max(1, round((total - left) / 12))) + ' of ' + str(fc['term']) + ' years have passed. Expect routine lawmaking, the yearly budget and the work of committees to fill the calendar. This is the best time to follow a bill from start to finish.'])
    tn = [[h['house'], h['turn'], h['ntr']] for h in EP.get(iso, []) if h.get('turn') is not None]
    if tn: fc['turn'] = tn
    if bic is not None and bic < 0.5 and not nochamber:
        L.append(['A chamber newly elected', 'V-Dem recorded no sitting legislature here in 2025, and an election has been held since. The measured habits of the new chamber are not yet known, so only the calendar is given.'])
        fc['lines'] = L; return fc
    if nochamber:
        L.append(['No working chamber', 'V-Dem records no sitting legislature here in 2025. Expect law to be made by decree, and expect any list of members below to be of a chamber that has been dissolved or suspended.'])
        fc['lines'] = L; return fc
    if big is not None and ey:
        fc['big'] = [round(big), int(ey)]
        stale = ' An election has been held since, so check the present shares.' if held else ''
        if big >= 66.7: L.append(['One party far ahead', f'The largest party took {big:.0f}% of the seats in {int(ey)}. Expect what the leadership sends to the chamber to pass with little change. The real contest is inside the ruling party, before a bill is published.' + stale])
        elif big >= 50: L.append(['A single-party majority', f'The largest party took {big:.0f}% of the seats in {int(ey)}. Expect its bills to pass. The places where a text can still change are the committee stage and the governing party\u2019s own meetings.' + stale])
        else: L.append(['No party has a majority', f'The largest party took {big:.0f}% of the seats in {int(ey)}. Expect laws to depend on bargains between parties, struck before the vote. A small party can hold the deciding votes, so watch what it asks for.' + stale])
    v = num(r, 'v2psnatpar_ord')
    if v == 1: L.append(['Divided control', 'Different parties control the government and the legislature, or its two chambers. Expect delay, vetoes and deadline bargains, most of all over the budget.'])
    elif v == 2: L.append(['Unified control', 'One party controls both the government and the legislature. Expect fast passage of the government\u2019s programme and few defeats on the floor.'])
    elif v == 0 and (big is None or big < 50): L.append(['Coalition control', 'A coalition of parties controls both the government and the legislature. Expect the coalition agreement to settle most questions in advance, and expect trouble when a partner threatens to leave.'])
    v = num(r, 'v2psoppaut_ord')
    if v is not None and v <= 1: L.append(['No independent opposition', 'Opposition parties are banned or are not independent of those in power. Expect the chamber to approve what the executive sends, and do not read a unanimous vote as agreement.'])
    elif v == 2: L.append(['A constrained opposition', 'Only some opposition parties are independent of those in power. Expect real debate on some subjects and none on others.'])
    xs = [x for x in (num(r, 'v2exdfpphs_ord'), num(r, 'v2exdfpphg_ord')) if x is not None]
    if xs and min(xs) == 0: L.append(['Bills come from the executive', 'On some subjects only the head of state or head of government may propose a law. Expect the important bills to arrive already written, and members to react to them and not to write them.'])
    v = num(r, 'v2lgsrvlo')
    if v is not None and v > 0: L.append(['Members can be ministers', 'A member can hold a government post at the same time. Expect members of the governing side to vote with the leadership, since promotion depends on it.'])
    v = num(r, 'v2dlconslt_ord')
    if v is not None and v <= 2: L.append(['Little consultation', 'Before important changes, those in power consult only a narrow circle. Expect bills to appear with little notice and short periods for comment.'])
    elif v is not None and v >= 4: L.append(['Wide consultation', 'Before important changes, those in power consult other parties and organised groups. Expect a public consultation stage, which is the cheapest moment for an outsider to be heard.'])
    v = num(r, 'v2elpubfin_ord')
    if v is not None and v <= 1: L.append(['Campaigns paid for privately', 'There is little or no public money for campaigns. Expect members and candidates to spend much of their time raising money, and expect donors to be heard first.'])
    v = num(r, 'v2psprlnks_ord')
    if v is not None and v <= 1: L.append(['Votes tied to personal rewards', 'The main parties hold voters mostly through goods, cash and jobs. Expect members to be judged on what they deliver locally and not on how they vote on national bills.'])
    v = num(r, 'v2dlreason_ord')
    if v is not None and v <= 1: L.append(['Decisions without reasons', 'Those in power seldom give the public sound reasons before deciding. Expect to have to find the reasons yourself, in committee papers, audit reports and the press.'])
    v = num(r, 'v2lgdomchm_ord')
    if v is not None and bic is not None and bic >= 1.5:
        if v >= 3: L.append(['The upper chamber is the stronger', 'Expect the upper chamber to be where bills are stopped or rewritten.'])
        elif v == 2: L.append(['Two chambers of equal weight', 'Expect bills to move back and forth between the chambers, and expect the final text to be settled in a small joint committee.'])
    fc['lines'] = L
    return fc

# ---------- write
stat = collections.Counter(); index = {}
ALL = sorted(set(cur) | set(EP) | set(CAND) | set(glp))
for iso in ALL:
    if not re.match(r'[A-Z]{3}$', iso): continue
    nm = names.get(iso) or VD.get(iso, {}).get('country_name') or iso
    C = cur.get(iso, []); sitting = {key(m[0]) for p in C for m in p['m']}
    past = []; seenp = set(sitting)
    def add(label, src, note, rows):
        mem = []
        for x in rows:
            k = key(x[0])
            if not k or k in seenp: continue
            seenp.add(k); mem.append(x)
        if mem: past.append({'l': label, 'src': src, 'note': note, 'm': sorted(mem, key=lambda m: fold(m[0]))})
    for h in EP.get(iso, []):
        add(h['house'], 'ep', 'recorded in a term between ' + (min((p[2] for p in h['people'] if p[2]), default='') or '?') + ' and 2019',
            [[p[0], p[1], p[2], p[3]] for p in sorted(h['people'], key=lambda p: p[3], reverse=True)])
    for lab, t, mem in sorted(wd_past.get(iso, []), key=lambda x: x[1], reverse=True):
        add(lab, 'wd', 'term ' + t if t != 'recent' else 'recent, may no longer sit', mem)
    for t, mem in wp_past.get(iso, []): add(t, 'wp', 'people linked from the Wikipedia list of that name', mem)
    if glp.get(iso): add('Members of parliament about 2010 to 2013', 'glp', 'Global Leadership Project', [[g[0], g[1], '', ''] for g in glp[iso]])
    cands = []; byel = collections.defaultdict(list)
    for c in CAND.get(iso, []):     # name, qid, election, date, party
        if QID.match(c[0]) or QID.match(c[2]): continue
        if re.search(r'local|municipal|mayor|city council|town council|borough council|district council|parish council|gemeenteraad|provinciale|waterschap|european|regional|provincial|county|city|presidential|gubernatorial|governor|attorney|secretary of state|treasurer|auditor|superintendent|commissioner|judge|court|referendum|leadership', c[2], re.I): continue
        byel[c[3][:4]].append(c)
    seenc = set(sitting)
    for d, rows in sorted(byel.items(), reverse=True):
        mem = []
        for c in rows:
            k = key(c[0])
            if k in seenc: continue
            seenc.add(k); mem.append([c[0], '' if QID.match(c[4] or '') else c[4], c[2]])
        if mem: cands.append({'l': 'Stood in ' + d, 'd': d, 'm': sorted(mem, key=lambda m: fold(m[0]))})
    fc = forecast(iso, nm)
    seats = num(VD.get(iso, {}), 'v2elloseat')
    nc = sum(len(p['m']) for p in C); npast = sum(len(p['m']) for p in past); ncand = sum(len(p['m']) for p in cands)
    d = {'iso': iso, 'n': nm, 'built': TODAY, 'cur': C, 'parties': parties.get(iso, []), 'past': past, 'cand': cands, 'fc': fc}
    if seats: d['seats'] = int(seats)
    K = ('env', 'eq', 'immig', 'lab', 'loy', 'att'); d['rated'] = []
    if EPR['c'].get(iso):
        d['rated'].append({'l': 'Members of the European Parliament', 'srcname': 'HowTheyVote.eu', 'from': EPR['first'], 'to': EPR['export'], 'minv': EPR['minv'],
                           'sides': 'Environment, equality and migration: the side taken by most of the Greens/EFA group. Workers and welfare: the side taken by most of The Left group. The other side in each case is the one taken by most of the European Conservatives and Reformists.',
                           'm': [[r['n'], r['p'], r['g'], r['sit']] + [r[k] for k in K] for r in EPR['c'][iso]]})
    for X in NATR:
        if X['c'].get(iso):
            d['rated'].append({'l': X['l'], 'srcname': X['srcname'], 'from': X['first'], 'to': X['to'], 'minv': X['minv'],
                               'sides': X.get('sides') or 'On all four subjects the named side is the one taken by most ' + X['side'] + ', and the other side the one taken by most ' + X['other'] + '. Subjects are those under which each bill is officially filed; votes on bills with no subject on file are not counted, so some members have too few votes for a figure.',
                               'm': [[r['n'], r['p'], r['g'], r['sit']] + [r[k] for k in K] for r in X['c'][iso]]})
    stat['rated_members'] += sum(len(b['m']) for b in d['rated'])
    d['rated'].sort(key=lambda b: b['srcname'] == 'HowTheyVote.eu')     # the country's own chamber first
    if not d['rated']: del d['rated']
    json.dump(d, open(f'{OUT}/{iso}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    index[iso] = {'n': nm, 'cur': nc, 'past': npast, 'cand': ncand, **({'next': fc['next']} if 'next' in fc else {}), **({'last': fc['last'][0]} if 'last' in fc else {})}
    stat['current'] += nc; stat['earlier'] += npast; stat['candidates'] += ncand
    stat['countries_current'] += 1 if nc else 0; stat['countries_any'] += 1 if (nc or npast or ncand) else 0
json.dump({'built': TODAY, **stat, 'c': index}, open(OUT + '/index.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print(dict(stat), 'files', len(index))
import subprocess
subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'add_sitting_lists.py')], check=True)    # places the sources above miss
