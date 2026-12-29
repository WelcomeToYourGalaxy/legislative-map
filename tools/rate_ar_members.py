"""Rates members of the Argentine Chamber of Deputies on their own recorded votes (fetch_ar_votes.py).

  python3 -I rate_ar_members.py DIR OUT.json

Votes carry no subject label, so a vote belongs to a subject when its title contains one of the words in KW.
Side A is Union por la Patria and the Left Front together, side B is La Libertad Avanza."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 8
KW = {'env': r'ambient|clim[aá]tic|glaciar|bosques|humedal|energ[ií]as? renovable|contaminaci|residuos|biodiversidad|parques? nacional|manejo del fuego|incendios',
      'eq': r'g[eé]nero|mujer|igualdad|discriminaci|violencia familiar|diversidad|discapacidad|femicid|paridad',
      'immig': r'migra|extranjer|ciudadan[ií]a|refugiad|frontera',
      'lab': r'trabaj|laboral|jubila|previsional|salari|empleo|haberes|movilidad|asignaci|sindical|pensi[oó]n|indemniza|universitari|financiamiento educativo|emergencia pedi[aá]trica'}
rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/v*.json'):
    x = json.load(open(f))
    if not x or not x.get('date'): continue
    vt[x['id']] = topics_of(x['title'], KW); vd[x['id']] = x['date']
    for pid, name, bloc, vote in x['rows']: rs.append((x['id'], pid or name, name, bloc, {'AFIRMATIVO': 'for', 'NEGATIVO': 'against', 'AUSENTE': 'absent'}.get(vote, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); print(v.party.value_counts().head(25).to_dict())
LEFT = [p for p in v.party.unique() if re.search(r'Union Por La Patria|Izquierda|Fuerza Patria', p, re.I)]; RIGHT = [p for p in v.party.unique() if re.search(r'Libertad Avanza', p, re.I)]; print(LEFT, RIGHT)
out, meta, loy = rate(v, vt, {k: LEFT for k in KW}, RIGHT, MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-20]
def nm(s):
    a, _, b = s.partition(','); return (b.strip().title() + ' ' + a.strip().title()).strip()
res = rows([(i, nm(r['name']), r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 40], out, loy, att)
json.dump({'l': 'Members of the Chamber of Deputies', 'srcname': 'Cámara de Diputados vote record', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'The Chamber puts no subject label on a vote, so a vote is filed under a subject when its title contains one of a fixed list of words, and only votes on which the two sides split are counted. The named side is the one taken by most of the Uni\u00f3n por la Patria and Left Front deputies together, and the other the one taken by most of La Libertad Avanza, the party of the government. In this period only workers and welfare has enough such votes for a score; the other three columns are empty. A deputy is shown under the bloc they sat in at their latest vote, and blocs split and merge often.',
           'c': {'ARG': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res))
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:20]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 5})
