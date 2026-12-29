"""Shared scoring for the round-2 chambers that have no subject labels on their votes (Canada, Ireland, Poland).

The rule is the one used everywhere on the map: within a subject, only votes on which two named sides split are counted,
and a member's score is the share of their For and Against votes cast on the first side's side."""
import re, pandas as pd

def topics_of(text, KW):
    t = text.lower(); return {k for k, pat in KW.items() if re.search(pat, t)}

def rate(v, vt, A, B, minv, min_side=5):
    """v: DataFrame vid, pid, party, vote ('for', 'against', anything else). vt: {vid: set of topics}.
    A: {topic: [parties]}, B: [parties]. Returns ({topic: DataFrame mean,count by pid}, meta, loyalty Series)."""
    cast = v[v.vote.isin(['for', 'against'])].copy(); cast['f'] = (cast.vote == 'for').astype(int)
    def side(ps):
        g = cast[cast.party.isin(ps)].groupby('vid').f.agg(['mean', 'count']); g = g[(g['count'] >= min_side) & ((g['mean'] - .5).abs() > .1)]
        return (g['mean'] > .5).astype(int)
    sb = side(B); out = {}; meta = {}
    for k, ps in A.items():
        ids = {i for i, t in vt.items() if k in t}
        j = pd.concat([side(ps).rename('a'), sb.rename('b')], axis=1, join='inner'); j = j[(j.a != j.b) & j.index.isin(ids)]
        c = cast[cast.vid.isin(j.index)].merge(j[['a']], left_on='vid', right_index=True); c['w'] = (c.f == c.a).astype(int)
        s = c.groupby('pid').w.agg(['mean', 'count']); out[k] = s[s['count'] >= minv]; meta[k] = {'votes': int(len(j)), 'filed': len(ids)}
    gm = cast.groupby(['vid', 'party']).f.agg(['mean', 'count']).reset_index(); gm = gm[(gm['count'] >= 3) & ((gm['mean'] - .5).abs() > 1e-9)]
    gm = gm[~gm.party.isin(['', 'Independent', 'Independents', 'niez.', 'UFG', 'NI', 'Mixed group'])]              # no party line to be loyal to
    l = cast.merge(gm, on=['vid', 'party']); loy = (l.f == (l['mean'] > .5).astype(int)).groupby(l.pid).mean()
    return out, meta, loy

def rows(people, out, loy, att):
    """people: iterable of (pid, name, party, sitting). Returns the list the build reads."""
    pc = lambda s, i: int(round(100 * s[i])) if s is not None and i in s.index else None
    res = []
    for i, n, p, sit in people:
        r = {'n': n, 'p': p, 'g': '', 'sit': int(sit), 'att': pc(att, i), 'loy': pc(loy, i)}
        for k in out: r[k] = pc(out[k]['mean'], i)
        res.append(r)
    res.sort(key=lambda r: (-r['sit'], r['n'])); return res
