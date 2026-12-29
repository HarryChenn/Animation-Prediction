import numpy as np
import pandas as pd
import pytest

from anime import franchise, minutes, sequels, source, track_record
from models import effects, forecast, rolling
from titles import pick


def test_minutes():
    assert minutes("24 min per ep") == 24
    assert minutes("1 hr 5 min") == 65
    assert np.isnan(minutes("Unknown"))


def test_source_splits_manga_by_readers():
    assert source("Manga", ["Seinen"]) == "Seinen manga"
    assert source("Manga", []) == "Other"
    assert source("Light novel", ["Shounen"]) == "Light novel"


def test_sequels():
    d = pd.DataFrame({
        "title": ["Ajin", "Ajin 2nd Season", "Blend S", "Major S5"],
        "type": "TV",
        "date": pd.to_datetime(["2016-01-01", "2016-10-01", "2017-10-01", "2009-01-01"]),
    })
    assert sequels(d).tolist() == [0, 1, 0, 1]
    assert franchise("Vampire Knight: Guilty") == franchise("Vampire Knight")


def test_track_record_only_looks_back():
    d = pd.DataFrame({"year": [2001, 2002, 2002, 2003], "reach": [1.0, 9.0, 3.0, 5.0], "creator": [["A"]] * 3 + [["A", "B"]]})
    # B is new, so it counts as 0 in the average of the two.
    assert track_record(d, "creator") == pytest.approx([0, 1 / 2, 1 / 2, 13 / 4 / 2])


def test_frozen_track_record_ignores_everything_after_2019():
    d = pd.DataFrame({"year": [2018, 2021, 2023], "reach": [1.0, 9.0, 9.0], "reach_2020": [2.0, np.nan, np.nan],
                      "creator": [["A"]] * 3})
    assert track_record(d, "creator", "reach_2020") == pytest.approx([0, 1, 1])


def fake(n=3000, seed=0):
    """Two genres with known effects, and a true advantage of 0.2 for every extra tag."""
    rng = np.random.default_rng(seed)
    g = pd.DataFrame(rng.integers(0, 2, (n, 4)).astype(float), columns=list("abcd"))
    d = pd.DataFrame({"year": rng.integers(2000, 2026, n), "studios": [[str(i % 50)] for i in range(n)]})
    y = 0.2 * g.sum(axis=1) + 0.5 * g["a"] - 0.5 * g["b"] + rng.normal(0, .1, n) + d["year"] * .01
    d["y"] = y
    d["reach"] = y - y.groupby(d["year"]).transform("mean")
    d["reach_2020"] = d["reach"].where(d["year"] <= 2019)
    return d, {"genre": g}


def test_effects_recover_the_truth_net_of_tag_count():
    d, blocks = fake()
    out, _, _ = effects(d, blocks, "y")
    assert [round(out[c][0], 1) for c in "abcd"] == [0.5, -0.5, 0.0, 0.0]


def test_forecast_never_uses_later_titles():
    d, blocks = fake()
    before = forecast(d, blocks)
    d.loc[d["year"] >= 2020, ["reach", "reach_2020"]] = 99.0
    assert np.allclose(before, forecast(d, blocks))
    assert set(d.loc[before.index, "year"]) == set(range(2020, 2026))


def test_rolling_never_uses_the_test_year_or_later():
    d, blocks = fake()
    before = rolling(d, blocks)
    d.loc[d["year"] >= 2014, "reach"] = 99.0
    after = rolling(d, blocks)
    same = d["year"].between(2010, 2014)
    assert np.allclose(before[same], after[same])
    assert before[d["year"] < 2010].isna().all()


def test_titles_come_from_the_right_season():
    item = lambda ja, zh: {"title": ja, "titleTranslate": {"zh-Hans": [zh]} if zh else {}}
    # Two entries share one id: the one with the same title counts.
    items = [item("鬼滅の刃 浅草編", "鬼灭之刃 浅草篇"), item("鬼滅の刃 無限列車編", "鬼灭之刃 无限列车篇")]
    assert pick(1, "Demon Slayer", "鬼滅の刃 無限列車編", items) == ("鬼滅の刃 無限列車編", "鬼灭之刃 无限列车篇")
    assert pick(1, "Spy", "SPY×FAMILY", [item("SPY×FAMILY(第2クール)", "间谍过家家 第二部分")])[0] == "SPY×FAMILY (第2クール)"
    # Without a Chinese title: English if the Japanese one has kana.
    assert pick(1, "Alley", "たまゆら", []) == ("たまゆら", "Alley")
    assert pick(1, "Whirlwind", "篮球旋风", []) == ("篮球旋风", "篮球旋风")
    assert pick(1, "FLCL: Grunge", float("nan"), []) == ("FLCL: Grunge", "FLCL: Grunge")
