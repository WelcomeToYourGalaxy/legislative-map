"""Rates members of the Polish Sejm on their own recorded votes (fetch_pl_votes.py).

  python3 -I rate_pl_members.py DIR OUT.json

Votes carry no subject label, so a vote belongs to a subject when its title or description contains one of the words
in KW. Side A is the Left (Lewica) and Razem together, side B is Konfederacja."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 10
KW = {'env': r'środowisk|klimat|emisj|odnawialn|wiatrow|lasach|lasów|ochronie przyrody|odpad|prawo wodne|zwierząt|gospodarce wodnej|ochrony powietrza|efektywności energetycznej',
      'eq': r'równym traktowaniu|równości|równe traktowanie|kobiet|dyskrymin|przemocy domowej|przemocy w rodzinie|przerywani|aborcj|związk\w* partnersk|mowy nienawiści|nienawiści|niepełnosprawn',
      'immig': r'cudzoziemc|migrac|azyl|ochrony międzynarodowej|ochronie granicy|granicy państwowej|obywatelom ukrainy|repatriac|obywatelstwie',
      'lab': r'kodeks pracy|pracownik|pracownic|wynagrodzeni|emerytur|zasiłk|pomocy społecznej|ubezpiecze\w* społeczn|związkach zawodowych|świadczeni\w* (rodzinn|wspierając|pielęgnacyjn|wychowawcz)|rynku pracy|bezroboci|rencie|rent z |płacy minimalnej|minimalnym wynagrodzeniu'}
rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/s*.json'):
    s = os.path.basename(f)[1:-5]
    for x in json.load(open(f)):
        vid = f"{s}-{x['n']}"; vt[vid] = topics_of(x['title'] + ' ' + x['topic'] + ' ' + x['desc'], KW); vd[vid] = x['date']
        for mp, name, club, vote in x['votes']: rs.append((vid, mp, name, club, {'YES': 'for', 'NO': 'against', 'ABSENT': 'absent'}.get(vote, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); print(v.party.value_counts().to_dict())
LEFT = ['Lewica', 'Razem']; RIGHT = [p for p in v.party.unique() if p.startswith('Konfederacja')]
out, meta, loy = rate(v, vt, {k: LEFT for k in KW}, RIGHT, MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size()
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-30]
PN = {'PiS': 'Law and Justice (PiS)', 'KO': 'Civic Coalition (KO)', 'PSL-TD': 'Polish People\u2019s Party (PSL)', 'PSL': 'Polish People\u2019s Party (PSL)', 'Polska2050-TD': 'Poland 2050', 'Polska2050': 'Poland 2050', 'Lewica': 'The Left (Lewica)',
      'Konfederacja': 'Konfederacja', 'Konfederacja_KP': 'Confederation of the Polish Crown', 'Razem': 'Razem', 'niez.': 'Independent', 'Republikanie': 'Republicans', 'Kukiz15': 'Kukiz\u201915', 'Centrum': 'Centrum', 'Demokracja': 'Free Republicans'}
res = rows([(i, r['name'], PN.get(r.party, r.party), r.date >= cut) for i, r in last.iterrows() if n[i] >= 100], out, loy, att)
json.dump({'l': 'Members of the Sejm', 'srcname': 'Sejm open data', 'first': min(vd.values())[:10], 'to': max(vd.values())[:10], 'minv': MINV, 'topics': meta,
           'sides': 'The Sejm puts no subject label on a vote, so a vote is filed under a subject when its title or description contains one of a fixed list of words, and only votes on which the two sides split are counted. The named side is the one taken by most of the Left (Lewica) and Razem members together, and the other the one taken by most of Konfederacja. The Left sits in the governing coalition, whose clubs mostly vote together, so its partners score close to it. A member is shown under the club they sat in at their latest vote.',
           'c': {'POL': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Donald Tusk', 'Jarosław Kaczyński', 'Sławomir Mentzen', 'Adrian Zandberg', 'Szymon Hołownia')])
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:12]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 3})
