#!/usr/bin/env python3
"""Keeps the election dates in forecast/ current.

Reads Wikipedia's "List of next general elections" (the same list the dates were first taken
from) and writes, for every country that has a file in forecast/:
  fc.term  length of a term of the legislature, in years
  fc.last  [date of the last election to the legislature, "wiki"]
  fc.next  ["Election to the legislature", date it is due, title of its Wikipedia article or ""]
and the same dates into forecast/index.json, with the day the list was read.

A date is "YYYY-MM-DD" or, where the list gives only a month, "YYYY-MM".
Nothing is written if the list cannot be read or looks wrong, so a bad day leaves the files as
they were. Run by .github/workflows/forecast.yml; can also be run by hand: python3 forecast_update.py
"""
import datetime, json, os, re, sys, unicodedata, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FC = os.path.join(HERE, "forecast")
PAGE = "List_of_next_general_elections"
URLS = ["https://en.wikipedia.org/w/index.php?title=" + PAGE + "&action=raw",
        "https://en.wikipedia.org/w/api.php?action=parse&page=" + PAGE + "&prop=wikitext&formatversion=2&format=json"]
UA = "WelcomeToYourGalaxy-legislative-map/1.0 (https://github.com/WelcomeToYourGalaxy/legislative-map)"
LABEL = "Election to the legislature"
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
# the list's name for a country, where it differs from the name in forecast/index.json
ALIAS = {"cape verde": ["CPV"], "ivory coast": ["CIV"], "czech republic": ["CZE"], "micronesia": ["FSM"],
         "myanmar": ["MMR"], "vatican city": ["VAT"], "kosovo": ["XKX", "XKS"], "east timor": ["TLS"],
         "sao tome and principe": ["STP"], "gambia": ["GMB"], "bahamas": ["BHS"], "swaziland": ["SWZ"],
         "macedonia": ["MKD"], "burma": ["MMR"], "cabo verde": ["CPV"], "czechia": ["CZE"],
         "federated states of micronesia": ["FSM"], "congo": ["COG"], "dr congo": ["COD"],
         "turkiye": ["TUR"], "cote d'ivoire": ["CIV"], "holy see": ["VAT"]}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", " ", s).replace("&", " and ")
    s = re.sub(r"[^a-z' -]", " ", s)
    s = re.sub(r"^\s*the\s+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def date(s):
    """'2 Jul 2026' -> '2026-07-02'; 'Jul 2031' -> '2031-07'; anything else -> None."""
    m = re.match(r"^\s*(?:(\d{1,2})\s+)?([A-Za-z]{3})[a-z]*\.?\s+(\d{4})\s*$", s or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    d = "%s-%02d" % (m.group(3), MONTHS[m.group(2).lower()])
    return d + "-%02d" % int(m.group(1)) if m.group(1) else d


def cell(c):
    """One table cell -> (date or None, article title or '', plain text)."""
    c = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", c, flags=re.S)
    dts = re.search(r"\{\{\s*dts\s*\|([^}]*)\}\}", c, flags=re.I)
    link = re.search(r"\[\[([^\]|#]+)", c)
    plain = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"\{\{[^}]*\}\}", " ", c)).strip()
    return (date(dts.group(1)) if dts else None, link.group(1).strip() if link else "", plain)


def parse(text):
    """The list's tables -> {country: {term, last, next, title, open}} for the legislature."""
    out = {}
    for row in re.split(r"\n\|-[^\n]*", text):
        m = re.search(r"\{\{\s*flag(?:country|icon)?\s*\|\s*([^}|]+)", row, flags=re.I)
        if not m:
            continue
        cells = []
        for line in row.split("\n"):
            line = line.strip()
            if not line.startswith("|") or line.startswith("|}") or line.startswith("|+"):
                continue
            cells.extend(x.strip() for x in re.split(r"\|\|", line[1:]))
        k = next((i for i, c in enumerate(cells) if re.search(r"\{\{\s*flag", c, flags=re.I)), None)
        if k is None:
            continue
        rest = cells[k + 1:]
        r = {"term": None, "last": None, "next": None, "title": "", "open": False}
        if rest and not re.match(r"colspan\s*=\s*\"?3", rest[0]) and len(rest) >= 3:
            t = re.match(r"^\s*(\d+(?:\.\d+)?)\s*$", rest[0])
            if t:
                r["term"] = float(t.group(1)) if "." in t.group(1) else int(t.group(1))
            r["last"] = cell(rest[1])[0]
            nx = cell(rest[2])
            r["next"], r["title"] = nx[0], (nx[1] if nx[0] else "")
            r["open"] = nx[0] is None and nx[2].lower().startswith("next")
        out[m.group(1).strip()] = r
    return out


def fetch():
    last = None
    for u in URLS:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8")
            if u.endswith("format=json"):
                raw = json.loads(raw)["parse"]["wikitext"]
            if "wikitable" in raw:
                return raw
        except Exception as e:  # try the next address
            last = e
    raise SystemExit("The list could not be read: %s" % last)


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def main(text=None, today=None):
    rows = parse(text if text is not None else fetch())
    dated = sum(1 for r in rows.values() if r["next"])
    if len(rows) < 150 or dated < 120:
        raise SystemExit("The list looks wrong (%d countries, %d with a date). Nothing written." % (len(rows), dated))
    ix_path = os.path.join(FC, "index.json")
    ix = json.load(open(ix_path, encoding="utf-8"))
    by = {}
    for iso, v in ix["c"].items():
        by.setdefault(norm(v.get("n") or ""), []).append(iso)
    changed, missed = [], []
    for name, r in sorted(rows.items()):
        isos = ALIAS.get(norm(name)) or by.get(norm(name)) or []
        isos = [i for i in isos if i in ix["c"]]
        if not isos:
            missed.append(name)
            continue
        for iso in isos:
            p = os.path.join(FC, iso + ".json")
            if not os.path.exists(p):
                continue
            d = json.load(open(p, encoding="utf-8"))
            fc = d.setdefault("fc", {})
            before = json.dumps(fc, sort_keys=True)
            if r["term"]:
                fc["term"] = r["term"]
            if r["last"]:
                fc["last"] = [r["last"], "wiki"]
            if r["next"]:
                fc["next"] = [LABEL, r["next"]] + ([r["title"]] if r["title"] else [])
            elif r["open"] or r["term"] is None:
                fc.pop("next", None)      # the list gives no date: none is shown
            if json.dumps(fc, sort_keys=True) != before:
                dump(p, d)
                changed.append(iso)
            c = ix["c"][iso]
            c["next"] = fc.get("next")
            if fc.get("last"):
                c["last"] = fc["last"]
            if fc.get("term"):
                c["term"] = fc["term"]
    day = (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat()
    ix["checked"] = day
    if changed or "built" not in ix:
        ix["built"] = day
    dump(ix_path, ix)
    print("%d countries in the list, %d with a date. %d files changed: %s" % (len(rows), dated, len(changed), " ".join(changed) or "none"))
    if missed:
        print("In the list but with no file here: " + "; ".join(missed))
    return changed


if __name__ == "__main__":
    main(open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else None)
