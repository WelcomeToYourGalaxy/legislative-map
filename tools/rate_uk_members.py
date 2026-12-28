"""Rates members of the United Kingdom House of Commons on their own recorded votes.

  python3 -I rate_uk_members.py DIR OFFICIALS_GBR.json OUT.json

DIR holds divisions.parquet, votes.parquet, policies.json and people.json (people/all.json) from
votes.theyworkforyou.com/data (mySociety, TheyWorkForYou Votes). Here the direction of each vote is not worked out
from two opposing groups, as for the European Parliament and the United States Congress: mySociety's editors have
filed divisions under policies and marked whether an Aye agrees with the policy. A member's score on a topic is the
share of their Aye and No votes, on the divisions of the topic's policies since SINCE, that went the way of the
topic, 0 to 100. Fewer than MINV such votes: no score. Party is read from the officials file by name."""
import sys, json, re, unicodedata, pandas as pd
D, OFF, OUT = sys.argv[1:4]; SINCE = '2015-05-07'; MINV = 10
TOPICS = {  # policy id: +1 if agreeing with the policy is the topic's direction, -1 if the policy runs the other way
    'env': {1030: 1, 6704: 1, 6766: 1, 6928: 1, 6888: 1, 6887: 1, 20014: 1},
    'eq': {6703: 1, 826: 1, 6686: 1},
    'immig': {1087: -1, 6734: -1},            # "a stricter asylum system", "stronger laws and enforcement of immigration rules"
    'lab': {6674: 1, 6673: 1, 20008: 1, 6670: -1},   # 6670 is "a reduction in spending on welfare benefits"
}
P = {p['id']: p for p in json.load(open(f'{D}/policies.json'))}
div = pd.read_parquet(f'{D}/divisions.parquet'); div = div[(div.chamber_slug == 'commons') & (div.date.astype(str) >= SINCE)]
v = pd.read_parquet(f'{D}/votes.parquet'); v = v[v.division_id.isin(div.id)]
cast = v[v.effective_vote.isin(['aye', 'no'])].copy(); cast['f'] = (cast.effective_vote == 'aye').astype(int)
out = {}; meta = {}
for k, pol in TOPICS.items():
    want = {}
    for pid, sgn in pol.items():
        for l in P[pid]['division_links']:
            if l['alignment'] == 'neutral' or l['decision']['date'] < SINCE or l['decision']['chamber_slug'] != 'commons': continue
            want[l['decision']['id']] = 1 if (l['alignment'] == 'agree') == (sgn > 0) else 0
    c = cast[cast.division_id.isin(want)].copy(); c['w'] = (c.f == c.division_id.map(want)).astype(int)
    s = c.groupby('person_id').w.agg(['mean', 'count']); out[k] = s[s['count'] >= MINV]
    meta[k] = {'votes': len(want), 'policies': [P[i]['name'] for i in pol]}
att = v.groupby('person_id').effective_vote.agg(lambda x: (x != 'absent').mean()); nv = v.groupby('person_id').size()
l = cast.dropna(subset=['diff_from_party_average']); loy = (l.diff_from_party_average.abs() < 0.5).groupby(l.person_id).mean()
lastdiv = div.sort_values(['date', 'division_number']).id.iloc[-1]; sitting = set(v[v.division_id == lastdiv].person_id)
names = {p['id']: p['name'] for p in json.load(open(f'{D}/people.json'))}
def key(s): return ' '.join(sorted(w for w in re.sub(r'[^a-z ]', ' ', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c))).split() if len(w) > 1))
o = json.load(open(OFF)); party = {}
for p in o['cur']:
    for m in p['m']:
        if m[1] >= 0: party[key(m[0])] = o['parties'][m[1]]['n']
for p in o['past']:
    for m in p['m']:
        if m[1]: party.setdefault(key(m[0]), m[1])
res = []
for i in nv.index:
    if nv[i] < 50 or i not in names: continue
    row = {'n': names[i], 'p': party.get(key(names[i]), ''), 'g': '', 'sit': 1 if i in sitting else 0, 'att': int(round(100 * att[i])), 'loy': int(round(100 * loy[i])) if i in loy.index else None}
    for k in TOPICS: row[k] = int(round(100 * out[k]['mean'][i])) if i in out[k].index else None
    res.append(row)
res.sort(key=lambda r: (-r['sit'], r['n']))
json.dump({'l': 'Members of the House of Commons', 'srcname': 'TheyWorkForYou Votes', 'first': SINCE, 'to': str(div.date.max())[:10], 'minv': MINV, 'topics': meta,
           'sides': 'The direction of each vote was marked by the editors of TheyWorkForYou, who file votes under policies. Environment: for measures against climate change, for low-carbon power, cleaner air and water, and biodiversity. Equality: for equality and human rights law and LGBT+ rights. Migration: against a stricter asylum system and against tougher immigration enforcement, so a high figure means more open. Workers and welfare: for higher benefits and employment rights, against cuts to welfare spending.',
           'c': {'GBR': res}}, open(OUT, 'w'), ensure_ascii=False)
print({k: m['votes'] for k, m in meta.items()}, len(res), sum(r['sit'] for r in res), sum(1 for r in res if r['p']))
print([r for r in res if r['n'] in ('Keir Starmer', 'Kemi Badenoch', 'Nigel Farage', 'Caroline Lucas', 'Jeremy Corbyn', 'Ed Davey')])
