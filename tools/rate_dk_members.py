"""Rates members of the Danish Folketing on their own recorded votes (fetch_dk_votes.py).

  python3 -I rate_dk_members.py DIR OUT.json

Votes carry no subject label, so a vote belongs to a subject when the title of its bill contains one of the words in KW.
Side A is the Red-Green Alliance (EL) and the Socialist People's Party (SF) together, side B the Danish People's Party
(DF) and the Denmark Democrats (DD) together. Presence is not published: absence by pairing agreement is not marked."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 6
KW = {'env': r'klima|miljø|natur|co2|drivhusgas|grøn |grønne|vedvarende|forurening|havmilj|biodiversitet|affald|pesticid|vandmilj|kvælstof',
      'eq': r'ligestilling|ligebehandling|diskrimin|forskelsbehandling|køn|kvinde|lgbt|handicap|hadforbryd|ligeløn',
      'immig': r'udlænding|asyl|indfødsret|flygtning|udvisning|integration|repatriering|opholdstilladelse|familiesammenføring|hjemrejse|statsborger',
      'lab': r'arbejdsmilj|arbejdsmarked|dagpenge|pension|kontanthjælp|barsel|sygedagpenge|lønmodtager|ansættelse|beskæftigelse|arbejdsløshed|efterløn|førtidspension|social service|børne- og unge|boligstøtte|folkepension|arbejdsskade'}
act = json.load(open(D + '/actors.json')); rs = []; vt = {}; vd = {}
for f in glob.glob(D + '/v/*.json'):
    x = json.load(open(f)); vt[x['id']] = topics_of(x['title'], KW); vd[x['id']] = x['date']
    for a, t in x['rows']: rs.append((x['id'], str(a), act.get(str(a), ['', ''])[1], {1: 'for', 2: 'against', 3: 'absent'}.get(t, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); print(v.party.value_counts().to_dict())
out, meta, loy = rate(v, vt, {k: ['EL', 'SF'] for k in KW}, ['DF', 'DD'], MINV)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size()
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-20]
PN = {'S': 'Social Democrats', 'V': 'Venstre', 'M': 'Moderates', 'SF': 'Socialist People\u2019s Party', 'DD': 'Denmark Democrats', 'LA': 'Liberal Alliance', 'KF': 'Conservative People\u2019s Party', 'EL': 'Red-Green Alliance',
      'DF': 'Danish People\u2019s Party', 'RV': 'Social Liberals', 'ALT': 'The Alternative', 'NB': 'New Right', 'UFG': 'Independent', 'BP': 'Citizens\u2019 Party', 'IA': 'Inuit Ataqatigiit', 'SIU': 'Siumut', 'JF': 'Social Democratic Party (Faroe)', 'SP': 'Union Party (Faroe)', 'N': 'Naleraq'}
res = rows([(i, act[i][0], PN.get(act[i][1], act[i][1] or 'Independent'), r.date >= cut) for i, r in last.iterrows() if i in act and n[i] >= 50], out, loy, None)
json.dump({'l': 'Members of the Folketing', 'srcname': 'Folketinget open data', 'first': min(vd.values()), 'to': max(vd.values()), 'minv': MINV, 'topics': meta,
           'sides': 'The Folketing puts no subject label on a vote, so a vote is filed under a subject when the title of its bill contains one of a fixed list of words, and only final votes on which the two sides split are counted. The named side is the one taken by most of the Red-Green Alliance and Socialist People\u2019s Party members together, and the other the one taken by most of the Danish People\u2019s Party and Denmark Democrats together. A member is shown under their present party, so one who changed party can show low loyalty. Presence is not shown, because Danish members are often absent by agreement between the parties, which the record does not tell apart from other absence.',
           'c': {'DNK': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Mette Frederiksen', 'Pia Olsen Dyhr', 'Morten Messerschmidt', 'Inger Støjberg', 'Pelle Dragsted', 'Alex Vanopslagh')])
import collections
for k in ['env', 'eq', 'immig', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:12]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 3})
