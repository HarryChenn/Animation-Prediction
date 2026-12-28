import numpy as np
import pandas as pd
import pytest

from anime import franchise, minutes, original_rows, sequels, studio_record
from models import effects, predict


def test_original_rows_uses_rank_as_row_number():
    raw = pd.DataFrame({"title": list("abcd"), "popularity": [3, 1, 2, 0]})
    assert original_rows(raw, -1, 3)["title"].tolist() == ["b", "c", "a"]


def test_minutes():
    assert minutes("24 min. per ep.") == 24
    assert minutes("1 hr. 5 min.") == 65
    assert np.isnan(minutes("Unknown"))


def test_sequels():
    d = pd.DataFrame({
        "title": ["Ajin", "Ajin 2nd Season", "Blend S", "Major S5"],
        "type": "TV",
        "date": pd.to_datetime(["2016-01-01", "2016-10-01", "2017-10-01", "2009-01-01"]),
    })
    assert sequels(d).tolist() == [0, 1, 0, 1]
    assert franchise("Vampire Knight: Guilty") == franchise("Vampire Knight")


def test_studio_record_only_looks_back():
    d = pd.DataFrame({"year": [2001, 2002, 2002, 2003], "reach": [1.0, 9.0, 3.0, 5.0], "studios": [["A"]] * 4})
    assert studio_record(d, prior=1) == pytest.approx([0, 0.5, 0.5, 13 / 4])


def fake(n=3000, seed=0):
    """Two genres with known effects, and a true advantage of 0.2 for every extra tag."""
    rng = np.random.default_rng(seed)
    g = pd.DataFrame(rng.integers(0, 2, (n, 4)).astype(float), columns=list("abcd"))
    d = pd.DataFrame({"year": rng.integers(2000, 2019, n), "studios": [[str(i % 50)] for i in range(n)]})
    y = 0.2 * g.sum(axis=1) + 0.5 * g["a"] - 0.5 * g["b"] + rng.normal(0, .1, n) + d["year"] * .01
    d["y"] = y
    d["reach"] = y - y.groupby(d["year"]).transform("mean")
    return d, {"genre": g}


def test_effects_recover_the_truth_net_of_tag_count():
    d, blocks = fake()
    out, _, _ = effects(d, blocks, "y")
    assert [round(out[c][0], 1) for c in "abcd"] == [0.5, -0.5, 0.0, 0.0]


def test_prediction_never_uses_the_test_year_or_later():
    d, blocks = fake()
    before = predict(d, blocks)
    d.loc[d["year"] >= 2014, "reach"] = 99.0
    after = predict(d, blocks)
    same = d["year"].between(2010, 2014)
    assert np.allclose(before[same], after[same])
    assert np.isnan(before[d["year"] < 2010]).all()
