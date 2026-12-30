"""Japanese and Chinese titles, and cover images, for the page."""
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

# A cover's address on MyAnimeList; the page only keeps the part that differs.
COVER = r"^https://cdn\.myanimelist\.net/images/anime/(\d+/\d+)\.jpg$"
# Well-known titles missing from bangumi-data.
CHINESE = {48583: "进击的巨人 最终季 Part 2", 37521: "冰海战记", 11741: "Fate/Zero 第二季", 19363: "银之匙 第二季",
           38959: "君主·埃尔梅罗二世事件簿 魔眼收集列车", 2158: "奔向地球"}
# Short forms in daily use that cannot be read off a title.
NICKNAMES = {9253: "石头门", 31240: "Re0", 6213: "炮姐|超炮", 35507: "实教|よう実", 30831: "素晴|このすば", 28121: "地错"}
# Time slots on television that Wikidata lists as series.
SLOTS = {"noitamina", "ノイタミナ", "サンデーアニメ劇場", "衛星アニメ劇場", "衛星動畫劇場"}
# Characters that translators use for the same word.
SAME = {"姊": "姐", "妳": "你"}
# What Wikidata adds to tell entries apart.
REMARK = (r",? season \d+$|\s*[(（][^()（）]*(?:anime|manga|novel|series|season|film|動畫|动画|アニメ|漫畫|漫画|小說|小说|電視|电视|第.季)"
          r"[^()（）]*[)）]$")


def plain(title):
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", title).lower())


def by_id(items):
    """{MyAnimeList id: the bangumi-data items that name it}."""
    out = {}
    for item in items:
        for site in item["sites"]:
            if site["site"] == "mal":
                out.setdefault(str(site["id"]), []).append(item)
    return out


def pick(mal_id, english, japanese, items):
    """(Japanese, Chinese) title of a show, given the bangumi-data items under its id."""
    japanese = japanese if isinstance(japanese, str) else ""
    item = max(items, key=lambda i: SequenceMatcher(None, plain(i["title"]), plain(japanese)).ratio(), default=None)
    # MyAnimeList often leaves out the season in Japanese, bangumi-data does not.
    if item and (not japanese or plain(item["title"]).startswith(plain(japanese))):
        japanese = item["title"].replace("(第", " (第")
    japanese = japanese or english
    chinese = CHINESE.get(mal_id) or ((item and item["titleTranslate"].get("zh-Hans")) or [None])[0]
    kana = re.search(r"[\u3040-\u30ff]", japanese)
    return japanese, chinese or (english if kana else japanese)


def native_titles(shows, info_csv, bangumi_json):
    """[(Japanese, Chinese)] for a frame with `mal_id` and the title shown in English, `shown`."""
    info = pd.read_csv(info_csv, usecols=["mal_id", "title_japanese"]).drop_duplicates("mal_id")
    japanese = info.set_index("mal_id")["title_japanese"]
    with open(bangumi_json, encoding="utf8") as f:
        items = by_id(json.load(f)["items"])
    return [pick(m, t, japanese.get(m), items.get(str(m), [])) for m, t in zip(shows["mal_id"], shows["shown"])]


def regional():
    """{character: its form in mainland China} for characters written differently in Taiwan, Hong Kong or Japan."""
    import opencc
    japanese = {}
    for line in (Path(opencc.__file__).parent / "dictionary" / "JPVariants.txt").read_text(encoding="utf8").splitlines():
        old, new = line.split("\t")
        japanese.setdefault(new.split()[0], old)
    simplify = opencc.OpenCC("t2s").convert
    form = {c: SAME.get(s, s) for c in map(chr, range(0x3400, 0xA000)) for s in [simplify(japanese.get(c, c))]}
    return {c: s for c, s in form.items() if c != s and len(s) == 1}


def same_characters(text, form):
    """Two strings, place by place: the characters of `form` that matter for finding something in `text`, and theirs."""
    used = {form.get(c, c) for c in text}
    return ["".join(p) for p in zip(*sorted((c, s) for c, s in form.items() if s in used))]


def wikidata_names(csv):
    """{MyAnimeList id: names}, without remarks such as "(season 1)"."""
    names = pd.read_csv(csv, dtype=str).dropna()
    names["name"] = names["name"].str.replace(REMARK, "", regex=True).str.strip()
    names = names[names["name"].str.len().between(1, 60) & ~names["name"].str.lower().isin(SLOTS)]
    names = names.drop_duplicates(["mal", "name"])
    return names.groupby("mal")["name"].apply(list).to_dict()


def other_names(shows, info_csv, bangumi_json, wikidata, form):
    """Every further name of each show, for the search: translations, synonyms and short forms.

    `shows` has `mal_id` and `known`, the names the page already has. The names are joined by "|"; after "||" come
    those of the whole series. Of names that differ only in regional characters, the simplified one stays.
    """
    columns = ["title", "title_english", "title_japanese", "title_synonyms"]
    info = pd.read_csv(info_csv, usecols=["mal_id", *columns]).drop_duplicates("mal_id").set_index("mal_id")
    info = info.reindex(shows["mal_id"])[columns].fillna("").agg("|".join, axis=1)
    with open(bangumi_json, encoding="utf8") as f:
        items = by_id(json.load(f)["items"])
    own, series = (wikidata_names(Path(wikidata) / f"{n}.csv") for n in ("own", "series"))
    key = lambda name: plain("".join(form.get(c, c) for c in name))
    out = []
    for mal_id, known, names in zip(shows["mal_id"], shows["known"], info):
        names = names.split("|") + NICKNAMES.get(mal_id, "").split("|")
        for item in items.get(str(mal_id), []):
            names += [item["title"], *(t for ts in item["titleTranslate"].values() for t in ts)]
        seen, parts = {"", *map(key, known)}, []
        for group in (names + own.get(str(mal_id), []), series.get(str(mal_id), [])):
            fresh = {}
            for n in (n.replace("|", "/").strip() for n in group):
                if key(n) not in seen and (key(n) not in fresh or key(n) == plain(n) != plain(fresh[key(n)])):
                    fresh[key(n)] = n
            seen |= set(fresh)
            parts.append("|".join(fresh.values()))
        out.append("||".join(parts).removesuffix("||"))
    return out


def covers(d):
    """The cover of each show, or "" where there is none or the show is tagged for nudity."""
    found = d["image_url"].str.extract(COVER)[0].fillna("")
    bare = d["content_rating"].fillna("").str.startswith(("R+", "Rx")) | d["genres"].map(lambda g: "Ecchi" in g)
    return found.where(~bare, "").tolist()
