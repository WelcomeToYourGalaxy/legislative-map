"""Rates members of the Estonian Riigikogu on their own recorded votes (fetch_ee_votes.py).

  python3 -I rate_ee_members.py DIR OUT.json

The vote records do not name the bill they belong to, so no subject scores can be made. Loyalty and presence only."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]; rs = []
for f in glob.glob(D + '/v*.json'):
    x = json.load(open(f))
    for u, name, fac, code in x['rows']: rs.append((x['id'], u, name, fac.replace(' Parliamentary Group', '') or 'Non-affiliated members', {'POOLT': 'for', 'VASTU': 'against', 'PUUDUB': 'absent'}.get(code, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); v.loc[v.party == 'Non-affiliated members', 'party'] = 'Independent'
_, _, loy = rate(v, {}, {}, ['x'], 1)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(v.date.unique())[-6]
res = rows([(i, r['name'], r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 100], {k: pd.DataFrame({'mean': []}) for k in ('env', 'eq', 'immig', 'lab')}, loy, att)
json.dump({'l': 'Members of the Riigikogu', 'srcname': 'Riigikogu open data', 'first': v.date.min(), 'to': v.date.max(), 'minv': 1, 'topics': {},
           'sides': 'No subject scores are given for the Riigikogu, because its open vote records do not name the bill each vote belongs to. What is shown is loyalty, counted on For and Against votes, and presence: the share of public votes for which the member was in the chamber. Opposition members often sit in the chamber without voting, which counts here as present.',
           'c': {'EST': res}}, open(OUT, 'w'), ensure_ascii=False)
print(len(res), sum(r['sit'] for r in res), v.vid.nunique(), [r for r in res if r['n'] in ('Kaja Kallas', 'Martin Helme', 'Lauri Hussar', 'Jüri Ratas')])
