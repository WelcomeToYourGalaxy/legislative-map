"""Rates members of the German Bundestag on their own roll-call votes (abgeordnetenwatch.de data, fetch_de_votes.py).

  python3 -I rate_de_members.py DIR OUT.json

Same rule as for the European Parliament. Topics are the ones abgeordnetenwatch.de files each vote under. Group A is
the Greens for environment, equality and migration, and Die Linke for workers and welfare; group B is the AfD."""
import sys, json, re, pandas as pd
D, OUT = sys.argv[1:3]; MINV = 8
TOP = {'env': ([9, 2900, 48, 20, 50], 'GRUENE'), 'eq': ([35, 16, 43], 'GRUENE'), 'immig': ([25], 'GRUENE'), 'lab': ([2, 14], 'LINKE')}
polls = json.load(open(D + '/polls.json')); rows = []
def frac(s):
    s = re.sub(r'\s*\(.*$', '', s.replace('\u00ad', '')); u = s.upper()
    return ('GRUENE', 'Greens') if 'GRÜNEN' in u else ('LINKE', 'Die Linke') if 'LINKE' in u else ('AFD', 'AfD') if 'AFD' in u else ('SPD', 'SPD') if u == 'SPD' else ('CDU', 'CDU/CSU') if 'CDU' in u else ('FDP', 'FDP') if u == 'FDP' else ('BSW', 'BSW') if 'BSW' in u else ('NONE', 'Non-attached')
for p in polls:
    for mid, lab, vote, fr in json.load(open(f"{D}/v{p['id']}.json")):
        k, n = frac(fr); rows.append((p['id'], p['period'], re.sub(r'\s*\(.*$', '', lab), vote, k, n))
v = pd.DataFrame(rows, columns=['poll', 'period', 'name', 'vote', 'fk', 'fn'])
cast = v[v.vote.isin(['yes', 'no'])].copy(); cast['f'] = (cast.vote == 'yes').astype(int)
def side(k):
    g = cast[cast.fk == k].groupby('poll').f.agg(['mean', 'count']); g = g[(g['count'] >= 5) & ((g['mean'] - .5).abs() > .1)]
    return (g['mean'] > .5).astype(int)
sb = side('AFD'); out = {}; meta = {}
for k, (tids, A) in TOP.items():
    ids = {p['id'] for p in polls if set(p['topics']) & set(tids)}
    j = pd.concat([side(A).rename('a'), sb.rename('b')], axis=1, join='inner'); j = j[(j.a != j.b) & j.index.isin(ids)]
    c = cast[cast.poll.isin(j.index)].merge(j[['a']], left_on='poll', right_index=True); c['w'] = (c.f == c.a).astype(int)
    s = c.groupby('name').w.agg(['mean', 'count']); out[k] = s[s['count'] >= MINV]; meta[k] = {'votes': int(len(j)), 'filed': len(ids)}
att = v.groupby('name').vote.agg(lambda x: (x != 'no_show').mean()); nv = v.groupby('name').size()
gm = cast.groupby(['poll', 'fk']).f.mean().rename('gm').reset_index(); l = cast[cast.fk != 'NONE'].merge(gm, on=['poll', 'fk']); l = l[(l.gm - .5).abs() > 1e-9]
loy = (l.f == (l.gm > .5).astype(int)).groupby(l.name).mean()
last = v.sort_values('poll').groupby('name').tail(1).set_index('name'); lastpolls = [p['id'] for p in sorted((p for p in polls if p['date']), key=lambda p: p['date'])[-5:]]; cur = set(v[v.poll.isin(lastpolls)].name)   # listed in the five latest votes
res = []
for n, r in last.iterrows():
    if nv[n] < 20: continue
    row = {'n': n, 'p': r.fn, 'g': '', 'sit': 1 if n in cur else 0, 'att': int(round(100 * att[n])), 'loy': int(round(100 * loy[n])) if n in loy.index else None}
    for k in TOP: row[k] = int(round(100 * out[k]['mean'][n])) if n in out[k].index else None
    res.append(row)
res.sort(key=lambda r: (-r['sit'], r['n'])); ds = sorted(p['date'] for p in polls if p['date'])
json.dump({'l': 'Members of the Bundestag', 'srcname': 'abgeordnetenwatch.de', 'first': ds[0], 'to': ds[-1], 'minv': MINV, 'topics': meta,
           'sides': 'Only recorded (roll-call) votes are counted, and of those only the ones on which the two named groups split. Subjects are those abgeordnetenwatch.de files each vote under. Environment, equality and migration: the side taken by most of the Greens. The other side is the one taken by most of the AfD. Workers and welfare would use the side of Die Linke, but too few recorded votes split that way for a figure. The Bundestag records individual votes on a small share of its decisions, so the counts are small.',
           'c': {'DEU': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Friedrich Merz', 'Alice Weidel', 'Heidi Reichinnek', 'Robert Habeck', 'Lars Klingbeil')])
