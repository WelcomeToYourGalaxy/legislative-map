"""Rates members of the Brazilian Chamber of Deputies on their own recorded votes.

  python3 -I rate_br_members.py DIR OUT.json

DIR holds the Chamber's yearly bulk files from dadosabertos.camara.leg.br/arquivos/<name>/csv/<name>-<year>.csv:
votacoesVotos and votacoes for the years to score, and proposicoesTemas for every year (a bill voted now may be old).
A vote belongs to a subject through the subjects the Chamber files its bill under (the vote id begins with the bill id).
Only votes of the full house are counted. Side A is the Workers' Party and PSOL together, side B the Liberal Party."""
import sys, json, glob, os, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ratelib import rate, rows
D, OUT = sys.argv[1:3]; MINV = 10
rd = lambda pat, cols: pd.concat([pd.read_csv(f, sep=';', dtype=str, usecols=cols) for f in sorted(glob.glob(f'{D}/{pat}-*.csv'))])
TEMA = {'Meio Ambiente e Desenvolvimento Sustentável': 'env', 'Direitos Humanos e Minorias': 'eq', 'Trabalho e Emprego': 'lab', 'Previdência e Assistência Social': 'lab'}
t = rd('proposicoesTemas', ['uriProposicao', 'tema']); t = t[t.tema.isin(TEMA)]; t['pid'] = t.uriProposicao.str.rsplit('/', n=1).str[-1]
pt = t.groupby('pid').tema.agg(lambda x: {TEMA[i] for i in x}).to_dict()
o = rd('votacoes', ['id', 'siglaOrgao']); plen = set(o[o.siglaOrgao == 'PLEN'].id)
v = rd('votacoesVotos', ['idVotacao', 'dataHoraVoto', 'voto', 'deputado_id', 'deputado_nome', 'deputado_siglaPartido'])
v.columns = ['vid', 'date', 'voto', 'pid', 'name', 'party']; v = v[v.vid.isin(plen)].drop_duplicates(['vid', 'pid'])
v['vote'] = v.voto.map({'Sim': 'for', 'Não': 'against'}).fillna('other'); v['date'] = v.date.fillna('').str[:10]
vt = {i: pt.get(i.split('-')[0], set()) for i in v.vid.unique()}
out, meta, loy = rate(v, vt, {'env': ['PT', 'PSOL'], 'eq': ['PT', 'PSOL'], 'immig': ['PT', 'PSOL'], 'lab': ['PT', 'PSOL']}, ['PL'], MINV)
vd = v[v.date != ''].groupby('vid').date.min().sort_values(); g = v[v.date != ''].groupby('pid').date.agg(['min', 'max', 'count'])
att = pd.Series({i: min(1, r['count'] / max(1, ((vd >= r['min']) & (vd <= r['max'])).sum())) for i, r in g.iterrows()})
last = v.sort_values('date').groupby('pid').tail(1).set_index('pid'); cut = vd.iloc[-40]
PN = {'PL': 'Liberal Party (PL)', 'PT': 'Workers\u2019 Party (PT)', 'UNIÃO': 'União Brasil', 'PP': 'Progressistas (PP)', 'REPUBLICANOS': 'Republicanos', 'PSD': 'Social Democratic Party (PSD)', 'MDB': 'Brazilian Democratic Movement (MDB)',
      'PDT': 'Democratic Labour Party (PDT)', 'PODE': 'Podemos', 'PSB': 'Brazilian Socialist Party (PSB)', 'PSOL': 'Socialism and Liberty Party (PSOL)', 'PSDB': 'Brazilian Social Democracy Party (PSDB)', 'PCdoB': 'Communist Party of Brazil (PCdoB)',
      'AVANTE': 'Avante', 'NOVO': 'New Party (NOVO)', 'SOLIDARIEDADE': 'Solidariedade', 'PV': 'Green Party (PV)', 'PRD': 'Democratic Renewal Party (PRD)', 'CIDADANIA': 'Cidadania', 'REDE': 'Sustainability Network (REDE)'}
res = rows([(i, r['name'], PN.get(r.party, r.party if isinstance(r.party, str) else ''), r.date >= cut) for i, r in last.iterrows() if i in g.index and g['count'][i] >= 30], out, loy, att)
json.dump({'l': 'Members of the Chamber of Deputies', 'srcname': 'Câmara dos Deputados open data', 'first': vd.min(), 'to': vd.max(), 'minv': MINV, 'topics': meta,
           'sides': 'A vote belongs to a subject through the subjects the Chamber files its bill under: environment and sustainable development; human rights and minorities (shown under equality); and labour, employment, social security and social assistance (shown under workers and welfare). The Chamber has no subject for migration, so that column is empty. Only votes of the full house on which the two sides split are counted. The named side is the one taken by most of the Workers\u2019 Party and PSOL deputies together, and the other the one taken by most of the Liberal Party. Presence is the share of recorded votes, between a deputy\u2019s first and last, in which they voted.',
           'c': {'BRA': res}}, open(OUT, 'w'), ensure_ascii=False)
print(meta, len(res), sum(r['sit'] for r in res)); print([r for r in res if r['n'] in ('Eduardo Bolsonaro', 'Erika Hilton', 'Tabata Amaral', 'Arthur Lira', 'Nikolas Ferreira', 'Gleisi Hoffmann')])
import collections
for k in ['env', 'eq', 'lab', 'loy', 'att']:
    q = collections.defaultdict(list)
    for r in res:
        if r[k] is not None: q[r['p'][:14]].append(r[k])
    print(k, {p: round(sum(x) / len(x)) for p, x in q.items() if len(x) > 8})
