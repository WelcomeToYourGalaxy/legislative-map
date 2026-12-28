"""Rates members of Dáil Éireann on their own recorded votes (fetch_ie_votes.py).

  python3 -I rate_ie_members.py DIR OUT.json

Divisions carry no subject label, so a division belongs to a subject when the title of its debate contains one of the
words in KW. The subject scores are computed (side A the Social Democrats, Labour and People Before Profit-Solidarity, side B
Fine Gael) but not published: see the note in the code."""
import sys, json, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 8
KW = {'env': r'climate|environment|emission|biodiversity|nature|fossil|carbon|data centre|pollut|forestry|water|waste|circular economy|energy',
      'eq': r'equality|gender|women|discriminat|hate|maternity|disabilit|domestic violence|gender-based',
      'immig': r'immigra|international protection|asylum|migra|citizenship|refugee|deport|naturalisation',
      'lab': r'worker|employment|wage|pension|social welfare|social protection|sick leave|carer|childcare|cost of living|tenanc|rent|housing|homeless|poverty'}
divs = json.load(open(D + '/divisions.json')); mem = json.load(open(D + '/members.json'))
def party(code, date):
    ps = mem.get(code, {}).get('parties', []); hit = [p for p, s, e in ps if s <= date and (not e or date <= e)]
    return hit[-1] if hit else (ps[-1][0] if ps else '')
rs = []; vt = {}; vd = {}
for x in divs:
    vt[x['id']] = topics_of(x['debate'], KW); vd[x['id']] = x['date']
    for k, val in (('ta', 'for'), ('nil', 'against'), ('staon', 'other')):
        for c in x[k]: rs.append((x['id'], c, party(c, x['date']), val, x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid'])
LEFT = ['Social Democrats', 'Labour Party', 'The Labour Party', 'People Before Profit-Solidarity', 'Solidarity - People Before Profit', 'People Before Profit Solidarity']
print(v.party.value_counts().to_dict())
out, meta, loy = rate(v, vt, {k: LEFT for k in KW}, ['Fine Gael'], MINV)
# Nearly every Dáil division sets the government against the opposition, so a subject score here would only repeat
# which of the two a deputy sits with (an opposition deputy of the right scores as high as one of the left).
# The subject scores are therefore left out, and only loyalty and presence are published.
out = {k: out[k].iloc[0:0] for k in out}
dates = pd.Series(vd).sort_values(); g = v.groupby('pid').date.agg(['min', 'max', 'count'])
att = pd.Series({i: r['count'] / max(1, ((dates >= r['min']) & (dates <= r['max'])).sum()) for i, r in g.iterrows()})
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid')
sitting = lambda c: any(e is None for h, s, e in mem.get(c, {}).get('sits', []))
res = rows([(i, mem[i]['name'], r.party or 'Independent', sitting(i)) for i, r in last.iterrows() if i in mem and g['count'][i] >= 30], out, loy, att)
json.dump({'l': 'Members of Dáil Éireann', 'srcname': 'Houses of the Oireachtas open data', 'first': dates.min(), 'to': dates.max(), 'minv': MINV, 'topics': meta,
           'sides': 'No subject scores are given for the D\u00e1il. Nearly every division there sets the government against the opposition, so a score by subject would only repeat which of the two a deputy sits with, and would not tell a deputy of the left from one of the right. What is shown is how often each deputy voted with most of their own party, and presence: the share of divisions, between a deputy\u2019s first and last recorded vote, in which they voted. Independents have no party line, so no loyalty figure.',
           'c': {'IRL': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Micheál Martin', 'Mary Lou McDonald', 'Holly Cairns', 'Simon Harris', 'Peadar Tóibín', 'Michael Healy-Rae')])
