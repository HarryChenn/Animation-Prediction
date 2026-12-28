"""The two models: what each factor is worth, and how well the factors predict."""
import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV

TEST_YEARS = range(2010, 2019)


def effects(d, blocks, outcome):
    """Least squares with a dummy per year. Returns {name: (effect, low, high)}, R2 and residuals.

    Obscure titles carry fewer genre tags, so every tag looks like an advantage.
    Genre effects are therefore measured against the average tag: they compare
    titles with the same number of tags. Standard errors are clustered by studio.
    """
    years = pd.get_dummies(d["year"], prefix="y").astype(float)
    X = pd.concat([years, *blocks.values()], axis=1)
    A, y = X.to_numpy(), d[outcome].to_numpy()
    inv = np.linalg.pinv(A.T @ A)
    beta = inv @ A.T @ y
    resid = y - A @ beta
    cluster = pd.factorize(d["studios"].map(lambda s: s[0]))[0]
    scores = np.zeros((cluster.max() + 1, A.shape[1]))
    np.add.at(scores, cluster, A * resid[:, None])
    cov = inv @ (scores.T @ scores) @ inv

    contrast = np.eye(A.shape[1])
    if "genre" in blocks:
        g = [X.columns.get_loc(c) for c in blocks["genre"]]
        contrast[np.ix_(g, g)] -= blocks["genre"].sum().to_numpy() / blocks["genre"].to_numpy().sum()
    est, se = contrast @ beta, np.sqrt(np.diag(contrast @ cov @ contrast.T))
    out = {c: (est[i], est[i] - 1.96 * se[i], est[i] + 1.96 * se[i])
           for i, c in enumerate(X.columns) if i >= years.shape[1]}
    centred = y - d.groupby("year")[outcome].transform("mean").to_numpy()
    return out, 1 - resid @ resid / (centred @ centred), resid


def studio_effects(d, resid, min_titles=15):
    """Mean residual per studio, shrunk towards 0 in proportion to its noise (empirical Bayes)."""
    long = d[["studios"]].assign(r=resid).explode("studios")
    g = long.groupby("studios")["r"].agg(["size", "mean", "var"])
    g = g[g["size"] >= min_titles]
    noise = float((g["var"] * (g["size"] - 1)).sum() / (g["size"] - 1).sum()) / g["size"]
    tau2 = max(float(g["mean"].var() - noise.mean()), 1e-6)
    keep = tau2 / (tau2 + noise)
    return pd.DataFrame({"titles": g["size"], "effect": g["mean"] * keep, "sd": np.sqrt(tau2 * (1 - keep))})


def predict(d, blocks, neutral_tags=True):
    """Predict each test year from earlier years only. Returns predicted reach (NaN before the first test year)."""
    X = pd.concat(blocks.values(), axis=1)
    A, y, year = X.to_numpy(), d["reach"].to_numpy(), d["year"].to_numpy()
    g = [X.columns.get_loc(c) for c in blocks.get("genre", pd.DataFrame())]
    out = np.full(len(d), np.nan)
    for t in TEST_YEARS:
        train, test = year < t, year == t
        fit = RidgeCV(np.logspace(-1, 3, 9)).fit(A[train], y[train])
        p = fit.predict(A[test])
        if g and neutral_tags:
            # Take back what the model gives for the mere number of tags.
            used = A[train][:, g].sum(0)
            per_tag = fit.coef_[g] @ used / used.sum()
            tags = A[:, g].sum(1)
            p = p - per_tag * (tags[test] - tags[train].mean())
        out[test] = p
    return out


def quality(d, p):
    """R2, rank correlation, and how many of each year's most listed fifth the model picks."""
    t = d.assign(p=p).dropna(subset=["p"])
    picks = [len(set(g.nlargest(len(g) // 5, "p").index) & set(g.nlargest(len(g) // 5, "reach").index)) / (len(g) // 5)
             for _, g in t.groupby("year")]
    return {
        "titles": len(t),
        "r2": round(float(1 - ((t["reach"] - t["p"]) ** 2).sum() / (t["reach"] ** 2).sum()), 2),
        "rank_corr": round(float(t["reach"].corr(t["p"], "spearman")), 2),
        "top_fifth_found": round(100 * float(np.mean(picks))),
        "typical_miss": round(float(10 ** (t["reach"] - t["p"]).abs().median()), 1),
    }
