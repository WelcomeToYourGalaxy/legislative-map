"""Rates members of the French National Assembly on their own recorded votes.

  python3 -I rate_fr_members.py SCRUTINS.zip AMO.zip OUT.json

SCRUTINS.zip: data.assemblee-nationale.fr/static/openData/repository/17/loi/scrutins/Scrutins.json.zip
AMO.zip: .../17/amo/deputes_actifs_mandats_actifs_organes/AMO10_deputes_actifs_mandats_actifs_organes.json.zip
Both are read in place, not unpacked. Votes carry no subject label, so a vote belongs to a subject when its title
contains one of the words in KW. Side A is La France insoumise and the Ecologist group together, side B is the
Rassemblement National. Presence is not published: most votes are taken with a small part of the house present."""
import sys, json, os, zipfile, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
SZ, AZ, OUT = sys.argv[1:4]; MINV = 15
KW = {'env': r'climat|environnement|énergies? renouvelable|biodiversité|pesticide|écologi|pollution|glyphosate|néonicotinoïde|artificialisation|transition énergétique|carbone|déchets|protection de la nature|eau potable|polluants',
      'eq': r'égalité|femmes|discriminat|violences sexuelles|violences conjugales|sexiste|lgbt|homophob|handicap|parité|racisme|antisémitisme|consentement',
      'immig': r'immigration|asile|étrangers|nationalité|titre de séjour|droit du sol|rétention administrative|frontière|aide médicale de l.état|reconduite|éloignement',
      'lab': r'travail|retraite|salaire|salarié|chômage|sécurité sociale|emploi|rsa|revenu de solidarité|smic|pouvoir d.achat|allocation|minima sociaux|logement social|apprentissage|syndica'}
az = zipfile.ZipFile(AZ); org = {}; name = {}
for n in az.namelist():
    if '/organe/' in n: o = json.loads(az.read(n))['organe']; org[o['uid']] = (o.get('libelleAbrege') or o.get('libelle') or '', o.get('libelle') or '')
    elif '/acteur/' in n: a = json.loads(az.read(n))['acteur']; i = a['etatCivil']['ident']; name[a['uid']['#text']] = i['prenom'] + ' ' + i['nom']
L = lambda x: [] if x is None else (x if isinstance(x, list) else [x])
sz = zipfile.ZipFile(SZ); rs = []; vt = {}; vd = {}
for n in sz.namelist():
    if not n.endswith('.json'): continue
    s = json.loads(sz.read(n))['scrutin']; vid = s['uid']; vt[vid] = topics_of(s.get('titre') or '', KW); vd[vid] = s['dateScrutin']
    for g in L(s['ventilationVotes']['organe']['groupes']['groupe']):
        dn = (g['vote'].get('decompteNominatif') or {}); gn = org.get(g['organeRef'], (g['organeRef'], ''))[0]
        for k, val in (('pours', 'for'), ('contres', 'against'), ('abstentions', 'other')):
            for x in L((dn.get(k) or {}).get('votant')): rs.append((vid, x['acteurRef'], gn, val, s['dateScrutin']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); print(v.party.value_counts().to_dict())
out, meta, loy = rate(v, vt, {k: ['LFI-NFP', 'EcoS'] for k in KW}, ['RN'], MINV)
n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid')
full = {a: b for a, b in org.values()}
res = rows([(i, name.get(i, i), full.get(r.party, r.party), i in name) for i, r in last.iterrows() if n[i] >= 50 and i in name], out, loy, None)
json.dump({'l': 'Members of the National Assembly', 'srcname': 'Assemblée nationale open data', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'The Assembly puts no subject label on a vote, so a vote is filed under a subject when its title contains one of a fixed list of words, and only public votes on which the two sides split are counted. The named side is the one taken by most of the La France insoumise and Ecologist members together, and the other the one taken by most of the Rassemblement National. A member is shown under the group they sat in at their latest vote. Presence is not shown, because most votes in the Assembly are taken with a small part of the house in the chamber. Only members sitting now are listed.',
           'c': {'FRA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Marine Le Pen', 'Mathilde Panot', 'Gabriel Attal', 'Sandrine Rousseau', 'Laurent Wauquiez', 'Boris Vallaud')])
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:16]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 3})
