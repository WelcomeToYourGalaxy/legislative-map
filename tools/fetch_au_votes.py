"""Downloads Australian divisions, policies and people from the They Vote For You API (OpenAustralia Foundation).

  TVFY_API_KEY=... python3 fetch_au_votes.py DIR [SINCE]

The API needs a free key from an account at theyvoteforyou.org.au. The key is read from the environment and is
never written to disk. Writes DIR/people.json, DIR/policies/<id>.json and DIR/divisions/<id>.json.
The divisions list returns at most 100 rows a call, so it is asked for in two-week windows."""
import sys, os, json, time, datetime, urllib.request
D = sys.argv[1]; SINCE = sys.argv[2] if len(sys.argv) > 2 else '2022-05-21'; KEY = os.environ['TVFY_API_KEY']
B = 'https://theyvoteforyou.org.au/api/v1/'
def get(path, **q):
    q['key'] = KEY; url = B + path + '?' + '&'.join(f'{k}={v}' for k, v in q.items())
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'story-map-build/1.0'}), timeout=60) as r: time.sleep(.25); return json.load(r)
        except Exception:
            if n == 3: raise RuntimeError('failed: ' + path)      # the URL holds the key, so it is not shown
            time.sleep(5 * (n + 1))
def save(name, x):
    os.makedirs(os.path.dirname(f'{D}/{name}'), exist_ok=True); json.dump(x, open(f'{D}/{name}', 'w'))
save('people.json', get('people.json'))
for p in get('policies.json'): save(f"policies/{p['id']}.json", get(f"policies/{p['id']}.json"))
day = datetime.date.fromisoformat(SINCE); today = datetime.date.today()
while day <= today:
    end = min(day + datetime.timedelta(days=13), today)
    for house in ('representatives', 'senate'):
        for d in get('divisions.json', house=house, start_date=day, end_date=end):
            if not os.path.exists(f"{D}/divisions/{d['id']}.json"): save(f"divisions/{d['id']}.json", get(f"divisions/{d['id']}.json"))
    day = end + datetime.timedelta(days=1)
