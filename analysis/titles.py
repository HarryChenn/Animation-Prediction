"""Japanese and Chinese titles, and cover images, for the page."""
import json
import re
import unicodedata
from difflib import SequenceMatcher

import pandas as pd

# A cover's address on MyAnimeList; the page only keeps the part that differs.
COVER = r"^https://cdn\.myanimelist\.net/images/anime/(\d+/\d+)\.jpg$"
# Well-known titles missing from bangumi-data.
CHINESE = {48583: "进击的巨人 最终季 Part 2", 37521: "冰海战记"}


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


def covers(d):
    """The cover of each show, or "" where there is none or the show is tagged for nudity."""
    found = d["image_url"].str.extract(COVER)[0].fillna("")
    bare = d["content_rating"].fillna("").str.startswith(("R+", "Rx")) | d["genres"].map(lambda g: "Ecchi" in g)
    return found.where(~bare, "").tolist()
