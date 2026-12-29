"""Rates members of the French Senate on their recorded votes in public ballots (fetch_fr_senate.py).

  python3 -I rate_fr_senate.py DIR OUT.json

A ballot belongs to a subject when its title contains one of the words in KW. Side A is the Socialist, Ecologist and
Communist groups, side B the Republicans group. In a Senate public ballot a group's delegate may cast the votes of all
its members, so most senators vote as their group does and presence cannot be read from the record."""
import sys, json, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 10
KW = {'env': r'climat|environnement|écologi|biodiversit|pollution|énergie|énergétique|carbone|pesticide|artificialisation|eau |forêt|nucléaire|renouvelable|déchets',
      'eq': r'égalité|discriminat|femmes|parité|racis|antisémit|handicap|violences sexuelles|violences intrafamiliales|genre',
      'immig': r'immigration|asile|étranger|nationalité|rétention|séjour|frontière|migra',
      'lab': r'travail|sécurité sociale|retraite|chômage|salari|salaire|emploi|logement|pauvreté|minima sociaux|allocation|solidarité|apprentissage'}
GN = {'Les Républicains': 'The Republicans', 'SER': 'Socialist, Ecologist and Republican', 'UC': 'Centrist Union', 'UCI': 'Centrist Union', 'RDPI': 'RDPI (Renaissance)', 'CRCE-K': 'Communist, Republican, Citizen and Ecologist',
      'Les Indépendants': 'The Independents', 'GEST': 'Ecologist', 'RDSE': 'RDSE', 'NI': 'NI'}
MO = {m: i + 1 for i, m in enumerate('janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split())}
def iso(day):
    a = day.split(); return '%s-%02d-%02d' % (a[2], MO.get(a[1], 1), int(a[0])) if len(a) == 3 else ''
sc = sorted(json.load(open(D + '/scrutins.json')), key=lambda x: (x['session'], x['n']))
sen = {s['Matricule']: s for s in json.load(open(D + '/senators.json'))['results']}
rs = []; vt = {}
for x in sc:
    vt[x['id']] = topics_of(x['title'], KW)
    for m, vote in x['votes'].items(): rs.append((x['id'], m, (sen.get(m) or {}).get('Groupe_politique') or '', {'p': 'for', 'c': 'against'}.get(vote, 'other'), x['session'] * 1000 + x['n']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid'])
print(v.party.value_counts().to_dict())
out, meta, loy = rate(v, vt, {k: ['SER', 'GEST', 'CRCE-K'] for k in KW}, ['Les Républicains'], MINV)
n = v.groupby('pid').size(); days = [iso(x['day']) for x in sc if x['day']]
res = rows([(i, sen[i]['Prenom_usuel'] + ' ' + sen[i]['Nom_usuel'], GN.get(sen[i]['Groupe_politique'], sen[i]['Groupe_politique'] or ''), sen[i]['Etat'] == 'ACTIF') for i in n.index if i in sen and n[i] >= 30], out, loy, None)
g = {sen[i]['Prenom_usuel'] + ' ' + sen[i]['Nom_usuel']: sen[i].get('Circonscription') or '' for i in n.index if i in sen}
for r in res: r['g'] = g.get(r['n'], '')
json.dump({'l': 'Members of the Senate', 'srcname': 'S\u00e9nat open data', 'first': min(days), 'to': max(days), 'minv': MINV, 'topics': meta,
           'sides': 'The Senate puts no subject label on a public ballot, so a ballot is filed under a subject when its title contains one of a fixed list of words, and only ballots on which the two sides split are counted. The named side is the one taken by most of the Socialist, Ecologist and Communist groups, and the other the one taken by most of the Republicans group. In a Senate public ballot a group\u2019s delegate may cast the votes of all its members, so senators of one group score close together, loyalty is high by design, and presence cannot be read from the record. A senator\u2019s group is the one they sit in now, or sat in last.',
           'c': {'FRA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); import collections
for k in KW:
    t = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: t[r['p']].append(r[k])
    print(k, {a: (round(sum(b) / len(b)), len(b)) for a, b in sorted(t.items())})
print([r for r in res if r['n'] in ('Gérard Larcher', 'Bruno Retailleau', 'Patrick Kanner', 'Yannick Jadot', 'Hervé Marseille')])
