"""Rates members of the United States Congress on their own recorded votes, from Voteview (voteview.com).

  python3 -I rate_us_members.py DIR OUT.json CONGRESS [CONGRESS ...]      e.g. 117 118 119

DIR holds HS<n>_members.csv, HS<n>_votes.csv and HS<n>_rollcalls.json for each Congress. The rule is the one
used for the European Parliament (see rate_ep_members.py): for each topic take the roll calls on bills that the
Congressional Research Service files under the topic, keep those on which most Democrats voted one way and most
Republicans the other, and give each member the share of their Yea and Nay votes that fell on the Democratic
side, 0 to 100. Fewer than MINV such votes: no score. Attendance and loyalty to the member's own party need no sides."""
import sys, json, pandas as pd
D, OUT = sys.argv[1:3]; CON = [int(c) for c in sys.argv[3:]]; MINV = 10
AREAS = {'env': ['Environmental Protection', 'Energy', 'Public Lands and Natural Resources'], 'eq': ['Civil Rights and Liberties, Minority Issues'],
         'immig': ['Immigration'], 'lab': ['Labor and Employment', 'Social Welfare', 'Families']}
SUBJ = {'eq': ['Sex, gender, sexual orientation discrimination', "Women's rights", 'Employment discrimination and employee rights']}
OMNI = ['Congress', 'Economics and Public Finance', 'Armed Forces and National Security']     # bills too broad for their subject list to mean much
rc = pd.concat([pd.DataFrame(json.load(open(f'{D}/HS{c}_rollcalls.json'))) for c in CON])
v = pd.concat([pd.read_csv(f'{D}/HS{c}_votes.csv') for c in CON]); m = pd.concat([pd.read_csv(f'{D}/HS{c}_members.csv') for c in CON])
m = m[m.chamber != 'President']; party = m.sort_values('congress').groupby('icpsr').party_code.last()
v = v.merge(party.rename('party'), left_on='icpsr', right_index=True); v['rid'] = v.congress.astype(str) + v.chamber + v.rollnumber.astype(str)
rc['rid'] = rc.congress.astype(str) + rc.chamber + rc.rollnumber.astype(str)
cast = v[v.cast_code.between(1, 6)].copy(); cast['f'] = (cast.cast_code <= 3).astype(int)
def side(p):
    g = cast[cast.party == p].groupby('rid').f.agg(['mean', 'count']); g = g[(g['count'] >= 5) & ((g['mean'] - .5).abs() > .1)]
    return (g['mean'] > .5).astype(int)
sd, sr = side(100), side(200); j = pd.concat([sd.rename('a'), sr.rename('b')], axis=1, join='inner'); j = j[j.a != j.b]
out = {}; meta = {}
for k in AREAS:
    ok = rc.crs_policy_area.isin(AREAS[k])
    if k in SUBJ: ok |= rc.crs_subjects.apply(lambda s: bool(s) and any(x in s for x in SUBJ[k])) & ~rc.crs_policy_area.isin(OMNI)
    ids = set(rc[ok].rid); jj = j[j.index.isin(ids)]
    c = cast[cast.rid.isin(jj.index)].merge(jj[['a']], left_on='rid', right_index=True); c['w'] = (c.f == c.a).astype(int)
    s = c.groupby('icpsr').w.agg(['mean', 'count']); out[k] = s[s['count'] >= MINV]; meta[k] = {'votes': int(len(jj)), 'filed': len(ids)}
att = v.groupby('icpsr').cast_code.agg(lambda x: x.between(1, 6).mean()); nv = v.groupby('icpsr').size()
ps = {100: sd, 200: sr}; l = cast[cast.party.isin([100, 200])].copy(); l['own'] = l.apply(lambda r: ps[r.party].get(r.rid), axis=1); l = l.dropna(subset=['own'])
loy = (l.f == l.own).groupby(l.icpsr).mean()
last = m.sort_values('congress').groupby('icpsr').tail(1).set_index('icpsr'); sitting = set(m[m.congress == max(CON)].icpsr)
PN = {100: 'Democratic Party', 200: 'Republican Party', 328: 'Independent'}
def nm(b):
    a = b.split(',', 1); first = a[1].split(',')[0].strip().split('(')[0].strip() if len(a) > 1 else ''
    return (first.title() + ' ' + a[0].title()).strip()
res = []
for i, r in last.iterrows():
    if nv.get(i, 0) < 50: continue
    row = {'n': nm(r.bioname), 'p': PN.get(r.party_code, ''), 'g': f"{r.chamber} · {r.state_abbrev}", 'sit': 1 if i in sitting else 0,
           'att': int(round(100 * att[i])), 'loy': int(round(100 * loy[i])) if i in loy.index else None}
    for k in AREAS: row[k] = int(round(100 * out[k]['mean'][i])) if i in out[k].index else None
    res.append(row)
seen = {}
for r in sorted(res, key=lambda r: -r['sit']): seen.setdefault((r['n'], r['g']), r)     # a member who changed party appears once
res = list(seen.values())
res.sort(key=lambda r: (-r['sit'], r['n']))
json.dump({'l': 'Members of Congress', 'srcname': 'Voteview', 'side': 'Democrats', 'other': 'Republicans', 'first': rc.date.min(), 'to': rc.date.max(), 'minv': MINV, 'topics': meta, 'c': {'USA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'].split()[-1] in ('Manchin', 'Fetterman', 'Murkowski', 'Massie', 'Golden', 'Ocasio-Cortez')])
