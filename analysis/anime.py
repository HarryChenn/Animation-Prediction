"""Loading, grouping and text cleaning shared by the analysis scripts."""
import ast
import re

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

GROUPS = ["popular", "middle", "obscure"]

# Credit lines that MyAnimeList appends to a synopsis. They say who wrote the
# text, not what the anime is about.
CREDITS = re.compile(
    r"\[\s*written by[^\]]*\]|\(\s*source\s*:[^)]*\)|\bsource\s*:\s*\S+\s*$",
    re.IGNORECASE,
)
# Words that describe the release or the listing instead of the story.
LISTING_WORDS = set(
    "anime manga episode episodes series season tv ova ona dvd blu ray bd volume "
    "special specials bundled included release released film movie short animation "
    "animated adaptation based original official video youtube channel com http "
    "https www mal rewrite written source ann anidb".split()
)
STOP = ENGLISH_STOP_WORDS | LISTING_WORDS


def group_of(popularity):
    """Popularity is a rank: 1 is the most popular title on the site."""
    if popularity < 5000:
        return "popular"
    if popularity < 10000:
        return "middle"
    return "obscure"


def load(path):
    """Return (raw rows as shipped, one clean row per anime)."""
    raw = pd.read_csv(path)
    df = raw.drop_duplicates("uid").copy()
    df = df[df["popularity"] > 0]
    df["group"] = df["popularity"].map(group_of)
    df["genres"] = df["genre"].map(lambda g: ast.literal_eval(g) if isinstance(g, str) else [])
    df["text"] = df["synopsis"].map(clean)
    return raw, df.reset_index(drop=True)


def clean(synopsis):
    if not isinstance(synopsis, str):
        return ""
    return re.sub(r"\s+", " ", CREDITS.sub(" ", synopsis)).strip()


def tokens(text):
    return [w for w in re.findall(r"[^\W\d_]{3,15}", text.lower()) if w not in STOP]


def original_rows(raw, low, high):
    """The rows the 2023 notebook really read for ranks low < r < high.

    It looped over popularity *values* and used each one as a row *number*:
        for i in df['popularity']: if i < 5000: group.append(df.synopsis[i])
    """
    ranks = raw["popularity"]
    return raw.iloc[ranks[(ranks > low) & (ranks < high)].tolist()]
