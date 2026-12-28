"""Downloads Bundestag roll-call votes from abgeordnetenwatch.de's API (CC0): polls of the given parliament periods,
with their topics, and every member's vote.   python3 -I fetch_de_votes.py OUTDIR 132 161"""
import sys, json, os, time, urllib.request
OUT = sys.argv[1]; PERIODS = sys.argv[2:]; os.makedirs(OUT, exist_ok=True)
def get(u):
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request('https://api.abgeordnetenwatch.de/api/v2/' + u, headers={'User-Agent': 'story-map-build/1.0'}), timeout=120))
        except Exception as e: time.sleep(5 * (t + 1))
    raise SystemExit('failed ' + u)
def all_(u):
    rows = []; start = 0
    while True:
        d = get(u + ('&' if '?' in u else '?') + f'range_start={start}&range_end=1000'); rows += d['data']
        start += len(d['data'])
        if not d['data'] or start >= d['meta']['result']['total']: return rows
polls = []
for p in PERIODS: polls += [dict(id=x['id'], label=x['label'], date=x.get('field_poll_date'), period=int(p), topics=[t['id'] for t in (x.get('field_topics') or [])]) for x in all_(f'polls?field_legislature={p}')]
json.dump(polls, open(OUT + '/polls.json', 'w'), ensure_ascii=False); print('polls', len(polls), flush=True)
for i, p in enumerate(polls):
    f = f"{OUT}/v{p['id']}.json"
    if os.path.exists(f): continue
    v = [[x['mandate']['id'], x['mandate']['label'], x['vote'], (x.get('fraction') or {}).get('label', '')] for x in all_(f"votes?poll={p['id']}")]
    json.dump(v, open(f, 'w'), ensure_ascii=False); time.sleep(0.2)
    if i % 25 == 0: print(i, len(v), flush=True)
print('done', flush=True)
