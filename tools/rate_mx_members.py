"""Rates members of the Mexican Chamber of Deputies on their own recorded votes (fetch_mx_votes.py).

  python3 -I rate_mx_members.py DIR OUT.json

Votes carry no subject label, so a vote belongs to a subject when its title contains one of the words in KW.
Side A is Morena and the Labour Party (PT) together, side B is the National Action Party (PAN)."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 6
KW = {'env': r'ambient|clim[aá]tic|equilibrio ecol[oó]gico|forestal|vida silvestre|residuos|aguas|biodiversidad|energ[ií]as? (limpia|renovable)|transici[oó]n energ[eé]tica|bienestar animal|cuidado animal',
      'eq': r'g[eé]nero|mujeres|igualdad|discriminaci|violencia vicaria|libre de violencia|paridad|discapacidad|ind[ií]genas|afromexican',
      'immig': r'migra|extranjer|refugiad|asilo',
      'lab': r'trabaj|laboral|salari|pensi[oó]n|seguro social|issste|infonavit|vivienda|bienestar|jornada|aguinaldo|sindica|seguridad social|personas adultas mayores'}
rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/v*.json'):
    x = json.load(open(f))
    if not x['rows'] or not x['date']: continue
    vt[x['id']] = topics_of(x['title'], KW); vd[x['id']] = x['date']
    for pid, name, party, vote in x['rows']: rs.append((x['id'], pid, name, party, {'A favor': 'for', 'En contra': 'against', 'Ausente': 'absent'}.get(vote, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); v.loc[v.party.str.contains('Independiente|Sin Partido', case=False), 'party'] = 'Independent'
print(v.party.value_counts().to_dict(), len(vd))
out, meta, loy = rate(v, vt, {k: ['Movimiento Regeneración Nacional', 'Partido del Trabajo'] for k in KW}, ['Partido Acción Nacional'], MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-10]
PN = {'Movimiento Regeneración Nacional': 'Morena', 'Partido Verde Ecologista de México': 'Green Party (PVEM)', 'Partido Acción Nacional': 'National Action Party (PAN)', 'Partido del Trabajo': 'Labour Party (PT)',
      'Partido Revolucionario Institucional': 'Institutional Revolutionary Party (PRI)', 'Movimiento Ciudadano': 'Citizens\u2019 Movement (MC)'}
def nm(s):                                    # the record gives surnames first; keep that order, it is how Mexican lists are read
    return ' '.join(s.split())
res = rows([(i, nm(r['name']), PN.get(r.party, r.party), r.date >= cut) for i, r in last.iterrows() if n[i] >= 30], out, loy, att)
json.dump({'l': 'Members of the Chamber of Deputies', 'srcname': 'Cámara de Diputados vote record', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'The Chamber puts no subject label on a vote, so a vote is filed under a subject when its title contains one of a fixed list of words, and only votes on which the two sides split are counted. The named side is the one taken by most of the Morena and Labour Party deputies together, and the other the one taken by most of the National Action Party. Morena leads the governing coalition, whose parties mostly vote together, so its partners score close to it. In this legislature only workers and welfare has enough such votes for a score; the other three columns are empty. Names are given surname first, as the Chamber lists them.',
           'c': {'MEX': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res))
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:20]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 5})
