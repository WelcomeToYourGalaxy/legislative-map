"""Rates members of the Swedish Riksdag on their own recorded votes, from data.riksdagen.se (voteringlista).

  python3 -I rate_se_members.py DIR OUT.json

DIR holds one CSV per committee report (fetch_se_votes.py). The rule is the one used for the European Parliament:
keep the votes on which most of group A and most of group B took opposite sides, and give each member the share of
their Ja and Nej votes that fell on A's side. Topics follow the committee that prepared the report: environment is
the Committee on Environment and Agriculture (MJU), with the Green Party (MP) as A; workers and welfare is the
Committees on the Labour Market (AU), Social Insurance (SfU) and Health and Welfare (SoU), with the Left Party (V)
as A. B is the Sweden Democrats (SD) in both. Equality and migration have no committee of their own, so no figure."""
import sys, glob, json, pandas as pd
D, OUT = sys.argv[1:3]; MINV = 20
v = pd.concat([pd.read_csv(f, dtype=str) for f in glob.glob(D + '/*.csv')]).drop_duplicates(['votering_id', 'intressent_id'])
v = v[v.avser == 'sakfrågan']; v['com'] = v.beteckning.str.extract(r'^([A-Za-z]+)')[0]
cast = v[v.rost.isin(['Ja', 'Nej'])].copy(); cast['f'] = (cast.rost == 'Ja').astype(int)
def side(p):
    g = cast[cast.parti == p].groupby('votering_id').f.agg(['mean', 'count']); g = g[(g['count'] >= 5) & ((g['mean'] - .5).abs() > .1)]
    return (g['mean'] > .5).astype(int)
sb = side('SD'); out = {}; meta = {}
for k, (A, coms) in {'env': ('MP', ['MJU']), 'lab': ('V', ['AU', 'SfU', 'SoU'])}.items():
    j = pd.concat([side(A).rename('a'), sb.rename('b')], axis=1, join='inner'); j = j[j.a != j.b]
    ids = set(v[v.com.isin(coms)].votering_id); j = j[j.index.isin(ids)]
    c = cast[cast.votering_id.isin(j.index)].merge(j[['a']], left_on='votering_id', right_index=True); c['w'] = (c.f == c.a).astype(int)
    s = c.groupby('intressent_id').w.agg(['mean', 'count']); out[k] = s[s['count'] >= MINV]; meta[k] = {'votes': int(len(j)), 'filed': len(ids)}
att = v.groupby('intressent_id').rost.agg(lambda x: (x != 'Frånvarande').mean()); nv = v.groupby('intressent_id').size()
gm = cast.groupby(['votering_id', 'parti']).f.mean().rename('gm').reset_index(); l = cast[cast.parti != '-'].merge(gm, on=['votering_id', 'parti']); l = l[(l.gm - .5).abs() > 1e-9]
loy = (l.f == (l.gm > .5).astype(int)).groupby(l.intressent_id).mean()
v = v.sort_values('systemdatum'); last = v.groupby('intressent_id').tail(1).set_index('intressent_id')
recent = set(v[v.systemdatum >= v.systemdatum.max()[:7]].intressent_id)      # voted, or was listed absent, in the last month on file
PN = {'S': 'Social Democrats', 'M': 'Moderate Party', 'SD': 'Sweden Democrats', 'C': 'Centre Party', 'V': 'Left Party', 'KD': 'Christian Democrats', 'L': 'Liberals', 'MP': 'Green Party', '-': 'No party'}
res = []
for i, r in last.iterrows():
    if nv[i] < 50: continue
    row = {'n': r.namn, 'p': PN.get(r.parti, r.parti), 'g': r.valkrets if isinstance(r.valkrets, str) else '', 'sit': 1 if i in recent else 0, 'att': int(round(100 * att[i])), 'loy': int(round(100 * loy[i])) if i in loy.index else None, 'eq': None, 'immig': None}
    for k in out: row[k] = int(round(100 * out[k]['mean'][i])) if i in out[k].index else None
    res.append(row)
res.sort(key=lambda r: (-r['sit'], r['n']))
json.dump({'l': 'Members of the Riksdag', 'srcname': 'Sveriges riksdag open data', 'first': v.systemdatum.min()[:10], 'to': v.systemdatum.max()[:10], 'minv': MINV, 'topics': meta,
           'sides': 'Subjects follow the committee that prepared each report, and only votes on which the two named parties split are counted. Environment: reports of the Committee on Environment and Agriculture, the side taken by most of the Green Party. Workers and welfare: reports of the committees on the labour market, social insurance and health and welfare, the side taken by most of the Left Party. The other side in both is the one taken by most of the Sweden Democrats. Equality and migration have no committee of their own in the Riksdag, so no figure is given. Attendance and loyalty are counted on the votes of these four committees only.',
           'c': {'SWE': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Ulf Kristersson', 'Magdalena Andersson', 'Jimmie Åkesson', 'Nooshi Dadgostar', 'Daniel Helldén')])
