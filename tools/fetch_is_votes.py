"""Downloads recorded votes of the Icelandic Althingi from its XML service (www.althingi.is/altext/xml).

  python3 fetch_is_votes.py DIR [FIRST_SESSION] [LAST_SESSION]

Writes DIR/votes_<session>.json: [{id, date, case, title, kind, rows: [[member id, name, vote]]}] for votes taken with the
voting system or by roll call, DIR/cases.json: {"session-case": [subject category names]} and
DIR/members.json: {member id: [[session, party, from, to]]}."""
import sys, os, re, json, time, urllib.request
D = sys.argv[1]; A = int(sys.argv[2]) if len(sys.argv) > 2 else 153; Z = int(sys.argv[3]) if len(sys.argv) > 3 else 158
B = 'https://www.althingi.is/altext/xml/'; os.makedirs(D, exist_ok=True)
def get(path):
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(B + path, headers={'User-Agent': 'story-map-build/1.0'}), timeout=60) as r: time.sleep(.2); return r.read().decode('utf-8', 'replace')
        except Exception as e:
            if n == 4: print('failed', path, e, flush=True); return ''
            time.sleep(5 * (n + 1))
def load(name, d): return json.load(open(f'{D}/{name}')) if os.path.exists(f'{D}/{name}') else d
cases = load('cases.json', {}); members = load('members.json', {})
for s in range(A, Z + 1):
    if os.path.exists(f'{D}/votes_{s}.json') and s < Z: continue
    out = []
    for b in re.split(r'(?=<atkvæðagreiðsla )', get(f'atkvaedagreidslur/?lthing={s}'))[1:]:
        if not re.search(r'<aðferð>(atkvæðagreiðslukerfi|nafnakall)', b): continue
        vid = re.search(r"atkvæðagreiðslunúmer='(\d+)'", b).group(1); case = re.search(r"málsnúmer='(\d+)'", b).group(1)
        x = get(f'atkvaedagreidslur/atkvaedagreidsla/?numer={vid}')
        rows = re.findall(r"<þingmaður id='(\d+)'><nafn>(.*?)</nafn><atkvæði>(.*?)</atkvæði>", x)
        t = re.search(r'<málsheiti>(.*?)</málsheiti>', b, re.S); k = re.search(r'<tegund[^>]*>(.*?)</tegund>', b, re.S); d = re.search(r'<tími>(.*?)</tími>', b)
        out.append({'id': vid, 'date': d.group(1)[:10] if d else '', 'case': f'{s}-{case}', 'title': t.group(1) if t else '', 'kind': k.group(1) if k else '', 'rows': rows})
        if f'{s}-{case}' not in cases:
            c = get(f'thingmalalisti/thingmal/?lthing={s}&malnr={case}'); cases[f'{s}-{case}'] = re.findall(r'<efnisflokkur id=\'\d+\'>\s*<heiti>(.*?)</heiti>', c)
    json.dump(out, open(f'{D}/votes_{s}.json', 'w'), ensure_ascii=False); json.dump(cases, open(f'{D}/cases.json', 'w'), ensure_ascii=False)
    print(s, len(out), flush=True)
    for pid in {r[0] for v in out for r in v['rows']} - set(members):
        x = get(f'thingmenn/thingmadur/thingseta/?nr={pid}')
        members[pid] = [[int(a), p, i, u] for a, p, i, u in re.findall(r"<þingseta>\s*<þing>(\d+)</þing>.*?<þingflokkur[^>]*>(.*?)</þingflokkur>.*?<inn>(.*?)</inn>(?:<út>(.*?)</út>)?", x, re.S)]
    json.dump(members, open(f'{D}/members.json', 'w'), ensure_ascii=False)
