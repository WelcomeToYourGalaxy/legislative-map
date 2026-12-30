# Officials and the legislative forecast

`officials/<ISO3>.json` holds, for one country: the members sitting now (`cur`), people recorded in an earlier
term who are not sitting now (`past`), people recorded as candidates since 2015 who are not sitting now (`cand`),
what V-Party says about each party (`parties`), and the forecast (`fc`). `officials/index.json` holds the totals
and the date each country's next election is due. The page reads these files when a country is opened and when
the Legislative Forecast button is pressed.

Rebuild:

    python3 -I tools/build_officials.py MEMBERS_DIR WORKDIR GLP.csv VDEM_ROUND5.csv [TODAY]

- `MEMBERS_DIR`: the full member files written by `legislature-src/tools/build_members.py` in the maps
  repository when it is given a fourth argument (sitting members from OpenSanctions and Wikidata, party ratings
  from V-Party).
- `WORKDIR`: `qiso.json` (Wikidata id to ISO3) and the files made by the fetch scripts here:
  `fetch_everypolitician.py` then `aggregate_everypolitician.py` (ep.json), `fetch_wikidata_missing.py` and
  `fetch_wikidata_missing_wide.py` (gap2.json, gap3.json), `fetch_wikidata_candidates.py` (cand.json),
  `fetch_wikipedia_lists.py` (wp.json: the people each Wikipedia list of members links to, read through the
  Wikidata query service). The scripts hold the paths they were run with; change them before a rerun.
- `GLP.csv`: the Global Leadership Project's by-person file.
- `VDEM_ROUND5.csv`: `legislature-src/data/vdem_2025_round5.csv` in the maps repository.
- `tools/data/next_elections.csv`: the date each next election is due, from Wikipedia's list of next general
  elections, read 28 December 2026. Refresh it by hand before a rebuild.

Limits. Names are matched by spelling. A list of sitting members exists for 151 countries; the others show the
latest earlier list. Candidates come from Wikidata and are deep only where volunteers entered them. Ratings are of
parties, not of members. The forecast states base rates from the record, not predictions.

## Ratings of individual members

`tools/rate_ep_members.py HTV_DIR OUT.json` scores every Member of the European Parliament on their own recorded
votes from the HowTheyVote.eu export (github.com/HowTheyVote/data, latest release). The rule is at the top of the
script. Put OUT.json in WORKDIR as `ep_ratings.json` and `build_officials.py` adds a `rated` block to each member
country's file. Other chambers need their own vote data and are added the same way.

`tools/rate_kr_members.py DIR OUT.json` does the same for South Korea's National Assembly from the public kna database
(github.com/kyusik-yang/kna, no key). Put OUT.json in WORKDIR as `ratings_kor.json`. It publishes loyalty only; the
reason is at the top of the script.

`tools/add_sitting_lists.py` (run at the end of a rebuild) fills places with no sitting list from
`tools/data/sitting_wikipedia.json`: names read from Wikipedia member tables with `tools/wikitables.py`, on the date
recorded in the file. Check those lists again after each place's next election.
`tools/data/sitting_official.json` holds a second batch (30 Dec 2026) read from parliaments' own websites and from
Wikipedia in other languages; North Macedonia's names are transliterated from Macedonian.
