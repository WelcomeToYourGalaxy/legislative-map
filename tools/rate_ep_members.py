"""Rates each Member of the European Parliament on their own recorded votes, 2019 to the date of the export.

  python3 -I rate_ep_members.py HTV_DIR OUT.json

HTV_DIR holds the csv.gz files of the HowTheyVote.eu export (github.com/HowTheyVote/data, latest release).
The rule, the same for every topic:
  1. Take every roll-call vote filed by Parliament's Legislative Observatory under the topic's subject codes.
  2. Keep the contested ones: those where most of group A voted one way and most of group B the other.
  3. A member's score is the share of their For and Against votes on those that fell on group A's side, 0 to 100.
     Abstentions and absences are left out. A member with fewer than MINV such votes gets no score.
Group A is the group whose programme centres on the topic; group B is the European Conservatives and Reformists,
the one group opposed to A on all four topics that existed through both terms. So a score says how the member
voted when the two sides split, not what the member believes.
Two measures need no sides: attendance (share of roll-call votes in which the member took part) and loyalty
(share of their For and Against votes cast with the majority of their own group)."""
import sys, json, pandas as pd, numpy as np
H, OUT = sys.argv[1:3]; MINV = 20
R = lambda f, **k: pd.read_csv(f'{H}/{f}.csv.gz', **k)
TOPICS = {   # key: (label, group A, subject-code prefixes, excluded prefixes)
    'env': ('Environment and climate', ['GREEN_EFA'], ['3.70'], []),
    'eq': ('Equality: women, LGBT people, non-discrimination', ['GREEN_EFA'], ['4.10.04', '4.10.08', '4.10.09', '4.15.08'], []),
    'immig': ('Asylum and migration, towards more open', ['GREEN_EFA'], ['7.10'], []),
    'lab': ('Workers and welfare', ['GUE_NGL', 'GUE_NGL_1995_0'], ['4.10.05', '4.10.10', '4.10.11', '4.10.12', '4.15'], ['4.15.08']),
}
B = ['ECR']
mv = R('member_votes', usecols=['vote_id', 'member_id', 'position', 'group_code', 'national_party_short_label'])
sv = R('oeil_subject_votes', dtype={'oeil_subject_code': str})
mem = R('members'); gm = R('group_memberships'); votes = R('votes', usecols=['id', 'timestamp'])
cast = mv[mv.position.isin(['FOR', 'AGAINST'])].copy(); cast['f'] = (cast.position == 'FOR').astype(int)
def side(groups):
    g = cast[cast.group_code.isin(groups)].groupby('vote_id').f.agg(['mean', 'count'])
    g = g[(g['count'] >= 5) & ((g['mean'] - 0.5).abs() > 0.1)]
    return (g['mean'] > 0.5).astype(int)
sb = side(B); out = {}; meta = {}
for k, (label, A, inc, exc) in TOPICS.items():
    ids = set(sv[sv.oeil_subject_code.apply(lambda c: any(c.startswith(p) for p in inc) and not any(c.startswith(p) for p in exc))].vote_id)
    sa = side(A); j = pd.concat([sa.rename('a'), sb.rename('b')], axis=1, join='inner')
    j = j[j.index.isin(ids) & (j.a != j.b)]
    c = cast[cast.vote_id.isin(j.index)].merge(j[['a']], left_on='vote_id', right_index=True)
    c['w'] = (c.f == c.a).astype(int); s = c.groupby('member_id').w.agg(['mean', 'count'])
    out[k] = s[s['count'] >= MINV]; meta[k] = {'label': label, 'votes': int(len(j)), 'filed': len(ids)}
tot = mv.groupby('member_id').position.agg(lambda p: (p != 'DID_NOT_VOTE').mean())
gs = cast.groupby(['vote_id', 'group_code']).f.mean().rename('gm').reset_index()
l = cast[cast.group_code != 'NI'].merge(gs, on=['vote_id', 'group_code']); l = l[(l.gm - 0.5).abs() > 1e-9]
loy = ((l.f == (l.gm > 0.5).astype(int)).groupby(l.member_id).mean())
nv = mv.groupby('member_id').size()
last = mv.sort_values('vote_id').groupby('member_id').tail(1).set_index('member_id')
gm['end_date'] = gm.end_date.fillna(''); sitting = set(gm[(gm.term == 10) & (gm.end_date == '')].member_id)
GL = R('groups').set_index('code').short_label.to_dict()
res = {}
for _, m in mem.iterrows():
    i = m.id
    if i not in nv.index or nv[i] < 50: continue
    row = {'n': f"{m.first_name} {str(m.last_name).title() if str(m.last_name).isupper() else m.last_name}", 'p': last.national_party_short_label.get(i) if isinstance(last.national_party_short_label.get(i), str) else '',
           'g': GL.get(last.group_code.get(i), ''), 'sit': 1 if i in sitting else 0, 'att': int(round(100 * tot[i])), 'loy': int(round(100 * loy[i])) if i in loy.index else None}
    for k in TOPICS: row[k] = int(round(100 * out[k]['mean'][i])) if i in out[k].index else None
    res.setdefault(m.country_code, []).append(row)
for c in res: res[c].sort(key=lambda r: (-r['sit'], r['n']))
json.dump({'export': open(f'{H}/last_updated.txt').read().strip()[:10], 'first': votes.timestamp.min()[:10], 'topics': meta, 'minv': MINV, 'c': res}, open(OUT, 'w', encoding='utf8'), ensure_ascii=False)
print(meta, sum(len(v) for v in res.values()), 'members', sum(r['sit'] for v in res.values() for r in v), 'sitting')
for nm in ['Manfred Weber', 'Bas Eickhout', 'Jordan Bardella', 'Manon Aubry', 'Nicola Procaccini', 'Valérie Hayer', 'Iratxe García Pérez']:
    print([r for v in res.values() for r in v if r['n'] == nm])
