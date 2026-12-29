"""Rates members of the Italian Senate on their own recorded votes (fetch_it_senate.py).

  python3 -I rate_it_senate.py DIR OUT.json

A vote belongs to a subject when the titles of the bills it concerns contain one of the words in KW.
The subject scores are computed (side A the Democratic Party and the Five Star Movement, side B Brothers of Italy)
but not published: see the note in the code."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 10
KW = {'env': r'clima|ambient|inquinament|energi|rinnovabil|emission|biodiversit|rifiuti|idric|siccit|nuclear|caccia|fauna|suolo|ecologic',
      'eq': r'parit|discriminaz|donne|genere|violenza sessuale|femminicid|disabilit|omotransfob|antisemit|razzis',
      'immig': r'immigra|migra|asilo|stranier|cittadinanza|rimpatri|flussi|protezione internazionale|frontier',
      'lab': r'lavor|salario|previden|pension|disoccupaz|reddito|povert|assegno|sociale|sicurezza sul lavoro|abitativ|famigli'}
sit = json.load(open(D + '/sittings.json')); sen = json.load(open(D + '/senators.json')); grp = json.load(open(D + '/groups.json'))
EN = {'85': 'Brothers of Italy', '49': 'Democratic Party', '33': 'Lega', '71': 'Five Star Movement', '56': 'Forza Italia', '91': 'Italia Viva', '69': 'For the Autonomies', '9': 'Mixed group', '92': 'Civici d\u2019Italia - Noi Moderati'}
def gname(g):
    k = g.rsplit('/', 1)[1]; return EN.get(k) or grp.get(g, {}).get('titolo') or k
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
A = ['Democratic Party', 'Five Star Movement']; B = ['Brothers of Italy']
out, meta, loy = rate(v, vt, {k: A for k in KW}, B, MINV)
# The same government sat for the whole period and every split found is opposition against government: centrist
# opposition senators came out at 90 to 99 on every subject, level with the left. A subject score would only repeat
# which side of the house a senator sits on, so the subject scores are left out and only loyalty and presence are published.
out = {k: out[k].iloc[0:0] for k in out}
dates = pd.Series(vd).sort_values(); g = v[v.here].groupby('pid').date.agg(['count']); span = v.groupby('pid').date.agg(['min', 'max'])
att = pd.Series({i: g['count'].get(i, 0) / max(1, ((dates >= r['min']) & (dates <= r['max'])).sum()) for i, r in span.iterrows()}).clip(upper=1)
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(dates.unique())[-15]; n = v.groupby('pid').size()
res = rows([(i, sen[i][0] if i in sen else i, r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 30 and i in sen], out, loy, att)
json.dump({'l': 'Members of the Senate', 'srcname': 'Senato della Repubblica open data', 'first': dates.min(), 'to': dates.max(), 'minv': MINV, 'topics': meta,
           'sides': 'No subject scores are given for the Senate. The same government has sat for the whole period, and on every subject the votes split the same way, government against opposition, so a score by subject would only repeat which side of the house a senator sits on and would not tell a centrist from a senator of the left. What is shown is how often each senator voted with most of their own group, and presence: the share of votes, between a senator\u2019s first and last recorded vote, at which they were in the chamber. Senators on official leave or mission count as away, which is why ministers who are senators show very low presence. Members of the Mixed group have no group line, so no loyalty figure.',
           'c': {'ITA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); import collections
for k in KW:
    t = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: t[r['p']].append(r[k])
    print(k, {a[:30]: (round(sum(b) / len(b)), len(b)) for a, b in sorted(t.items())})
print([r for r in res if re.search(r'Renzi|Salvini|La Russa|Boccia|Calenda|Segre|Patuanelli', r['n'])])
