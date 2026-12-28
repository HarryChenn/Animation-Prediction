"""Loading the MyAnimeList snapshots and turning them into the study sample."""
import re

import numpy as np
import pandas as pd

FIRST_YEAR, LAST_YEAR = 2000, 2025
SOURCES = ["Original", "Shounen manga", "Seinen manga", "Shoujo or josei manga", "Web manga", "4-koma manga",
           "Light novel", "Novel", "Visual novel", "Game"]
# Tags that describe what happened after a title aired, or whom it is for rather than what it is.
NOT_A_GENRE = {"Award Winning", "Kids", "Shounen", "Seinen", "Shoujo", "Josei"}
SEASON_WORDS = r"\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|final|season|part|stage|ii|iii|iv|v|vi|tv|s?\d+"
LATER_SEASON = re.compile(
    r"\b(?:2nd|3rd|[4-9]th|second|third|fourth|fifth|final) (?:season|stage)\b|\bseason [2-9]\b|\bs[2-9]\b|\bi{2,3}\b",
    re.IGNORECASE)
# People and names whose earlier titles count as a track record. The number is how
# many average titles are mixed in, so that one early hit does not decide everything.
RECORDS = {"studios": 5, "franchise": .5, "creator": 1, "director": 2, "writer": 2, "cast": 3}


def load(info_csv, staff_csv, characters_csv, early_csv):
    """One row per anime. `members` is the count of June 2026, `members_2020` that of January 2020."""
    df = pd.read_csv(info_csv, low_memory=False).drop_duplicates("mal_id").set_index("mal_id")
    tags = [sorted({t for c in row for t in split(c)}) for row in zip(df["genres"], df["themes"], df["demographics"])]
    df["kids"] = ["Kids" in t for t in tags]
    df["genres"] = [[t for t in ts if t not in NOT_A_GENRE] for ts in tags]
    df["source"] = [source(s, split(d)) for s, d in zip(df["source"], df["demographics"])]
    df["studios"] = df["studios"].map(split)
    df["minutes"] = df["duration"].map(minutes)
    df["date"] = pd.to_datetime(df["aired_from"], errors="coerce")
    df["year"] = df["date"].dt.year
    df["sequel"] = sequels(df)
    df["franchise"] = df["title"].map(lambda t: [franchise(t)])

    staff = pd.read_csv(staff_csv, usecols=["mal_id", "person_id", "positions"]).drop_duplicates()
    jobs = staff["positions"].fillna("").map(lambda p: {j.strip() for j in re.split(r"[|,]", p)})
    for name, job in [("director", "Director"), ("writer", "Series Composition"), ("creator", "Original Creator")]:
        df[name] = people(staff[jobs.map(lambda j, job=job: job in j)], "person_id", df.index)
    voices = pd.read_csv(characters_csv, usecols=["mal_id", "role", "voice_actor_id", "voice_actor_language"])
    voices = voices[voices["role"].eq("Main") & voices["voice_actor_language"].eq("Japanese")]
    df["cast"] = people(voices.dropna().drop_duplicates(), "voice_actor_id", df.index)

    early = pd.read_csv(early_csv, usecols=["uid", "members"]).drop_duplicates("uid").set_index("uid")["members"]
    df["members_2020"] = early.reindex(df.index)
    return df.reset_index()


def split(text):
    return text.split("|") if isinstance(text, str) else []


def source(name, audience):
    """Manga is split by the readers it was printed for, which MyAnimeList files as a separate tag."""
    if name != "Manga":
        return name
    for group, label in [("Shounen", "Shounen manga"), ("Seinen", "Seinen manga"),
                         ("Shoujo", "Shoujo or josei manga"), ("Josei", "Shoujo or josei manga")]:
        if group in audience:
            return label
    return "Other"


def people(rows, column, index):
    found = rows.groupby("mal_id")[column].apply(list).reindex(index)
    return found.map(lambda v: v if isinstance(v, list) else [])


def minutes(text):
    """'24 min per ep' -> 24, '1 hr 5 min' -> 65, 'Unknown' -> NaN"""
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
    """TV anime with a complete record, plus a count of what each rule removed.

    Unknown source or studio is not a neutral gap: nobody fills in the page of an
    obscure anime, so keeping those rows would let the model read popularity off
    the missing data.
    """
    steps, kept = [], df
    for name, rule in [
        ("TV series", lambda d: d["type"] == "TV"),
        (f"first aired {FIRST_YEAR}–{LAST_YEAR}", lambda d: d["year"].between(FIRST_YEAR, LAST_YEAR)),
        ("not for young children", lambda d: ~d["kids"]),
        ("episodes of 15 minutes or more", lambda d: d["minutes"] >= 15),
        ("known source, studio and genre", lambda d: d["source"].ne("Unknown") & d["source"].notna()
            & d["studios"].map(bool) & d["genres"].map(bool)),
    ]:
        kept = kept[rule(kept)]
        steps.append({"rule": name, "left": len(kept)})
    kept = kept.sort_values(["date", "mal_id"]).reset_index(drop=True)
    kept["year"] = kept["year"].astype(int)
    # Reach is the size of the audience on a log scale, compared with other titles of the same year.
    kept["reach"] = compared(kept, "members")
    # The same for titles up to 2019 only: as counted in January 2020, and as counted now.
    kept["reach_2020"] = compared(kept, "members_2020").where(kept["year"] <= 2019)
    kept["reach_until_2019"] = kept["reach"].where(kept["year"] <= 2019)
    kept["log_members"] = np.log10(kept["members"].clip(lower=1))
    return kept, steps


def compared(d, members):
    size = np.log10(d[members].clip(lower=1))
    return size - size.groupby(d["year"]).transform("mean")


def track_record(d, column, reach="reach"):
    """Average reach of the earlier-year titles of each name in `column`, pulled to 0 when there are few.

    Titles whose `reach` is missing are not used, so with reach_2020 the record
    holds only what could be seen in January 2020.
    """
    prior = RECORDS[column]
    long = d[["year", reach, column]].explode(column).dropna()
    history = {k: g[["year", reach]].to_numpy() for k, g in long.groupby(column)}
    nothing = np.empty((0, 2))

    def one(year, names):
        earlier = [(h := history.get(n, nothing))[h[:, 0] < year, 1] for n in names]
        return float(np.mean([e.sum() / (len(e) + prior) for e in earlier])) if earlier else 0.0
    return [one(y, n) for y, n in zip(d["year"], d[column])]


def features(d, reach="reach", min_titles=60):
    """Feature blocks known before a title airs, each a DataFrame."""
    counts = d["genres"].explode().value_counts()
    names = sorted(counts[counts >= min_titles].index)
    kind = d["source"].where(d["source"].isin(SOURCES), "Other")
    record = {c: pd.Series(track_record(d, c, reach), index=d.index) for c in RECORDS}
    return {
        "genre": pd.DataFrame({g: d["genres"].map(lambda x, g=g: float(g in x)) for g in names}),
        "source": pd.DataFrame({f"from {s.lower()}": (kind == s).astype(float) for s in SOURCES[1:] + ["Other"]}
                               | {"creator record": record["creator"]}),
        "studio": pd.DataFrame({"studio record": record["studios"]}),
        "franchise": pd.DataFrame({"sequel": d["sequel"].astype(float), "franchise record": record["franchise"]}),
        "people": pd.DataFrame({f"{c} record": record[c] for c in ("director", "writer", "cast")}),
    }


def simple(blocks):
    """The four plain factors: genre, kind of source, studio record, sequel or not."""
    return {"genre": blocks["genre"], "source": blocks["source"].drop(columns="creator record"),
            "studio": blocks["studio"], "sequel": blocks["franchise"][["sequel"]]}
