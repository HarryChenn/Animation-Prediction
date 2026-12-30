"""Fetch the names of anime in Chinese, Japanese and English from Wikidata (CC0), for the search on the page.

    python analysis/wikidata.py data/wikidata

`own.csv` holds the names of each anime, `series.csv` those of its series and of the work it is based on.
Both have the MyAnimeList id, the name and its language.
"""
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ADDRESS = "https://query.wikidata.org/sparql"
QUERY = """SELECT DISTINCT ?mal ?name (LANG(?name) AS ?lang) WHERE {
  ?anime wdt:P4086 ?mal . %s
  ?item rdfs:label|skos:altLabel ?name . FILTER(%s) }"""
ITEMS = {"own": "BIND(?anime AS ?item)", "series": "?anime wdt:P179|wdt:P144 ?item ."}
LANGUAGES = ['STRSTARTS(LANG(?name), "zh")', 'LANG(?name) = "ja"', 'LANG(?name) = "en"']


def ask(query):
    address = ADDRESS + "?" + urllib.parse.urlencode({"query": query})
    request = urllib.request.Request(address, headers={"Accept": "text/csv", "User-Agent": "anime-title-lookup/1.0"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return answer.read().decode("utf8").splitlines()


def main(folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name, item in ITEMS.items():
        parts = [ask(QUERY % (item, language)) for language in LANGUAGES]
        lines = parts[0][:1] + [line for part in parts for line in part[1:]]
        (Path(folder) / f"{name}.csv").write_text("\n".join(lines) + "\n", encoding="utf8")
        print(name, len(lines) - 1, "names")


if __name__ == "__main__":
    main(sys.argv[1])
