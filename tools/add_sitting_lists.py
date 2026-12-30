"""Adds the sitting members in data/sitting_wikipedia.json and data/sitting_official.json to officials/<ISO3>.json for places that have no sitting list.

  python3 -I add_sitting_lists.py

The names were read from member tables on Wikipedia and from parliaments' own websites (the page of each list is
recorded beside it). A place that
already has a sitting list is left alone. A person added as sitting is taken off the earlier and candidate lists.
build_officials.py runs this at the end of a rebuild."""
import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OFF = os.path.join(ROOT, 'officials')

def key(name):      # the same matching by spelling that build_officials.py uses
    f = re.sub(r'[^a-z0-9 ]', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(name).lower()) if not unicodedata.combining(c)))
    return ' '.join(sorted(w for w in f.split() if len(w) > 1))

def load(p): return json.load(open(p, encoding='utf8'))
def dump(x, p): json.dump(x, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

lists = load(os.path.join(ROOT, 'tools', 'data', 'sitting_wikipedia.json'))
lists.update(load(os.path.join(ROOT, 'tools', 'data', 'sitting_official.json')))
WIKI = set(load(os.path.join(ROOT, 'tools', 'data', 'sitting_wikipedia.json')))
index = load(os.path.join(OFF, 'index.json'))
for iso, x in lists.items():
    path = os.path.join(OFF, iso + '.json'); d = load(path)
    if d['cur']: continue
    at = {p['n']: i for i, p in enumerate(d['parties'])}; members = []
    for name, party in x['m']:
        if party and party not in at: at[party] = len(d['parties']); d['parties'].append({'n': party})
        members.append([name, at.get(party, -1)])
    d['cur'] = [{'l': x['l'], 'src': 'wl' if x['page'].startswith('Wikipedia') or iso in WIKI else 'of', 'm': sorted(members, key=lambda m: key(m[0]))}]
    now = {key(m[0]) for m in members} - {''}
    for part in ('past', 'cand'):
        for p in d[part]: p['m'] = [m for m in p['m'] if key(m[0]) not in now]
        d[part] = [p for p in d[part] if p['m']]
    dump(d, path)
    c = index['c'][iso]; before = (c['past'], c['cand'])
    c['cur'] = len(members); c['past'] = sum(len(p['m']) for p in d['past']); c['cand'] = sum(len(p['m']) for p in d['cand'])
    index['current'] += c['cur']; index['earlier'] += c['past'] - before[0]; index['candidates'] += c['cand'] - before[1]
    index['countries_current'] += 1
dump(index, os.path.join(OFF, 'index.json'))
print('current', index['current'], 'places with a sitting list', index['countries_current'])
