"""Rates members of the Lithuanian Seimas on their own recorded votes (fetch_lt_votes.py).

  python3 -I rate_lt_members.py DIR OUT.json

No subject scores are made: the governing coalition of this term joins the Social Democrats with a nationalist party
and an agrarian one, so the chamber does not divide into two steady sides on these subjects. Loyalty and presence only.
A blank in the record means the member did not vote; the record does not say whether they were in the chamber."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]; rs = []
for f in glob.glob(D + '/p*.json'):
    for x in json.load(open(f)):
        for pid, name, grp, vote in x['rows']: rs.append((x['id'], pid, name.strip(), grp or 'Independent', {'Už': 'for', 'Prieš': 'against', 'Susilaikė': 'other'}.get(vote, 'absent'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid']); print(v.party.value_counts().to_dict(), v.vote.value_counts().to_dict())
_, _, loy = rate(v, {}, {}, ['x'], 1)
att = v.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(v.date.unique())[-4]
PN = {'LSDPF': 'Social Democratic Party', 'TS-LKDF': 'Homeland Union \u2013 Christian Democrats', 'NAF': 'Dawn of Nemunas', 'DFVL': 'Democrats \u201cFor Lithuania\u201d', 'LSF': 'Liberals\u2019 Movement',
      'LVŽ-KŠSF': 'Farmers, Greens and Christian Families', 'LVŽSF': 'Farmers and Greens Union', 'MSNG': 'Mixed group', 'MG': 'Mixed group'}
res = rows([(i, r['name'], PN.get(r.party, r.party), r.date >= cut) for i, r in last.iterrows() if n[i] >= 100], {k: pd.DataFrame({'mean': []}) for k in ('env', 'eq', 'immig', 'lab')}, loy, att)
for r in res:
    if r['p'] == 'Mixed group': r['loy'] = None
json.dump({'l': 'Members of the Seimas', 'srcname': 'Seimas open data', 'first': v.date.min(), 'to': v.date.max(), 'minv': 1, 'topics': {},
           'sides': 'No subject scores are given for the Seimas. The governing coalition of this term joins the Social Democrats with a nationalist party and an agrarian one, so the chamber does not divide into two steady sides on these subjects and a score would mislead. What is shown is loyalty, counted on For and Against votes, and presence: the share of counted votes in which the member voted or abstained.',
           'c': {'LTU': res}}, open(OUT, 'w'), ensure_ascii=False)
print(len(res), sum(r['sit'] for r in res), v.vid.nunique(), res[:2])
