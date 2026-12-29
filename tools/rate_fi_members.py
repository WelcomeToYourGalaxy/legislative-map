"""Rates members of the Finnish Eduskunta on their own recorded votes (fetch_fi_votes.py).

  python3 -I rate_fi_members.py DIR OUT.json

Votes carry no subject label, so a vote belongs to a subject when the title of its item contains one of the words in
KW. Side A is the Left Alliance and the Greens together, side B is the Finns Party."""
import sys, json, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 10
KW = {'env': r'ilmasto|ympäristö|luonnonsuojelu|päästö|jätela|luonnon monimuotoisuu|metsälai|vesilai|kaivos|uusiutuva|turpe',
      'eq': r'tasa-arvo|yhdenvertaisuu|syrjin|sukupuol|vammais|naisiin kohdistuv|lähisuhdeväkival',
      'immig': r'ulkomaalais|kansalaisuus|turvapaik|maahanmuut|kotoutumi|rajaturvallisuu|kansainvälistä suojelua|oleskelulu|rajavartio',
      'lab': r'työttömyys|työsopimus|työaika|eläke|sosiaaliturva|toimeentulotu|asumistu|työmarkkina|työrauha|palkka|työvoima|sairausvakuutus|yleistuki|kotihoidon|lapsilisä|työehtosopimus|yhteistoiminta'}
votes = json.load(open(D + '/votes.json')); rs = []; vt = {}; vd = {}
for x in votes:
    f = f"{D}/v/{x['id']}.json"
    if not os.path.exists(f): continue
    vt[x['id']] = topics_of(x['title'], KW); vd[x['id']] = x['date']
    for pid, name, grp, vote in json.load(open(f)): rs.append((x['id'], pid, name, grp, {'Jaa': 'for', 'Ei': 'against', 'Poissa': 'absent'}.get(vote, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid'])
out, meta, loy = rate(v, vt, {k: ['vas', 'vihr'] for k in KW}, ['ps'], MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-30]
PN = {'kok': 'National Coalition Party', 'ps': 'Finns Party', 'sd': 'Social Democratic Party', 'kesk': 'Centre Party', 'vihr': 'Green League', 'vas': 'Left Alliance', 'r': 'Swedish People\u2019s Party', 'kd': 'Christian Democrats', 'liik': 'Movement Now'}
res = rows([(i, r['name'], PN.get(r.party, r.party), r.date >= cut) for i, r in last.iterrows() if n[i] >= 100], out, loy, att)
json.dump({'l': 'Members of the Eduskunta', 'srcname': 'Eduskunta open data', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'The Eduskunta puts no subject label on a vote, so a vote is filed under a subject when the title of its item contains one of a fixed list of words, and only votes on which the two sides split are counted. The named side is the one taken by most of the Left Alliance and Green members together, and the other the one taken by most of the Finns Party. The Finns Party sits in the government, whose parties mostly vote together, so its partners score close to it and the opposition parties score close to each other.',
           'c': {'FIN': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res))
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:16]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 3})
