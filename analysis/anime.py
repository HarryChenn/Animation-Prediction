"""Loading the two datasets and turning them into the study sample."""
import ast
import re

import numpy as np
import pandas as pd

FIRST_YEAR, LAST_YEAR = 2000, 2018
SOURCES = ["Original", "Manga", "Light novel", "Visual novel", "Game", "4-koma manga", "Web manga", "Novel"]
SEASON_WORDS = r"\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|final|season|part|stage|ii|iii|iv|v|vi|tv|s?\d+"
LATER_SEASON = re.compile(
    r"\b(?:2nd|3rd|[4-9]th|second|third|fourth|fifth|final) (?:season|stage)\b|\bseason [2-9]\b|\bs[2-9]\b|\bi{2,3}\b",
    re.IGNORECASE)


def load(anime_csv, details_csv):
    """Return (rows as shipped, one row per anime with format, source and studios added)."""
    raw = pd.read_csv(anime_csv)
    details = pd.read_csv(details_csv, usecols=["MAL_ID", "Type", "Source", "Studios", "Duration"]).rename(
        columns={"MAL_ID": "uid", "Type": "type", "Source": "source", "Studios": "studios", "Duration": "minutes"})
    details["minutes"] = details["minutes"].map(minutes)
    df = raw.drop_duplicates("uid").merge(details, on="uid", how="left")
    df["genres"] = df["genre"].map(lambda g: sorted(set(ast.literal_eval(g))) if isinstance(g, str) else [])
    df["studios"] = df["studios"].map(lambda s: [] if s in ("Unknown", None) or s != s else s.split(", "))
    df["date"] = pd.to_datetime(df["aired"].astype(str).str.split(" to ").str[0], errors="coerce", format="mixed")
    df["year"] = df["date"].dt.year
    df["log_members"] = np.log10(df["members"])
    df["sequel"] = sequels(df)
    return raw, df


def minutes(text):
    """'24 min. per ep.' -> 24, '1 hr. 5 min.' -> 65, 'Unknown' -> NaN"""
    found = re.findall(r"(\d+) (hr|min|sec)", str(text))
    return sum(int(n) * {"hr": 60, "min": 1, "sec": 1 / 60}[u] for n, u in found) if found else np.nan


def franchise(title):
    """A rough franchise name: the title before any subtitle, without season markers."""
    head = re.split(r"[:(]| - ", title.lower())[0]
    words = re.sub(rf"\b(?:{SEASON_WORDS})\b|[^\w\s]", " ", head).split()
    return " ".join(words[:4]) or title.lower()


def sequels(df):
    """1 if the title is marked as a later season or an earlier anime shares its franchise name."""
    main = df[df["type"].isin(["TV", "Movie", "OVA", "ONA"]) & df["date"].notna()].sort_values("date")
    later = main.groupby(main["title"].map(franchise)).cumcount() > 0
    marked = df["title"].str.contains(LATER_SEASON)
    return (later.reindex(df.index, fill_value=False) | marked).astype(int)


def sample(df):
    """TV anime 2000-2018 with a complete record, plus a count of what each rule removed.

    Unknown source or studio is not a neutral gap: nobody fills in the page of an
    obscure anime, so keeping those rows would let the model read popularity off
    the missing data.
    """
    steps, kept = [], df
    for name, rule in [
        ("TV series", lambda d: d["type"] == "TV"),
        (f"first aired {FIRST_YEAR}-{LAST_YEAR}", lambda d: d["year"].between(FIRST_YEAR, LAST_YEAR)),
        ("not for young children", lambda d: ~d["genres"].map(lambda g: "Kids" in g)),
        ("episodes of 15 minutes or more", lambda d: d["minutes"] >= 15),
        ("known source, studio and genre", lambda d: d["source"].ne("Unknown") & d["source"].notna()
            & d["studios"].map(bool) & d["genres"].map(bool)),
    ]:
        kept = kept[rule(kept)]
        steps.append({"rule": name, "left": len(kept)})
    kept = kept.sort_values(["date", "uid"]).reset_index(drop=True)
    kept["reach"] = kept["log_members"] - kept.groupby("year")["log_members"].transform("mean")
    kept["studio_record"] = studio_record(kept)
    return kept, steps


def studio_record(d, prior=5):
    """Average reach of a studio's titles from earlier years, pulled to 0 when there are few."""
    long = d[["year", "reach", "studios"]].explode("studios")
    history = {s: g[["year", "reach"]].to_numpy() for s, g in long.groupby("studios")}

    def one(year, studios):
        earlier = [history[s][history[s][:, 0] < year, 1] for s in studios]
        return float(np.mean([e.sum() / (len(e) + prior) for e in earlier]))
    return [one(y, s) for y, s in zip(d["year"], d["studios"])]


def features(d, min_titles=40):
    """Feature blocks known before a title airs, each a DataFrame."""
    counts = d["genres"].explode().value_counts()
    names = sorted(counts[counts >= min_titles].index)
    source = d["source"].where(d["source"].isin(SOURCES), "Other")
    return {
        "genre": pd.DataFrame({g: d["genres"].map(lambda x, g=g: float(g in x)) for g in names}),
        "source": pd.DataFrame({f"from {s.lower()}": (source == s).astype(float) for s in SOURCES[1:] + ["Other"]}),
        "studio": d[["studio_record"]].astype(float),
        "sequel": d[["sequel"]].astype(float),
    }


def original_rows(raw, low, high):
    """The rows the 2023 notebook really read for ranks low < r < high.

    It looped over popularity *values* and used each one as a row *number*:
        for i in df['popularity']: if i < 5000: group.append(df.synopsis[i])
    """
    ranks = raw["popularity"]
    return raw.iloc[ranks[(ranks > low) & (ranks < high)].tolist()]
