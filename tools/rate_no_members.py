"""Rates members of the Norwegian Storting on their own recorded votes (data.stortinget.no, fetch_no_votes.py).

  python3 -I rate_no_members.py DIR OUT.json

Same rule as for the European Parliament. A case belongs to a topic by its committee or by the subjects the Storting
files it under. Side A is the Socialist Left and the Greens together for environment, equality and migration, and
the Socialist Left and Red together for workers and welfare; side B is the Progress Party.
Attendance is not reported: the export does not tell an excused or paired member from an absent one."""
import sys, json, glob, os, pandas as pd
D, OUT = sys.argv[1:3]; MINV = 15
cases = json.load(open(D + '/cases.json')); rows = []; vt = {}
for sid, c in cases.items():
    f = f'{D}/s{sid}.json'
    if not os.path.exists(f): continue
    for v in json.load(open(f)):
        vt[v['id']] = (c['t'], v['date'])
        for pid, name, party, vote in v['rows']: rows.append((v['id'], pid, name, party, vote))
v = pd.DataFrame(rows, columns=['vid', 'pid', 'name', 'party', 'vote']).drop_duplicates(['vid', 'pid'])
v['vote'] = v.vote.map({1: 'ikke_tilstede', 2: 'for', 3: 'mot'}).fillna(v.vote.astype(str))     # the export gives codes
cast = v[v.vote.isin(['for', 'mot'])].copy(); cast['f'] = (cast.vote == 'for').astype(int)
def side(ps):
    g = cast[cast.party.isin(ps)].groupby('vid').f.agg(['mean', 'count']); g = g[(g['count'] >= 5) & ((g['mean'] - .5).abs() > .1)]
    return (g['mean'] > .5).astype(int)
sb = side(['FrP']); out = {}; meta = {}
for k, A in {'env': ['SV', 'MDG'], 'eq': ['SV', 'MDG'], 'immig': ['SV', 'MDG'], 'lab': ['SV', 'R']}.items():
    ids = {i for i, (t, d) in vt.items() if k in t}
    j = pd.concat([side(A).rename('a'), sb.rename('b')], axis=1, join='inner'); j = j[(j.a != j.b) & j.index.isin(ids)]
    c = cast[cast.vid.isin(j.index)].merge(j[['a']], left_on='vid', right_index=True); c['w'] = (c.f == c.a).astype(int)
    s = c.groupby('pid').w.agg(['mean', 'count']); out[k] = s[s['count'] >= MINV]; meta[k] = {'votes': int(len(j)), 'filed': len(ids)}
att = v.groupby('pid').vote.agg(lambda x: (x != 'ikke_tilstede').mean()); nv = v.groupby('pid').size()
gm = cast.groupby(['vid', 'party']).f.mean().rename('gm').reset_index(); l = cast.merge(gm, on=['vid', 'party']); l = l[(l.gm - .5).abs() > 1e-9]
loy = (l.f == (l.gm > .5).astype(int)).groupby(l.pid).mean()
def ms(d): return int(d[6:19]) if d else 0
v['ms'] = v.vid.map(lambda i: ms(vt[i][1])); last = v.sort_values('ms').groupby('pid').tail(1).set_index('pid')
recent = set(v[v.ms >= v.ms.max() - 45 * 86400000].pid)       # listed in a vote in the last 45 days on file
PN = {'A': 'Labour Party', 'H': 'Conservative Party', 'FrP': 'Progress Party', 'Sp': 'Centre Party', 'SV': 'Socialist Left', 'R': 'Red Party', 'V': 'Liberal Party', 'KrF': 'Christian Democrats', 'MDG': 'Green Party', 'PF': 'Patient Focus', 'Uav': 'Independent'}
res = []
for i, r in last.iterrows():
    if nv[i] < 50: continue
    row = {'n': r['name'], 'p': PN.get(r.party, r.party), 'g': '', 'sit': 1 if i in recent else 0, 'att': None, 'loy': int(round(100 * loy[i])) if i in loy.index else None}
    for k in out: row[k] = int(round(100 * out[k]['mean'][i])) if i in out[k].index else None
    res.append(row)
res.sort(key=lambda r: (-r['sit'], r['n']))
import datetime; dd = lambda m: datetime.datetime.fromtimestamp(m / 1000, datetime.UTC).strftime('%Y-%m-%d')
json.dump({'l': 'Members of the Storting', 'srcname': 'Stortinget open data', 'first': dd(v.ms[v.ms > 0].min()), 'to': dd(v.ms.max()), 'minv': MINV, 'topics': meta,
           'sides': 'A case belongs to a subject by its committee or by the subjects the Storting files it under, and only votes on which the two sides split are counted. Environment, equality and migration: the side taken by most of the Socialist Left and Green members. Workers and welfare: the side taken by most of the Socialist Left and Red members. The other side in each case is the one taken by most of the Progress Party. Loyalty is counted on the votes in these subjects only. Attendance is not shown, because the Storting\u2019s record does not tell an excused or paired member from an absent one. Substitutes who sat briefly are left out.',
           'c': {'NOR': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Sylvi Listhaug', 'Jonas Gahr Støre', 'Kirsti Bergstø', 'Erna Solberg', 'Lan Marie Nguyen Berg')])
