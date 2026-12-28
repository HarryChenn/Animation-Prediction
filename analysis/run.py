"""Rebuild results/results.json, the source of every number on the site.

python analysis/run.py data/kaggle/animes.csv data/studios/anime.csv
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from anime import GROUPS, load, original_rows, tokens

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "results.json"
SITE = ROOT / "docs" / "index.html"
STRIP_GENRES = ["Harem", "School", "Shounen", "Action", "Comedy", "Music", "Kids"]
STRIP_BIN = 16


def index_bug(raw):
    """How far the text the notebook analysed was from the group it was labelled as."""
    spans = {"popular": (-1, 5000), "middle": (5000, 10000), "obscure": (10000, 10**9)}
    out = {}
    for name, (low, high) in spans.items():
        got = original_rows(raw, low, high)["popularity"]
        out[name] = {
            "texts_read": len(got),
            "in_right_group": int(((got > low) & (got < high)).sum()),
        }
    top = original_rows(raw, -1, 200)
    out["top200"] = {
        "links_read": len(top),
        "distinct": int(top["uid"].nunique()),
        "really_top200": int((top.drop_duplicates("uid")["popularity"] < 200).sum()),
    }
    read = raw.iloc[raw["popularity"].head(5).tolist()]
    out["examples"] = [
        {"wanted": w, "rank": int(r), "read": t, "read_rank": int(q)}
        for w, r, t, q in zip(raw["title"], raw["popularity"], read["title"], read["popularity"])]
    return out


def genres(df, min_titles=150):
    sizes = df["group"].value_counts()
    long = df[["uid", "group", "score", "genres"]].explode("genres").dropna(subset=["genres"])
    rows = []
    for genre, part in long.groupby("genres"):
        if len(part) < min_titles:
            continue
        n = part["group"].value_counts()
        rows.append({
            "genre": genre,
            "titles": len(part),
            "median_score": round(float(part["score"].median()), 2),
            **{g: round(100 * n.get(g, 0) / sizes[g], 1) for g in GROUPS},
            "popular_rate": round(100 * n.get("popular", 0) / len(part), 1),
        })
    return sorted(rows, key=lambda r: -r["popular_rate"])


def strips(df):
    """Titles per 16 ranks for a few genres, one base-36 digit per bin, for the opening chart."""
    n_bins = int(df["popularity"].max()) // STRIP_BIN + 1
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = {}
    for genre in STRIP_GENRES:
        ranks = df.loc[df["genres"].map(lambda g: genre in g), "popularity"]
        n = np.bincount(ranks // STRIP_BIN, minlength=n_bins)
        out[genre] = "".join(digits[min(c, 35)] for c in n)
    return {"bin": STRIP_BIN, "last_rank": int(df["popularity"].max()), "genres": out}


def distinctive_words(df, top=15, prior=500):
    """Log-odds with an informative Dirichlet prior (Monroe et al., 2008).

    Each synopsis counts a word once, so one long text cannot carry a word.
    """
    counts = {g: Counter() for g in GROUPS}
    for g, text in zip(df["group"], df["text"]):
        counts[g].update(set(tokens(text)))
    sizes = df["group"].value_counts()
    total = sum(counts.values(), Counter())
    vocab = [w for w, c in total.items() if c >= 40]
    grand = sum(total[w] for w in vocab)
    out = {}
    for g in GROUPS:
        n_in = sum(counts[g][w] for w in vocab)
        n_out = grand - n_in
        scored = []
        for w in vocab:
            a = prior * total[w] / grand
            y, z = counts[g][w] + a, total[w] - counts[g][w] + a
            delta = np.log(y / (n_in + prior - y)) - np.log(z / (n_out + prior - z))
            scored.append((float(delta / np.sqrt(1 / y + 1 / z)), w))
        scored.sort(reverse=True)
        out[g] = [{"word": w, "z": round(z, 1), "share": {
            h: round(100 * counts[h][w] / sizes[h], 1) for h in GROUPS}} for z, w in scored[:top]]
    return out


def studios(df, path, min_top=5):
    """Studios with at least `min_top` of the 200 most popular titles, and their whole catalogue.

    The first dataset has no studio column; this one is the same site a few months later.
    A co-production counts once for each of its studios.
    """
    s = pd.read_csv(path, usecols=["MAL_ID", "Studios"]).rename(columns={"MAL_ID": "uid"})
    s = s[s["Studios"] != "Unknown"]
    s = s.assign(studio=s["Studios"].str.split(", ")).explode("studio")
    m = df.merge(s[["uid", "studio"]], on="uid")
    top = m[m["popularity"] <= 200]["studio"].value_counts()
    rows = []
    for name in top[top >= min_top].index:
        part = m[m["studio"] == name]
        q = part["score"].quantile([.1, .5, .9]).round(2).tolist()
        rows.append({
            "studio": name, "titles": len(part), "top200": int(top[name]),
            "popular_rate": round(100 * float((part["group"] == "popular").mean()), 1),
            "score_p10": q[0], "median_score": q[1], "score_p90": q[2],
        })
    return {
        "anime_with_studio": int(m["uid"].nunique()),
        "top200_titles": int((df["popularity"] <= 200).sum()),
        "top200_with_studio": int(m[m["popularity"] <= 200]["uid"].nunique()),
        "studios_in_top200": len(top),
        "median_score_with_studio": round(float(m.drop_duplicates("uid")["score"].median()), 2),
        "popular_rate_with_studio": round(
            100 * float((m.drop_duplicates("uid")["group"] == "popular").mean()), 1),
        "rows": sorted(rows, key=lambda r: (-r["top200"], -r["popular_rate"])),
    }


def readme_questions(df):
    """The two follow-up questions the 2023 README asked about genres."""
    has = {g: df["genres"].map(lambda x, g=g: g in x) for g in ("Action", "School")}
    rated = df.dropna(subset=["score"])
    known = df.dropna(subset=["episodes"])
    split = lambda frame, mask, f: {
        "with": f(frame[mask.loc[frame.index]]), "without": f(frame[~mask.loc[frame.index]])}
    score = lambda x: round(float(x["score"].median()), 2)
    long_run = lambda x: round(100 * float((x["episodes"] >= 10).mean()), 1)
    return {
        "action_score": {"all": split(rated, has["Action"], score), **{
            g: split(rated[rated["group"] == g], has["Action"], score) for g in GROUPS}},
        "school_10_episodes": {"all": split(known, has["School"], long_run), **{
            g: split(known[known["group"] == g], has["School"], long_run) for g in GROUPS}},
    }


def main(anime_csv, studio_csv):
    raw, df = load(anime_csv)
    result = {
        "data": {
            "rows": len(raw), "duplicates": int(raw.duplicated("uid").sum()), "anime": len(df),
            "groups": {g: int((df["group"] == g).sum()) for g in GROUPS},
            "no_synopsis": {g: round(100 * float((df.loc[df["group"] == g, "text"] == "").mean()), 1) for g in GROUPS},
            "credit_line": round(100 * float(raw["synopsis"].astype(str).str.contains(
                r"written by|source\s*:", case=False, regex=True).mean()), 1),
            "median_words": {g: int(df.loc[(df["group"] == g) & (df["text"] != ""), "text"].str.split().str.len().median()) for g in GROUPS},
            "median_score": {g: round(float(df.loc[df["group"] == g, "score"].median()), 2) for g in GROUPS},
        },
        "index_bug": index_bug(raw),
        "genres": genres(df),
        "strips": strips(df),
        "words": distinctive_words(df),
        "questions": readme_questions(df),
        "studios": studios(df, studio_csv),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print("wrote", OUT)
    if SITE.exists():
        # The page carries its data inline so that it also opens straight from disk.
        inline = json.dumps(result, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        page = re.sub(r'(<script type="application/json" id="data">).*?(</script>)',
                      lambda m: m[1] + inline + m[2], SITE.read_text(), flags=re.DOTALL)
        SITE.write_text(page)
        print("wrote", SITE)


if __name__ == "__main__":
    main(*sys.argv[1:])
