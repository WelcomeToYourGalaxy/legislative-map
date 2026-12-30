"""Rates members of South Korea's National Assembly on their own recorded votes, 21st and 22nd Assemblies (2020 on).

  python3 -I rate_kr_members.py DIR OUT.json

DIR holds roll_calls_all.parquet, members_21.parquet and members_22.parquet from the public kna database
(github.com/kyusik-yang/kna, data/processed, MIT licence; the files are served by media.githubusercontent.com).
No key is needed.

Only loyalty to one's own party is published. The two main parties took opposite sides on very few bills about the
environment, equality, migration or work (at most a handful each, several from a single sitting), too few for a
score. Presence is left out because the record gives one mark for every member who did not vote and does not
separate approved leave or a walkout from plain absence. The Democratic and People Power parties are counted with
their former names and the list parties they set up for elections."""
import sys, json, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]
BLOC = {'더불어민주당': 'D', '더불어시민당': 'D', '더불어민주연합': 'D', '국민의힘': 'P', '미래통합당': 'P', '미래한국당': 'P', '국민의미래': 'P', '무소속': 'Independent'}
PN = {'D': 'Democratic Party', 'P': 'People Power Party', '조국혁신당': 'Rebuilding Korea Party', '개혁신당': 'Reform Party', '진보당': 'Progressive Party',
      '정의당': 'Justice Party', '국민의당': 'People\u2019s Party', '열린민주당': 'Open Democratic Party', '새로운미래': 'New Future Party',
      '기본소득당': 'Basic Income Party', '사회민주당': 'Social Democratic Party', '민생당': 'Party for People\u2019s Livelihoods', '시대전환': 'Transition Korea'}
r = pd.read_parquet(D + '/roll_calls_all.parquet'); r = r[r.term >= 21]
assert set(r.vote.unique()) <= {'찬성', '반대', '기권', '불참'}
v = pd.DataFrame({'vid': r.vote_event_id, 'pid': r.member_id, 'party': r.party.map(lambda p: BLOC.get(p, p)), 'date': r.date.astype(str),
                  'vote': r.vote.map({'찬성': 'for', '반대': 'against', '불참': 'absent', '기권': 'other'})}).drop_duplicates(['vid', 'pid'])
_, _, loy = rate(v, {}, {}, ['P'], 1)
M = {}
for n in (21, 22):
    for x in pd.read_parquet(f'{D}/members_{n}.parquet').to_dict('records'): M[x['mona_cd']] = x
    if n == 22: sitting = {i for i, x in M.items() if str(x['is_current']) == 'True' and x['term_number'] is not None and i in set(r[r.term == 22].member_id)}
def name(i, hangul):
    e = str((M.get(i) or {}).get('member_name_eng') or '').strip()
    return f'{e.title()} ({hangul})' if e and e.lower() != 'nan' else hangul
last = v.sort_values('date', kind='stable').groupby('pid').tail(1).set_index('pid'); hg = dict(zip(r.member_id, r.member_name)); n = v.groupby('pid').size()
res = rows([(i, name(i, hg[i]), PN.get(x.party, x.party), i in sitting) for i, x in last.iterrows() if n[i] >= 100], {}, loy, None)
for x in res: x.update(env=None, eq=None, immig=None, lab=None)
day = lambda s: s if '-' in s else f'{s[:4]}-{s[4:6]}-{s[6:8]}'
json.dump({'l': 'Members of the National Assembly', 'srcname': 'kna database of National Assembly records', 'first': day(v.date.min()[:10]), 'to': day(v.date.max()[:10]), 'minv': 5, 'topics': {},
           'sides': 'For South Korea only the group figure is published. The two main parties took opposite sides on too few bills about the four subjects to score them, so each subject shows a dash. Presence is not shown, because the record does not separate approved leave or a walkout from absence.',
           'c': {'KOR': res}}, open(OUT, 'w', encoding='utf8'), ensure_ascii=False)
print(len(res), sum(x['sit'] for x in res), 'without loyalty', sum(x['loy'] is None for x in res))
import collections; q = collections.defaultdict(list)
for x in res:
    if x['loy'] is not None: q[x['p']].append(x['loy'])
print({p: (round(sum(a) / len(a)), min(a), len(a)) for p, a in q.items()})
