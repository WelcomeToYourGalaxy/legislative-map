"""Rates members of the Icelandic Althingi on their own recorded votes (fetch_is_votes.py).

  python3 -I rate_is_members.py DIR OUT.json

A vote belongs to a subject by the subject categories the Althingi files its case under, or by words in the case title.
The subject scores are computed (side A the Social Democratic Alliance and the Pirate Party, side B the Centre Party)
but not published: see the note in the code."""
import sys, json, glob, os, re, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows, topics_of
D, OUT = sys.argv[1:3]; MINV = 8
CAT = {'Umhverfisstjórn og náttúruvernd': 'env', 'Mengun': 'env', 'Félagsmál': 'lab', 'Almannatryggingar': 'lab'}
KW = {'env': r'loftslag|náttúruvernd|umhverfis|mengun|hringrásarhagkerfi|losun', 'eq': r'jafnrétti|jöfn staða|kynræn|kynja|mismunun|mannréttind|fatlaðs fólks|kynferðis',
      'immig': r'útlending|alþjóðleg(a|rar)? vernd|flóttam|landamær|ríkisborgararétt', 'lab': r'vinnumarkað|almannatrygging|atvinnuleys|fæðingar- og foreldraorlof|húsnæðisbæt|húsaleig|lífeyri|stéttarfélög|félagsleg'}
EN = {'Sjálfstæðisflokkur': 'Independence Party', 'Framsóknarflokkur': 'Progressive Party', 'Flokkur fólksins': 'People\u2019s Party', 'Píratar': 'Pirate Party', 'Samfylkingin': 'Social Democratic Alliance',
      'Viðreisn': 'Viðreisn (Liberal Reform)', 'Vinstrihreyfingin - grænt framboð': 'Left-Green Movement', 'Miðflokkurinn': 'Centre Party', 'utan þingflokka': 'Independent'}
cases = json.load(open(D + '/cases.json')); mem = json.load(open(D + '/members.json'))
def party(pid, s):
    ps = [p for a, p, i, u in mem.get(pid, []) if a == s] or [p for a, p, i, u in mem.get(pid, [])][-1:]
    return EN.get(ps[-1], ps[-1]) if ps else ''
rs = []; vt = {}; nm = {}; lastS = 0
for f in sorted(glob.glob(D + '/votes_*.json')):
    s = int(re.search(r'votes_(\d+)', f).group(1)); lastS = max(lastS, s)
    for x in json.load(open(f)):
        vt[x['id']] = {CAT[c] for c in cases.get(x['case'], []) if c in CAT} | topics_of(x['title'], KW)
        for pid, name, vote in x['rows']:
            nm[pid] = name; rs.append((x['id'], pid, party(pid, s), {'já': 'for', 'nei': 'against'}.get(vote, 'other'), x['date'], vote in ('já', 'nei', 'greiðir ekki atkvæði'), s))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date', 'here', 's']).drop_duplicates(['vid', 'pid'])
out, meta, loy = rate(v, vt, {k: ['Social Democratic Alliance', 'Pirate Party'] for k in KW}, ['Centre Party'], MINV, min_side=2)
# Until November 2024 the Left-Green Movement governed with the Independence Party, and since then the Social Democrats govern,
# so the splits mostly follow government against opposition (Left-Green members came out near 0 on workers and welfare).
# The subject scores are therefore left out, and only loyalty and presence are published.
out = {k: out[k].iloc[0:0] for k in out}
att = v.groupby('pid').here.mean(); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid')
cut = v.date.max()            # those listed at the latest vote are the members seated now (substitutes come and go)
res = rows([(i, nm[i], r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 30], out, loy, att)
json.dump({'l': 'Members of the Althingi', 'srcname': 'Althingi open data', 'first': v.date.min(), 'to': v.date.max(), 'minv': MINV, 'topics': meta,
           'sides': 'No subject scores are given for the Althingi. Its votes mostly set the government against the opposition, and the government changed sides of the spectrum in 2024, so a score by subject would say more about who was in government than about what a member stands for. What is shown is how often each member voted with most of their own party, and presence: the share of votes, while the member was seated, at which they voted or abstained. Substitute members who sat for a short time are included when they cast at least 30 votes.',
           'c': {'ISL': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); import collections
for k in KW:
    t = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: t[r['p']].append(r[k])
    print(k, {a: (round(sum(b) / len(b)), len(b)) for a, b in sorted(t.items())})
print([r for r in res if r['n'] in ('Kristrún Frostadóttir', 'Bjarni Benediktsson', 'Sigmundur Davíð Gunnlaugsson', 'Katrín Jakobsdóttir', 'Inga Sæland')])
