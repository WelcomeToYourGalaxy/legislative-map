"""Rates members of the Chilean Chamber of Deputies on their own recorded votes (fetch_cl_votes.py).

  python3 -I rate_cl_members.py DIR OUT.json

A vote on a bill carries the bill's number, which ends in the code of the committee the bill was sent to. That code
gives the subject: 12 environment, 13 labour and social security, 34 women and gender equality. There is no committee
for migration alone. Side A is the Communist Party and the Frente Amplio together, side B the Republican Party."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]; MINV = 10; COM = {'12': 'env', '13': 'lab', '34': 'eq'}
dep = json.load(open(D + '/deputies.json'))
def party(i, date):
    ms = dep.get(i, ['', []])[1]; hit = [p for p, s, e in ms if s <= date and (not e or date <= e)]
    return hit[-1] if hit else (ms[-1][0] if ms else '')
rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/v/*.json'):
    x = json.load(open(f)); m = re.search(r'Bolet[ií]n N° ?\d+-(\d+)', x['title']); vt[x['id']] = {COM[m.group(1)]} if m and m.group(1) in COM else set(); vd[x['id']] = x['date']
    for i, name, code in x['rows']: rs.append((x['id'], i, party(i, x['date']), {'1': 'for', '0': 'against', '2': 'other', '3': 'excused'}.get(code, 'absent'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); v = v[v.vote != 'excused']; v.loc[v.party.isin(['Independientes', '']), 'party'] = 'Independent'; print(v.party.value_counts().to_dict())
LEFT = [p for p in v.party.unique() if re.search(r'Comunista|Frente Amplio|Convergencia Social|Revolución Democrática|Comunes', p)]; RIGHT = [p for p in v.party.unique() if re.search(r'Republicano', p)]; print(LEFT, RIGHT)
out, meta, loy = rate(v, vt, {k: LEFT for k in ('env', 'eq', 'immig', 'lab')}, RIGHT, MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-40]
tc = lambda s: ' '.join(w.capitalize() for w in s.split())
res = rows([(i, tc(dep[i][0]), r.party or 'Independent', r.date >= cut) for i, r in last.iterrows() if i in dep and n[i] >= 100], out, loy, att)
json.dump({'l': 'Members of the Chamber of Deputies', 'srcname': 'Cámara de Diputadas y Diputados open data', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'A vote on a bill belongs to a subject through the committee the bill was sent to: environment; labour and social security (shown under workers and welfare); women and gender equality (shown under equality). No committee handles migration alone, so that column is empty. Too few equality votes split the two sides for a score there yet. Only votes on which the two sides split are counted. The named side is the one taken by most of the Communist Party and Frente Amplio deputies together, and the other the one taken by most of the Republican Party. Presence is the share of votes in which the deputy voted or abstained, leaving out excused absences.',
           'c': {'CHL': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res))
import collections
for k in ['env', 'eq', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:22]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 3})
