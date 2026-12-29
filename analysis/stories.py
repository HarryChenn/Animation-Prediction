"""What happens over time and between seasons: studios, sequels, scores, and other beliefs about good anime."""
import re

import numpy as np
import pandas as pd
from scipy import stats

from anime import features
from models import effects, fit_predict

WINDOW = 2  # years on either side in a studio's moving average
COMMON = {"studio", "studios", "animation", "production", "productions", "pictures", "film", "films", "works", "entertainment"}
# New versions of an older anime, not sequels: Fullmetal Alchemist: Brotherhood and Unlimited Blade Works.
REMAKES = {5114, 22297}
PERIODS = [(2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2025)]
WAITS = [("up to 1 year", 0, 1.1), ("1 to 2 years", 1.1, 2.1), ("2 to 3 years", 2.1, 3.1),
         ("3 to 5 years", 3.1, 5.1), ("more than 5 years", 5.1, 99)]


def least_squares(y, X, groups):
    """{column: (effect, low, high)} with standard errors clustered by group."""
    A, y = X.to_numpy(float), np.asarray(y, float)
    inv = np.linalg.pinv(A.T @ A)
    beta = inv @ A.T @ y
    g = pd.factorize(groups)[0]
    scores = np.zeros((g.max() + 1, A.shape[1]))
    np.add.at(scores, g, A * (y - A @ beta)[:, None])
    n = g.max() + 1
    se = np.sqrt(np.diag(inv @ (scores.T @ scores) @ inv) * n / (n - 1))
    reach = stats.t.ppf(.975, n - 1) * se
    return {c: (beta[i], beta[i] - reach[i], beta[i] + reach[i]) for i, c in enumerate(X.columns)}


# Studios

def trend(d):
    """Change in audience per ten years, in log10, with its range. Shows of one franchise count as one group."""
    X = pd.DataFrame({"start": 1.0, "decades": (d["year"] - d["year"].mean()) / 10})
    return least_squares(d["reach"], X, d["franchise"].map(lambda f: f[0]))["decades"]


def moving_average(d, column, first, last):
    """{year: mean over the years around it}, only where at least three shows say something."""
    known = d.dropna(subset=[column])
    out = {}
    for y in range(first, last + 1):
        near = known.loc[(known["year"] - y).abs() <= WINDOW, column]
        if len(near) >= 3:
            out[y] = float(near.mean())
    return out


def studio_history(d, min_titles=8, min_trend=15):
    """Every studio's audience and score over the years, both against the average show of the same year."""
    long = d.assign(rating=d["score"] - d.groupby("year")["score"].transform("mean")).explode("studios")
    out = []
    for studio, g in long.groupby("studios"):
        if len(g) < min_titles:
            continue
        row = {"studio": studio, "titles": len(g), "first": int(g["year"].min()), "last": int(g["year"].max())}
        for key, column in [("audience", "reach"), ("score", "rating")]:
            row[key] = {y: round(v, 3) for y, v in moving_average(g, column, row["first"], row["last"]).items()}
        if len(g) >= min_trend:
            row["trend"] = [round(float(10 ** v), 2) for v in trend(g)]
        out.append(row)
    return sorted(out, key=lambda r: r["studio"].lower())


def leaders(d, places=5, min_titles=4):
    """The studios with the largest average audience in each period."""
    long = d.explode("studios")
    out = []
    for first, last in PERIODS:
        g = long[long["year"].between(first, last)].groupby("studios")["reach"].agg(["mean", "size"])
        g = g[g["size"] >= min_titles].nlargest(places, "mean")
        out.append({"period": f"{first}–{last}", "studios": [
            {"studio": s, "ratio": round(float(10 ** r["mean"]), 1), "titles": int(r["size"])} for s, r in g.iterrows()]})
    return out


# Sequels

def house(names):
    """Words that tell studios apart, so that Bones and Bones Film count as one."""
    return {w for n in names for w in re.findall(r"\w+", n.lower())} - COMMON


def season_pairs(d, min_members=20000):
    """Each TV season with the one before it. Both must share the franchise name and, if known, the author."""
    d = d.sort_values(["date", "mal_id"]).assign(key=lambda t: t["franchise"].map(lambda f: f[0]))
    d = d[d["key"].str.len() >= 4]
    d["season"] = d.groupby("key").cumcount() + 1
    d["before"] = d.groupby("key")["mal_id"].shift()
    d["start"] = d.groupby("key")["mal_id"].transform("first")
    new, all_shows = d[d["before"].notna()], d.set_index("mal_id")
    old, start = all_shows.loc[new["before"]], all_shows.loc[new["start"]]
    overlap = lambda a, b: [bool(set(x) & set(y)) if x and y else None for x, y in zip(a, b)]
    pairs = pd.DataFrame({
        "mal_id": new["mal_id"].to_numpy(), "key": new["key"].to_numpy(), "season": new["season"].to_numpy(),
        "title": new["title"].to_numpy(), "year": new["year"].to_numpy(),
        "wait": (new["date"].to_numpy() - old["date"].to_numpy()) / np.timedelta64(365, "D"),
        "kept": new["members"].to_numpy() / old["members"].to_numpy(),
        "of_first": new["members"].to_numpy() / start["members"].to_numpy(),
        "score_change": new["score"].to_numpy() - old["score"].to_numpy(),
        "score_before": old["score"].to_numpy(), "members_before": old["members"].to_numpy(),
        "new_studio": [not house(a) & house(b) for a, b in zip(new["studios"], old["studios"])],
        "same_director": overlap(new["director"], old["director"]),
        "same_author": overlap(new["creator"], old["creator"]),
    })
    return pairs[pairs["same_author"].ne(False) & pairs["members_before"].ge(min_members) & pairs["wait"].le(12)]


def sequels(d):
    p = season_pairs(d)
    scored = p.dropna(subset=["score_change"])
    known = scored[scored["same_director"].notna()]
    X = pd.DataFrame({"start": 1.0, "new studio": known["new_studio"].astype(float),
                      "new director": known["same_director"].eq(False).astype(float),
                      "wait doubled": np.log2(known["wait"].clip(lower=.25)), "second": known["season"].eq(2).astype(float),
                      "score before": known["score_before"] - 7, "year": known["year"] - 2013,
                      "size before": np.log10(known["members_before"]) - 5})
    kept, change = (least_squares(y, X, known["key"]) for y in (np.log10(known["kept"]), known["score_change"]))
    groups = lambda t: {"pairs": len(t), "kept": round(100 * float(t["kept"].median())),
                        "score": round(float(t["score_change"].mean()), 2)}
    return {
        "pairs": len(p), "compared": len(known),
        "season": [{"season": s, "of_first": round(100 * float(p.loc[p["season"] == s, "of_first"].median()))}
                   | groups(p[p["season"] == s]) for s in (2, 3, 4)],
        # Both seasons have been out for years, so neither is still collecting its audience.
        "until_2015": groups(p[p["year"] <= 2015]),
        "wait": [{"wait": name} | groups(p[p["wait"].gt(a) & p["wait"].le(b)]) for name, a, b in WAITS],
        "studio": {"same": groups(p[~p["new_studio"]]), "new": groups(p[p["new_studio"]])},
        "factors": {f: {"ratio": [round(float(10 ** v), 2) for v in kept[f]], "score": [round(float(v), 2) for v in change[f]],
                        "titles": int(X[f].sum()) if f != "wait doubled" else len(known)}
                    for f in ("new studio", "new director", "wait doubled")},
    }


def examples(d, sources, places=5):
    """Well-known shows to picture a finding with, as MyAnimeList ids, one per franchise in each list."""
    d = d.assign(key=d["franchise"].map(lambda f: f[0]))

    def first(t, n=places):
        return [int(i) for i in t.drop_duplicates("key")["mal_id"].head(n)]
    top, best = d.nlargest(200, "members"), d.nlargest(200, "score")
    pairs = season_pairs(d, 250000)
    pairs = pairs[~pairs["mal_id"].isin(REMAKES)].sort_values("score_change").dropna(subset=["score_change"])
    before = d.sort_values(["date", "mal_id"]).groupby("key")["mal_id"].shift()
    before.index = d.sort_values(["date", "mal_id"])["mal_id"]
    pair = lambda ids: [[int(before[i]), i] for i in ids]
    return {
        "source": {s: first(d[on == 1].nlargest(1, "members"))[0] for s, on in sources.items()},
        "crash": pair(first(pairs, 4)), "recover": pair(first(pairs[::-1], 4)),
        "seen_not_liked": first(top[~top["mal_id"].isin(best["mal_id"])].sort_values("score")),
        "liked_not_seen": first(best[~best["mal_id"].isin(top["mal_id"])].sort_values("members")),
    }


# Scores

def score_forecast(d, early_scores):
    """The January 2020 test once more, for the score instead of the audience."""
    d = d.assign(score_2020=d["mal_id"].map(early_scores).where(d["year"] <= 2019))
    against = lambda c: d[c] - d.groupby("year")[c].transform("mean")
    d = d.assign(now=against("score"), then=against("score_2020"))
    blocks = features(d, "then")
    year, y = d["year"].to_numpy(), d["then"].to_numpy()
    train, test = (year <= 2019) & ~np.isnan(y), (year > 2019) & d["now"].notna().to_numpy()
    truth = d.loc[test, "now"].to_numpy()

    def r2(use):
        p = fit_predict(use, y, train, test).sum(axis=1).to_numpy()
        return round(float(1 - ((truth - p) ** 2).sum() / (truth ** 2).sum()), 2), p
    share, p = r2(blocks)
    return {"titles": int(test.sum()), "r2": share, "typical_miss": round(float(np.median(np.abs(truth - p))), 1),
            "alone": {k: r2({k: b})[0] for k, b in blocks.items()},
            "without": {k: r2({j: b for j, b in blocks.items() if j != k})[0] for k in blocks}}


# Other beliefs

def experience(d, column):
    """How many earlier shows in the sample the most experienced person in `column` has."""
    long = d[["year", column]].explode(column).dropna()
    years = {k: np.sort(g["year"].to_numpy()) for k, g in long.groupby(column)}
    return pd.Series([max((np.searchsorted(years[n], y) for n in names), default=np.nan)
                      for y, names in zip(d["year"], d[column])], index=d.index)


def other_factors(d, blocks):
    """One belief at a time, on top of genre, source, studio record, sequel and year."""
    out = {}

    def check(name, columns, keep=None):
        use = d.index if keep is None else d.index[keep]
        X = pd.DataFrame(columns).astype(float).loc[use]
        rated = d.loc[use, "score"].dropna().index
        both = [effects(d.loc[i], {k: b.loc[i] for k, b in blocks.items()} | {"x": X.loc[i]}, outcome)[0]
                for i, outcome in [(use, "log_members"), (rated, "score")]]
        for c in X:
            out[c] = {"ratio": [round(float(10 ** v), 2) for v in both[0][c]], "score": [round(float(v), 2) for v in both[1][c]],
                      "titles": int(X[c].sum())}
    check("run", {"14 to 26 episodes": d["episodes"].between(14, 26), "more than 26 episodes": d["episodes"] > 26,
                  "up to 11 episodes": d["episodes"] <= 11})
    check("rating", {"rated 17+": d["content_rating"].fillna("").str.startswith("R")})
    check("shared", {"several studios": d["studios"].map(len) > 1})
    check("season", {s: d["season"] == s for s in ("spring", "summer", "fall")})
    length = d["title_japanese"].fillna("").str.len()
    check("title", {"long title": length >= 25}, length > 0)
    directed, acted = experience(d, "director"), experience(d, "cast")
    check("director", {"first-time director": directed == 0}, directed.notna() & (d["year"] >= 2005))
    check("cast", {"well-known voices": acted >= 20}, acted.notna() & (d["year"] >= 2005))
    return out


def workload(d, min_titles=15):
    """What it means for a studio's shows when it makes twice as many in a year, compared with its own other years."""
    long = d.explode("studios")
    long["shows"] = np.log2(long.groupby(["studios", "year"])["mal_id"].transform("size"))
    long["rating"] = long["score"] - long.groupby("year")["score"].transform("mean")
    long = long[long.groupby("studios")["mal_id"].transform("size") >= min_titles]
    out = {}
    for key, column in [("ratio", "reach"), ("score", "rating")]:
        t = long.dropna(subset=[column])
        own = lambda c: t[c] - t.groupby("studios")[c].transform("mean")
        found = least_squares(own(column), pd.DataFrame({"shows": own("shows")}), t["studios"])["shows"]
        out[key] = [round(float(10 ** v if key == "ratio" else v), 2) for v in found]
    return out | {"titles": len(long)}
