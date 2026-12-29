"""Rates members of the Brazilian Federal Senate on their own recorded votes.

  python3 -I rate_br_senate.py DIR OUT.json

DIR holds v<year>.json, the yearly lists of named votes from legis.senado.leg.br/dadosabertos/plenario/votacao/nominal/<year>.
The Senate takes few named votes (about a hundred a year) and the lists carry no subject, so only loyalty and presence
are given. Secret ballots are left out."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]
VOTE = {'Sim': 'for', 'Não': 'against'}; HERE = {'Sim', 'Não', 'Abstenção', 'P-NRV', 'Presidente (art. 51 RISF)'}
rs = []; nm = {}
for f in sorted(glob.glob(D + '/v*.json')):
    for x in json.load(open(f))['ListaVotacoes']['Votacoes']['Votacao']:
        if x.get('Secreta') == 'S': continue
        vid = x['CodigoSessaoVotacao']
        for p in (x.get('Votos') or {}).get('VotoParlamentar', []):
            pid = p['CodigoParlamentar']; nm[pid] = (p['NomeParlamentar'], p.get('SiglaUF', ''))
            rs.append((vid, pid, p.get('SiglaPartido', ''), VOTE.get(p['Voto'], 'other'), x['DataSessao'], p['Voto'] in HERE))
v = pd.DataFrame(rs, columns=['vid', 'pid', 'party', 'vote', 'date', 'here']).drop_duplicates(['vid', 'pid'])
v.loc[v.party.isin(['S/Partido', 'S.PART.', '']), 'party'] = 'Independent'
out, meta, loy = rate(v, {}, {}, [], 8)
att = v.groupby('pid').here.mean(); n = v.groupby('pid').size(); last = v.sort_values('date').groupby('pid').tail(1).set_index('pid')
cut = sorted(v.date.unique())[-10]
res = rows([(i, nm[i][0], r.party, r.date >= cut) for i, r in last.iterrows() if n[i] >= 20], {k: pd.DataFrame({'mean': []}) for k in ('env', 'eq', 'immig', 'lab')}, loy, att)
for r in res: r['g'] = {a: b for a, b in nm.values()}.get(r['n'], '')
json.dump({'l': 'Members of the Federal Senate', 'srcname': 'Senado Federal open data', 'first': v.date.min(), 'to': v.date.max(), 'minv': 8, 'topics': meta,
           'sides': 'No subject scores are given for the Senate. It takes only about a hundred named votes a year and its lists carry no subject, so too few votes fall under any one subject. What is shown is how often each senator voted with most of their own party, and presence: the share of named votes at which the senator was recorded as present. Secret ballots are left out.',
           'c': {'BRA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(len(res), sum(r['sit'] for r in res), v.vid.nunique()); print([r for r in res if r['n'] in ('Flávio Bolsonaro', 'Jaques Wagner', 'Sergio Moro', 'Randolfe Rodrigues', 'Davi Alcolumbre')])
