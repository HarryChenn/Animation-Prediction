"""Rebuild results/results.json and the data behind the page, docs/data.js, docs/names.js, docs/shows.js and docs/search.js.

python analysis/run.py data/2026 data/kaggle/animes.csv data/bangumi/data.json data/wikidata
"""
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from anime import LAST_YEAR, features, load, sample, simple, track_record
from models import effects, forecast, quality, r_squared, rolling, rolling_parts, studio_effects
from stories import examples, leaders, other_factors, score_forecast, sequels, studio_history, workload
from titles import covers, native_titles, other_names, regional, same_characters

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "results.json"
SITE_DATA = ROOT / "docs" / "data.js"
SITE_NAMES = ROOT / "docs" / "names.js"
SITE_SHOWS = ROOT / "docs" / "shows.js"
SITE_SEARCH = ROOT / "docs" / "search.js"
LOGOS = ROOT / "docs" / "logos"
# Shows pictured on the front page, by MyAnimeList id.
FRONT = {"hits": [1535, 11757, 1575], "studios": [38000, 38691, 270], "quality": [30276, 34134, 52807]}
PERIODS = [(2000, 2009), (2010, 2019), (2020, 2025)]


def r(x, digits=2):
    return round(float(x), digits)


def factor_table(d, blocks):
    """Raw and adjusted audience ratios, and score differences, for every factor."""
    reach, reach_r2, _ = effects(d, blocks, "log_members")
    rated = d["score"].notna()
    score, score_r2, _ = effects(d[rated], {k: b[rated] for k, b in blocks.items()}, "score")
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
    return {"rows": rows, "audience_r2": r(reach_r2), "score_r2": r(score_r2), "rated": int(rated.sum())}


def change(d, blocks):
    """How common each kind of source was in each period, and what it was worth then."""
    kinds = blocks["source"]
    out = []
    for a, b in PERIODS:
        when = d["year"].between(a, b)
        fit, _, _ = effects(d[when], {k: x[when] for k, x in blocks.items()}, "log_members")
        share = kinds[when].mean()
        out.append({"period": f"{a}–{b}", "titles": int(when.sum()),
                    "share": {"original": r(100 * (1 - share.sum()), 1)} | {k: r(100 * v, 1) for k, v in share.items()},
                    "ratio": {k: [r(10 ** v) for v in fit[k]] for k in kinds}})
    return out


def studio_table(d, blocks):
    others = {k: v for k, v in blocks.items() if k != "studio"}
    reach = studio_effects(d, effects(d, others, "log_members")[2])
    long = d.explode("studios")
    best = long.sort_values("members", ascending=False).groupby("studios").first()
    recent = long[long["year"] >= 2020].groupby("studios").size()
    return [{"studio": s, "titles": int(a["titles"]), "since_2020": int(recent.get(s, 0)),
             "ratio": [r(10 ** (a["effect"] + k * a["sd"])) for k in (0, -1.96, 1.96)],
             "best": name(best.loc[s]), "best_id": int(best.loc[s, "mal_id"])}
            for s, a in reach.sort_values("effect", ascending=False).iterrows()]


def name(row):
    return row["title_english"] if isinstance(row["title_english"], str) else row["title"]


def prediction(d, frozen, current):
    """`frozen` blocks know only January 2020, `current` blocks all earlier years as counted in 2026."""
    parts = forecast(d, frozen)
    p = parts.sum(axis=1)
    new = d.loc[p.index]
    level = d.groupby("year")["log_members"].mean()
    hindsight = forecast(d, features(d, "reach_until_2019"), "reach_until_2019").sum(axis=1)
    each_year = rolling(d, current)
    plain = forecast(d, simple(frozen)).sum(axis=1)
    synopsis = d["synopsis"].fillna("")
    leak = {"leak": pd.DataFrame({"length": np.log1p(synopsis.str.len()),
                                  "credit": synopsis.str.contains("MAL Rewrite").astype(float)})}
    by_year = lambda q: {int(y): r(r_squared(g)) for y, g in d.assign(p=q).dropna(subset=["p"]).groupby("year")}
    first = new["sequel"] == 0
    studios = new["studios"].map(lambda s: s[0])
    miss = new["reach"] - plain
    return {
        "learned_from": int((d["year"].le(2019) & d["reach_2020"].notna()).sum()),
        "all": quality(d, p),
        "first_entries": quality(d, p[first]), "sequels": quality(d, p[~first]),
        "same_titles_counted_in_2026": quality(d, hindsight),
        "alone": {k: quality(d, forecast(d, {k: v}).sum(axis=1)) for k, v in frozen.items()},
        "without": {k: quality(d, forecast(d, {j: v for j, v in frozen.items() if j != k}).sum(axis=1))
                    for k in frozen},
        "simple": quality(d, plain),
        "synopsis_length_and_credit": quality(d, forecast(d, leak).sum(axis=1)),
        "by_year": by_year(p),
        "retrained_yearly": quality(d, each_year), "retrained_by_year": by_year(each_year),
        "retrained_same_titles": quality(d, each_year[p.index]),
        "simple_miss_p10_p90": [r(miss.quantile(q), 3) for q in (.1, .9)],
        "parts": list(parts),
        "titles": rows(new, parts, level),
    }


def rows(d, parts, level):
    """Title, Japanese title if different, year, source, studio, predicted, actual, parts in log10 x 100.

    A show without a forecast has no parts, and the average of its year in place of the prediction.
    """
    out = []
    for i, s in d.iterrows():
        ps = parts.loc[i] if i in parts.index else []
        out.append([name(s), s["title"] if s["title"] != name(s) else "", int(s["year"]), s["source"], s["studios"][0],
                    int(float(f"{10 ** (sum(ps) + level[s['year']]):.3g}")), int(s["members"]),
                    *[int(round(100 * v)) for v in ps]])
    return out


def estimator(d, blocks):
    """Everything the page needs to add up an estimate for a made-up title."""
    fit, _, _ = effects(d, blocks, "log_members")
    coef = {k: r(v[0], 4) for k, v in fit.items()}
    counts = d["studios"].explode().value_counts()
    names = sorted(counts[counts >= 15].index, key=str.lower)
    new = pd.DataFrame({"year": LAST_YEAR + 1, "reach": 0.0, "studios": [[n] for n in names]})
    record = track_record(pd.concat([d[["year", "reach", "studios"]], new], ignore_index=True), "studios")[-len(names):]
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


def logos(studios):
    """{studio: image} from the file in docs/logos, or else its address on Wikimedia Commons."""
    files = {f.stem: "logos/" + f.name for f in LOGOS.glob("*.*") if f.suffix != ".csv"}
    slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    with open(LOGOS / "sources.csv", encoding="utf8") as f:
        remote = {row["studio"]: row["image"] for row in csv.DictReader(f)}
    return {s: files.get(slug(s)) or remote[s] for s in studios if slug(s) in files or s in remote}


def names(d, result, info_csv, bangumi_json):
    """[Japanese, Chinese] titles of the shows in the forecast and of each studio's best show, in page order,
    their covers, and the shows that stand for a finding: [title, Japanese, Chinese, cover, year, score]."""
    new = d[d["year"] > 2019]
    new = pd.DataFrame({"mal_id": new["mal_id"], "shown": new.apply(name, axis=1)})
    assert new["shown"].tolist() == [t[0] for t in result["prediction"]["titles"]]
    best = pd.DataFrame([{"mal_id": s["best_id"], "shown": s["best"]} for s in result["studios"]])
    cover = dict(zip(d["mal_id"], covers(d)))
    by_id = d.set_index("mal_id")

    def picture(ids):
        if isinstance(ids, dict):
            return {k: picture(v) for k, v in ids.items()}
        if isinstance(ids, list):
            return [picture(i) for i in ids]
        row = by_id.loc[ids]
        native = native_titles(pd.DataFrame({"mal_id": [ids], "shown": [name(row)]}), info_csv, bangumi_json)[0]
        return [name(row), *native, cover[ids], int(row["year"]), r(row["score"])]
    return {"titles": native_titles(new, info_csv, bangumi_json), "studios": native_titles(best, info_csv, bangumi_json),
            "covers": [cover[i] for i in new["mal_id"]], "best": [cover[i] for i in best["mal_id"]],
            "examples": picture(FRONT | result["examples"])}


def shows(d, studios, info_csv, bangumi_json):
    """Every show of the studios on the page: title, year, members, audience and score, studios, other titles, cover.

    Audience is in log10 x 100 and score in points x 100, both against the average show of the same year.
    """
    place = {s: i for i, s in enumerate(studios)}
    d = d.assign(shown=d.apply(name, axis=1), at=d["studios"].map(lambda s: [place[x] for x in s if x in place]),
                 rating=d["score"] - d.groupby("year")["score"].transform("mean"))
    d = d[d["at"].map(bool)]
    other = native_titles(d, info_csv, bangumi_json)
    return [[t, int(y), int(m), int(round(100 * a)), None if np.isnan(r_) else int(round(100 * r_)), at,
             *["" if n == t else n for n in pair], c]
            for t, y, m, a, r_, at, pair, c in
            zip(d["shown"], d["year"], d["members"], d["reach"], d["rating"], d["at"], other, covers(d))]


def why_not(s):
    """Why a well-known anime is not in the study."""
    if s["type"] in ("Movie", "ONA"):
        return {"Movie": "film", "ONA": "web"}[s["type"]]
    if s["type"] != "TV":
        return "extra"
    if not 2000 <= s["year"] <= LAST_YEAR:
        return "years"
    return "kids" if s["kids"] else "short" if s["minutes"] < 15 else "unknown"


def search(df, d, current, info_csv, bangumi_json, wikidata, min_series=10_000, min_others=100_000):
    """What the search needs beyond data.js and names.js: the shows up to 2019, every further name of all shows,
    and the well-known anime that are not in the study, with the reason."""
    form = regional()
    level = d.groupby("year")["log_members"].mean()
    new, old = d[d["year"] > 2019], d[d["year"] <= 2019]
    out = df[~df["mal_id"].isin(d["mal_id"]) & df["year"].notna()
             & df["members"].ge(df["type"].map({"TV": min_series}).fillna(min_others))
             & df["type"].isin(["TV", "Movie", "ONA", "OVA", "Special", "TV Special"])
             & ~df["content_rating"].fillna("").str.startswith("Rx")].sort_values("members", ascending=False)

    def named(rows_):
        shown = pd.DataFrame({"mal_id": rows_["mal_id"], "shown": rows_.apply(name, axis=1)})
        pairs = native_titles(shown, info_csv, bangumi_json)
        shown["known"] = [[s, *p] for s, p in zip(shown["shown"], pairs)]
        return pairs, other_names(shown, info_csv, bangumi_json, wikidata, form), shown["shown"]

    names_new, also_new, _ = named(new)
    names_old, also_old, _ = named(old)
    names_out, also_out, shown_out = named(out)
    data = {"titles": rows(old, rolling_parts(old, {k: b.loc[old.index] for k, b in current.items()}), level),
            "names": names_old, "covers": covers(old), "also": [*also_new, *also_old],
            "out": [[t, *p, why_not(s), a, int(s["members"])] for (_, s), t, p, a in zip(out.iterrows(), shown_out, names_out, also_out)]}
    return data | {"same": same_characters(json.dumps([data, names_new], ensure_ascii=False), form)}


def script(path, variable, value):
    # A script rather than a JSON file, so that the page also opens straight from disk.
    path.write_text(f"window.{variable}=" + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("wrote", path)


def main(folder, early_csv, bangumi_json, wikidata):
    folder = Path(folder)
    df = load(folder / "anime_info.csv", folder / "staff.csv", folder / "characters.csv", early_csv)
    d, steps = sample(df)
    frozen, current = features(d, "reach_2020"), features(d)
    blocks = simple(current)
    credit = d["synopsis"].fillna("").str.contains("MAL Rewrite")
    early_scores = pd.read_csv(early_csv, usecols=["uid", "score"]).drop_duplicates("uid").set_index("uid")["score"]
    top = lambda c: set(d.nlargest(200, c)["mal_id"])
    high = d["reach"] > d["reach"].median()
    result = {
        "sample": {
            "anime": len(df), "steps": steps,
            "known_people": {c: r(100 * d[c].map(bool).mean(), 0) for c in ("director", "writer", "creator", "cast")},
            "top200_in_both": len(top("members") & top("score")),
            "members_score_corr": r(d["log_members"].corr(d["score"], "spearman")),
            "sequels": int(d["sequel"].sum()),
            "credit_top_half": r(100 * credit[high].mean(), 0), "credit_bottom_half": r(100 * credit[~high].mean(), 0),
        },
        "factors": factor_table(d, blocks),
        "change": change(d, blocks),
        "studios": studio_table(d, blocks),
        "prediction": prediction(d, frozen, current),
        "estimator": estimator(d, blocks),
        "history": studio_history(d),
        "leaders": leaders(d),
        "score": score_forecast(d, early_scores),
        "sequels": sequels(d),
        "examples": examples(d, {"original": d["source"] == "Original"} | dict(blocks["source"].items())),
        "beliefs": other_factors(d, blocks) | {"twice the workload": workload(d)},
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print("wrote", OUT)
    studios = dict.fromkeys([s["studio"] for s in result["studios"]] + [t[4] for t in result["prediction"]["titles"]])
    script(SITE_DATA, "DATA", result | {"logos": logos(studios)})
    listed = [h["studio"] for h in result["history"]]
    script(SITE_SHOWS, "SHOWS", shows(d, listed, folder / "anime_info.csv", bangumi_json))
    script(SITE_NAMES, "NAMES", names(d, result, folder / "anime_info.csv", bangumi_json))
    script(SITE_SEARCH, "MORE", search(df, d, current, folder / "anime_info.csv", bangumi_json, wikidata))


if __name__ == "__main__":
    main(*sys.argv[1:])
