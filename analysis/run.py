"""Rebuild results/results.json and the data inside docs/index.html.

python analysis/run.py data/kaggle/animes.csv data/studios/anime.csv
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from anime import LAST_YEAR, features, load, original_rows, sample, studio_record
from models import effects, predict, quality, studio_effects

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "results.json"
SITE = ROOT / "docs" / "index.html"


def r(x, digits=2):
    return round(float(x), digits)


def index_bug(raw):
    """How far the texts and links the 2023 notebook read were from what it meant to read."""
    popular = original_rows(raw, -1, 5000)["popularity"]
    top = original_rows(raw, -1, 200)
    read = raw.iloc[raw["popularity"].head(5).tolist()]
    return {
        "popular_texts": len(popular),
        "popular_right": int((popular < 5000).sum()),
        "popular_by_chance": r(100 * (raw["popularity"] < 5000).mean(), 0),
        "top200_distinct": int(top["uid"].nunique()),
        "top200_right": int((top.drop_duplicates("uid")["popularity"] < 200).sum()),
        "examples": [{"wanted": w, "rank": int(a), "read": t, "read_rank": int(b)} for w, a, t, b in
                     zip(raw["title"], raw["popularity"], read["title"], read["popularity"])],
    }


def factor_table(d, blocks):
    """Raw and adjusted audience ratios, and score differences, for every factor."""
    reach, reach_r2, _ = effects(d, blocks, "log_members")
    score, score_r2, _ = effects(d, blocks, "score")
    rows = []
    for kind, block in blocks.items():
        for name in block:
            row = {"factor": name, "kind": kind,
                   "ratio": [r(10 ** v) for v in reach[name]], "score": [r(v) for v in score[name]]}
            if kind != "studio":
                on = block[name] == 1
                # Sources are compared with original anime, everything else with all titles lacking it.
                rest = d["source"] == "Original" if kind == "source" else ~on
                row |= {"titles": int(on.sum()),
                        "raw_ratio": r(10 ** (d["reach"][on].mean() - d["reach"][rest].mean()))}
            rows.append(row)
    return {"rows": rows, "audience_r2": r(reach_r2), "score_r2": r(score_r2)}


def studio_table(d, blocks):
    others = {k: v for k, v in blocks.items() if k != "studio"}
    reach = studio_effects(d, effects(d, others, "log_members")[2])
    score = studio_effects(d, effects(d, others, "score")[2])
    return [{"studio": s, "titles": int(a["titles"]),
             "ratio": [r(10 ** (a["effect"] + k * a["sd"])) for k in (0, -1.96, 1.96)],
             "score": [r(score.loc[s, "effect"] + k * score.loc[s, "sd"]) for k in (0, -1.96, 1.96)]}
            for s, a in reach.sort_values("effect", ascending=False).iterrows()]


def prediction(d, blocks):
    p = predict(d, blocks)
    tested = d.assign(p=p).dropna(subset=["p"])
    level = d.groupby("year")["log_members"].mean()
    miss = tested["reach"] - tested["p"]
    synopsis = d["synopsis"].fillna("")
    leak = pd.DataFrame({"length": np.log1p(synopsis.str.len()),
                         "credit": synopsis.str.contains("MAL Rewrite").astype(float)})
    return {
        "all": quality(d, p),
        "alone": {k: quality(d, predict(d, {k: v})) for k, v in blocks.items()},
        "without": {k: quality(d, predict(d, {j: v for j, v in blocks.items() if j != k})) for k in blocks},
        "tags_counted": quality(d, predict(d, blocks, neutral_tags=False)),
        "synopsis_length_and_credit": quality(d, predict(d, {"leak": leak})),
        "by_year": {int(y): r(1 - ((g["reach"] - g["p"]) ** 2).sum() / (g["reach"] ** 2).sum())
                    for y, g in tested.groupby("year")},
        "miss_p10_p90": [r(miss.quantile(q), 3) for q in (.1, .9)],
        "titles": [[t, int(y), int(round(10 ** (e + level[y]), -2)), int(m)] for t, y, e, m in
                   zip(tested["title"], tested["year"], tested["p"], tested["members"])],
    }


def estimator(d, blocks):
    """Everything the page needs to add up an estimate for a made-up title."""
    fit, _, _ = effects(d, blocks, "log_members")
    coef = {k: r(v[0], 4) for k, v in fit.items()}
    counts = d["studios"].explode().value_counts()
    names = sorted(counts[counts >= 15].index, key=str.lower)
    new = pd.DataFrame({"year": LAST_YEAR + 1, "reach": 0.0, "studios": [[n] for n in names]})
    record = studio_record(pd.concat([d[["year", "reach", "studios"]], new], ignore_index=True))[-len(names):]
    last = d.loc[d["year"] == LAST_YEAR, "log_members"]
    return {
        "coef": coef,
        "genres": list(blocks["genre"]),
        "sources": list(blocks["source"]),
        "average": {k: r(sum(coef[c] * b[c].mean() for c in b), 4) for k, b in blocks.items()},
        "level": r(last.mean(), 4),
        "last_year_members": [int(10 ** last.quantile(q)) for q in np.linspace(0, 1, 101)],
        "studios": {n: r(v, 3) for n, v in zip(names, record)},
    }


def main(anime_csv, details_csv):
    raw, df = load(anime_csv, details_csv)
    d, steps = sample(df)
    blocks = features(d)
    credit = d["synopsis"].fillna("").str.contains("MAL Rewrite")
    tv = df[(df["type"] == "TV") & df["year"].between(2000, 2018)]
    kids = tv["genres"].map(lambda g: "Kids" in g)
    top = lambda c: set(d.nlargest(200, c)["uid"])
    result = {
        "sample": {
            "rows": len(raw), "anime": len(df), "steps": steps,
            "median_members_by_type": {t: int(m) for t, m in df.groupby("type")["members"].median().items()},
            "kids_tv_median": int(tv.loc[kids, "members"].median()),
            "other_tv_median": int(tv.loc[~kids, "members"].median()),
            "members_score_corr": r(d["log_members"].corr(d["score"], "spearman")),
            "top200_in_both": len(top("members") & top("score")),
            "sequels": int(d["sequel"].sum()),
            "credit_top_half": r(100 * credit[d["reach"] > d["reach"].median()].mean(), 0),
            "credit_bottom_half": r(100 * credit[d["reach"] <= d["reach"].median()].mean(), 0),
        },
        "index_bug": index_bug(raw),
        "factors": factor_table(d, blocks),
        "studios": studio_table(d, blocks),
        "prediction": prediction(d, blocks),
        "estimator": estimator(d, blocks),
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
