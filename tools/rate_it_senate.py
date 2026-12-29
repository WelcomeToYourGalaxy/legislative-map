"""Rates members of the Italian Senate on their own recorded votes (fetch_it_senate.py).

  python3 -I rate_it_senate.py DIR OUT.json

A vote belongs to a subject when the titles of the bills it concerns contain one of the words in KW.
Side A is the Democratic Party and the Five Star Movement, side B Brothers of Italy."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 10
KW = {'env': r'clima|ambient|inquinament|energi|rinnovabil|emission|biodiversit|rifiuti|idric|siccit|nuclear|caccia|fauna|suolo|ecologic',
      'eq': r'parit|discriminaz|donne|genere|violenza sessuale|femminicid|disabilit|omotransfob|antisemit|razzis',
      'immig': r'immigra|migra|asilo|stranier|cittadinanza|rimpatri|flussi|protezione internazionale|frontier',
      'lab': r'lavor|salario|previden|pension|disoccupaz|reddito|povert|assegno|sociale|sicurezza sul lavoro|abitativ|famigli'}
sit = json.load(open(D + '/sittings.json')); sen = json.load(open(D + '/senators.json')); grp = json.load(open(D + '/groups.json'))
def gname(g):
    x = grp.get(g, {}); return x.get('label') or x.get('denominazione') or x.get('titolo') or next(iter(x.values()), g.rsplit('/', 1)[1])
def party(m, date):
    ps = sen.get(m, ['', []])[1]; hit = [g for g, i, e in ps if i <= date and (not e or date <= e)]
    return gname(hit[-1]) if hit else (gname(ps[-1][0]) if ps else '')
rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/s_*.json'):
    date = sit['http://dati.senato.it/sedutaassemblea/' + re.search(r's_(\d+)', f).group(1)]; x = json.load(open(f))
    for v, (lab, titles) in x['votes'].items(): vt[v] = topics_of(' '.join(titles), KW); vd[v] = date
    for v, k, m in x['rows']: rs.append((v, m, party(m, date), {'favorevole': 'for', 'contrario': 'against'}.get(k, 'other'), date, k != 'inCongedoMissione'))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date', 'here']).drop_duplicates(['vid', 'pid'])
print(v.party.value_counts().to_dict()); P = sorted(v.party.unique())
A = [p for p in P if re.search(r'Partito Democratico|MoVimento 5 Stelle|Movimento 5 Stelle', p)]; B = [p for p in P if "Fratelli d'Italia" in p]; print(A, B)
out, meta, loy = rate(v, vt, {k: A for k in KW}, B, MINV)
dates = pd.Series(vd).sort_values(); g = v[v.here].groupby('pid').date.agg(['count']); span = v.groupby('pid').date.agg(['min', 'max'])
att = pd.Series({i: g['count'].get(i, 0) / max(1, ((dates >= r['min']) & (dates <= r['max'])).sum()) for i, r in span.iterrows()}).clip(upper=1)
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(dates.unique())[-15]; n = v.groupby('pid').size()
res = rows([(i, sen[i][0] if i in sen else i, r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 30 and i in sen], out, loy, att)
json.dump({'l': 'Members of the Senate', 'srcname': 'Senato della Repubblica open data', 'first': dates.min(), 'to': dates.max(), 'minv': MINV, 'topics': meta,
           'sides': 'The Senate puts no subject label on a vote, so a vote is filed under a subject when the title of the bill it concerns contains one of a fixed list of words, and only votes on which the two sides split are counted. The named side is the one taken by most of the Democratic Party and Five Star Movement groups, and the other the one taken by most of the Brothers of Italy group. The same government has sat for the whole period, so the split is also one of opposition against government. Presence is the share of votes, between a senator\u2019s first and last recorded vote, at which they were in the chamber; senators on official leave or mission count as away.',
           'c': {'ITA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); import collections
for k in KW:
    t = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: t[r['p']].append(r[k])
    print(k, {a[:30]: (round(sum(b) / len(b)), len(b)) for a, b in sorted(t.items())})
print([r for r in res if re.search(r'Renzi|Salvini|La Russa|Boccia|Calenda|Segre|Patuanelli', r['n'])])
