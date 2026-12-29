"""Rates members of the Verkhovna Rada of Ukraine on their own recorded votes (data.rada.gov.ua).

  python3 -I rate_ua_members.py VOTES.zip MPS.csv OUT.json [SINCE=2023-01-01]

VOTES.zip: data.rada.gov.ua/ogd/zal/ppz/skl9/plenary_vote_results-skl9.zip (read in place)
MPS.csv:   data.rada.gov.ua/ogd/mps/skl9/mps09-data.csv
Each vote lists member:faction:code, with code 1 for, 2 against, 3 abstained, 4 present and not voting, 0 absent.
No subject scores are made: the Rada in wartime does not divide into two sides on these subjects. Members rarely
press Against; they withhold their vote. So loyalty compares For with not For among members who were present."""
import sys, json, zipfile, os, collections, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
VZ, MPS, OUT = sys.argv[1:4]; SINCE = sys.argv[4] if len(sys.argv) > 4 else '2023-01-01'
FAC = {'0': 'Independent', '1': 'Servant of the People', '2': 'Opposition Platform \u2014 For Life', '3': 'Batkivshchyna', '4': 'European Solidarity', '5': 'Holos', '7': 'Dovira group', '8': 'For the Future group',
       '9': 'Platform for Life and Peace group', '10': 'Restoration of Ukraine group'}
T = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'є': 'ie', 'ж': 'zh', 'з': 'z', 'и': 'y', 'і': 'i', 'ї': 'i', 'й': 'i', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
     'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ь': '', 'ю': 'iu', 'я': 'ia', '\u2019': '', "'": '', 'ʼ': ''}
FIRST = {'є': 'ye', 'ї': 'yi', 'й': 'y', 'ю': 'yu', 'я': 'ya'}
def latin(w):                                                   # Ukraine's official 2010 romanisation
    o = ''; lw = w.lower()
    for i, ch in enumerate(lw):
        if ch == 'г' and i and lw[i - 1] == 'з': r = 'gh'
        else: r = (FIRST.get(ch) if i == 0 and ch in FIRST else T.get(ch, ch))
        o += r.capitalize() if w[i].isupper() else r
    return o
m = pd.read_csv(MPS, dtype=str).fillna(''); name = {r.rada_id: ' '.join(latin(x) for x in (r.first_name + ' ' + r.last_name).split()) for r in m.itertuples()}
sitting = set(m[m.date_end == ''].rada_id)
z = zipfile.ZipFile(VZ); v = pd.read_csv(z.open(z.namelist()[0]), sep='\t', dtype=str, usecols=['date_agenda', 'id_question', 'id_event', 'results']); v = v[v.date_agenda >= SINCE]
rs = []
for r in v.itertuples():
    vid = r.id_question + '-' + str(r.id_event)
    for x in r.results.split('|'):
        p = x.split(':')
        if len(p) == 3: rs.append((vid, p[0], p[1], p[2], r.date_agenda))
d = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'code', 'date']).drop_duplicates(['vid', 'pid'])
d['vote'] = d.code.map({'1': 'for', '2': 'against', '3': 'against', '4': 'against'}).fillna('absent'); d.loc[d.party == '0', 'party'] = 'Independent'
_, _, loy = rate(d, {}, {}, ['1'], 1)
att = d.groupby('pid').vote.agg(lambda x: (x != 'absent').mean()); n = d.groupby('pid').size(); last = d.sort_values('date').groupby('pid').tail(1).set_index('pid')
res = rows([(i, name.get(i, i), FAC.get(r.party, r.party if r.party != 'Independent' else 'Independent'), i in sitting) for i, r in last.iterrows() if n[i] >= 200 and i in name], {k: pd.DataFrame({'mean': []}) for k in ('env', 'eq', 'immig', 'lab')}, loy, att)
json.dump({'l': 'Members of the Verkhovna Rada', 'srcname': 'Verkhovna Rada open data', 'first': d.date.min(), 'to': d.date.max(), 'minv': 1, 'topics': {},
           'sides': 'No subject scores are given for the Rada. In wartime it does not divide into two steady sides on these subjects, so a score would mislead. What is shown is loyalty and presence. Members of the Rada rarely press Against; they withhold their vote instead. So loyalty here is how often a member who was present did the same as most of their faction: voted For, or did not. Presence is the share of votes for which the member was registered in the chamber. Names follow Ukraine\u2019s official romanisation.',
           'c': {'UKR': res}}, open(OUT, 'w'), ensure_ascii=False)
print(len(res), sum(r['sit'] for r in res), d.vid.nunique()); print([r for r in res if r['n'] in ('Davyd Arakhamiia', 'Petro Poroshenko', 'Yuliia Tymoshenko', 'Yaroslav Zhelezniak', 'Yurii Boiko')])
q = collections.defaultdict(list)
for r in res:
    if r['loy'] is not None: q[r['p']].append((r['loy'], r['att']))
print({p: (len(x), round(sum(a for a, b in x) / len(x)), round(sum(b for a, b in x) / len(x))) for p, x in q.items()})
