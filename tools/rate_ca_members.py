"""Rates members of the Canadian House of Commons on their own recorded votes (fetch_ca_votes.py).

  python3 -I rate_ca_members.py DIR OUT.json

Divisions carry no subject label, so a division belongs to a subject when its wording contains one of the words in KW.
Side A is the New Democratic Party, side B the Conservative Party."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 8
KW = {'env': r'climate|carbon|environment|emission|pollut|fossil|oil and gas|pipeline|net-zero|biodiversity|clean energy|clean electricity|plastic|sustainable',
      'eq': r'gender|women|equality|discriminat|racis|hate |conversion therapy|pay equity|lgbt|2slgbt|antisemit|islamophob',
      'immig': r'immigra|refugee|asylum|border|citizenship|foreign worker|deport',
      'lab': r'worker|labour|employment insurance|pension|wage|strike|dental|pharmacare|child care|old age security|disability benefit|housing|poverty|grocer'}
rs = []; vt = {}; vd = {}
for f in sorted(glob.glob(D + '/votes_*.json')):
    ps = os.path.basename(f)[6:-5]
    for x in json.load(open(f)):
        vid = f"{ps}-{x['n']}"; vt[vid] = topics_of(x['subject'], KW); vd[vid] = x['date']
        for pid, name, party, vote in x['rows']: rs.append((vid, pid, name, party, {'Yea': 'for', 'Nay': 'against'}.get(vote, 'other'), x['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'name', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid'])
out, meta, loy = rate(v, vt, {k: ['NDP'] for k in KW}, ['Conservative'], MINV)
# presence: share of the divisions between a member's first and last recorded vote in which they voted or were paired
dates = pd.Series(vd).sort_values(); g = v.groupby('pid').date.agg(['min', 'max', 'count'])
att = pd.Series({i: r['count'] / max(1, ((dates >= r['min']) & (dates <= r['max'])).sum()) for i, r in g.iterrows()})
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = sorted(vd.values())[-30]
PN = {'Conservative': 'Conservative Party', 'Liberal': 'Liberal Party', 'NDP': 'New Democratic Party', 'Bloc Québécois': 'Bloc Québécois', 'Green Party': 'Green Party'}
res = rows([(i, r['name'], PN.get(r.party, r.party), r.date >= cut) for i, r in last.iterrows() if g['count'][i] >= 30], out, loy, att)
json.dump({'l': 'Members of the House of Commons', 'srcname': 'House of Commons open data', 'first': dates.min()[:10], 'to': dates.max()[:10], 'minv': MINV, 'topics': meta,
           'sides': 'The House puts no subject label on a division, so a division is filed under a subject when its wording contains one of a fixed list of words, and only divisions on which the two sides split are counted. The named side is the one taken by most New Democrats, and the other the one taken by most Conservatives. Canadian parties vote as blocks far more than most, so members of one party score close together. Presence is the share of divisions, between a member\u2019s first and last recorded vote, in which they voted or were paired.',
           'c': {'CAN': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Pierre Poilievre', 'Elizabeth May', 'Mark Carney', 'Jenny Kwan', 'Yves-François Blanchet')])
