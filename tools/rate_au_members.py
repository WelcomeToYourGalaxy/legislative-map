"""Rates members of the Australian House of Representatives and Senate on their own recorded votes.

  python3 -I rate_au_members.py DIR OUT.json

DIR holds people.json, policies/<id>.json and divisions/<id>.json from the They Vote For You API
(theyvoteforyou.org.au/api/v1, OpenAustralia Foundation; the API needs a free key, see fetch_au_votes.py).
A division belongs to a subject when its title contains one of the words in KW, or when the site's editors filed it
under one of the policies in POL. Side A is the Australian Greens, side B the Liberal and National parties.
The record lists only those who voted Aye or No, so a paired or excused member looks the same as an absent one and
presence is not given."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 8
KW = {'env': r'climate|carbon|environment|emission|pollut|fossil|coal|gas |net zero|biodiversity|renewable|nature positive|murray-darling|reef|logging|forest|safeguard mechanism|offshore petroleum|sea dumping|ozone',
      'eq': r'gender|women|equality|discriminat|racis|hate |lgbt|transgender|antisemit|islamophob|first nations|indigenous|aboriginal|voice to parliament|respect@work|human rights',
      'immig': r'migration|immigra|refugee|asylum|visa|detention|deport|citizenship|nauru|border force',
      'lab': r'worker|fair work|industrial relations|closing loopholes|secure jobs|wage|penalty rates|social security|social services|jobseeker|welfare|pension|paid parental|child care|cashless|income management|robodebt|superannuation|housing|rent'}
POL = {'env': [17, 20, 93, 141, 183, 222, 250, 260, 268, 285, 287, 316, 355, 359], 'eq': [72, 160, 214, 267, 297, 308], 'immig': [8, 16, 118, 121],
       'lab': [6, 28, 34, 116, 117, 265, 276, 298, 311, 312, 339, 345]}
filed = {}
for k, ids in POL.items():
    for i in ids:
        for x in json.load(open(f'{D}/policies/{i}.json'))['policy_divisions']: filed.setdefault(str(x['division']['id']), set()).add(k)
OFFICE = {'PRES', 'DPRES', 'SPK', 'DSPK'}; rs = []; vt = {}; who = {}
for f in glob.glob(D + '/divisions/*.json'):
    d = json.load(open(f)); vid = str(d['id']); vt[vid] = topics_of(d['name'], KW) | filed.get(vid, set())
    for x in d['votes']:
        m = x['member']; pid = m['person']['id']; who[pid] = (d['date'], m['first_name'] + ' ' + m['last_name'], d['house'], m['electorate']) if pid not in who or d['date'] >= who[pid][0] else who[pid]
        rs.append((vid, pid, m['party'], {'aye': 'for', 'no': 'against'}.get(x['vote'], 'other'), d['date']))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date']).drop_duplicates(['vid', 'pid'])
COAL = ['Liberal Party', 'National Party', 'Liberal National Party', 'Country Liberal Party']
out, meta, loy = rate(v, vt, {k: ['Australian Greens'] for k in KW}, COAL, MINV, min_side=1)
nv = v.groupby('pid').size(); own = v[~v.party.isin(OFFICE)]; party = own.sort_values('date').groupby('pid').party.last()
cur = {p['id'] for p in json.load(open(f'{D}/people.json'))}
H = {'representatives': 'House', 'senate': 'Senate'}
people = [(i, who[i][1], party.get(i, ''), i in cur) for i in nv.index if nv[i] >= 30]
res = rows(people, out, loy, None); g = {who[i][1]: H[who[i][2]] + ' \u00b7 ' + who[i][3] for i in who}
for r in res: r['g'] = g.get(r['n'], '')
json.dump({'l': 'Members of the House of Representatives and the Senate', 'srcname': 'They Vote For You', 'first': v.date.min(), 'to': v.date.max(), 'minv': MINV, 'topics': meta,
           'sides': 'A vote is filed under a subject when its title contains one of a fixed list of words, or when the editors of They Vote For You filed it under a matching policy, and only votes on which the two sides split are counted. The named side is the one taken by most Australian Greens, and the other the one taken by most Liberal and National members. The Greens have had four members of the House, and one since 2025, so there the named side rests on very few votes; in the Senate they have ten or more. Labor often votes with the Liberals and Nationals against a Greens motion, which pulls Labor members toward the middle. The record lists only those who voted Aye or No, so paired and excused members cannot be told from absent ones and presence is not given.',
           'c': {'AUS': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); import collections
for k in KW:
    t = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: t[(r['g'][:3], r['p'])].append(r[k])
    print(k, {a: (round(sum(b) / len(b)), len(b)) for a, b in sorted(t.items()) if len(b) > 1})
print([r for r in res if r['n'] in ('Anthony Albanese', 'Peter Dutton', 'Sussan Ley', 'Adam Bandt', 'Pauline Hanson', 'Penny Wong', 'David Pocock', 'Zali Steggall', 'Bob Katter', 'Fatima Payman')])
