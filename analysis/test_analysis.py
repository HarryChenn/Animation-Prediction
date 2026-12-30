import json
import re

import numpy as np
import pandas as pd
import pytest

import fonts
from anime import franchise, minutes, sequels, source, track_record
from models import effects, forecast, rolling, rolling_parts
from run import rows, why_not
from stories import experience, house, leaders, moving_average, season_pairs, trend, workload
from titles import covers, other_names, pick, regional, same_characters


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


def test_other_names_leave_out_what_the_page_has(tmp_path):
    info, items = tmp_path / "info.csv", tmp_path / "items.json"
    pd.DataFrame({"mal_id": [7], "title": ["Shigatsu"], "title_english": ["Your Lie"], "title_japanese": ["四月"],
                  "title_synonyms": ["Kimiuso|YOUR LIE!"]}).to_csv(info, index=False)
    items.write_text(json.dumps({"items": [{"title": "四月", "sites": [{"site": "mal", "id": "7"}], "titleTranslate": {
        "zh-Hans": ["四月谎言", "四月的谎"], "zh-Hant": ["四月謊言"]}}]}), encoding="utf8")
    pd.DataFrame({"mal": ["7", "7", "7", "8"], "name": ["四月的謊", "Lie, season 1", "四谎 (動畫)", "Kimiuso"],
                  "lang": "zh"}).to_csv(tmp_path / "own.csv", index=False)
    pd.DataFrame({"mal": ["7", "7", "8"], "name": ["四謊", "四月系列", "noitaminA"],
                  "lang": "zh"}).to_csv(tmp_path / "series.csv", index=False)
    shows = pd.DataFrame({"mal_id": [7, 8], "known": [["Your Lie", "四月", "四月谎言"], ["Another"]]})
    # Names that differ only in regional characters count as one; those of the series come last.
    assert other_names(shows, info, items, tmp_path, regional()) == ["Shigatsu|Kimiuso|四月的谎|Lie|四谎||四月系列", "Kimiuso"]


def test_characters_of_other_regions_match():
    form = dict(zip(*same_characters("谎转姐樱", regional())))
    assert [form[c] for c in "謊轉転姊櫻桜"] == list("谎转转姐樱樱")
    assert "謎" not in form


def test_older_shows_are_guessed_from_earlier_years_only():
    d = pd.DataFrame({"title": ["A", "B", "C"], "title_english": [None, "Bee", None], "year": [2000, 2001, 2002],
                      "source": "Original", "studios": [["S"]] * 3, "members": [10, 200, 3000]})
    parts = pd.DataFrame({"genre": [.5], "studio": [.5]}, index=[2])
    assert rows(d, parts, {2000: 1, 2001: 2, 2002: 3}) == [
        ["A", "", 2000, "Original", "S", 10, 10], ["Bee", "B", 2001, "Original", "S", 100, 200],
        ["C", "", 2002, "Original", "S", 10000, 3000, 50, 50]]


def test_reason_a_show_is_left_out():
    show = {"type": "TV", "year": 2010, "kids": False, "minutes": 24}
    assert [why_not(show | x) for x in ({"type": "Movie"}, {"type": "ONA"}, {"type": "OVA"}, {"year": 1999},
                                        {"kids": True}, {"minutes": 12})] == [
        "film", "web", "extra", "years", "kids", "short"]


def test_moving_average_needs_three_shows():
    d = pd.DataFrame({"year": [2000, 2001, 2002, 2010], "reach": [0.0, 1.0, 2.0, 9.0]})
    found = moving_average(d, "reach", 2000, 2010)
    assert found[2000] == found[2002] == pytest.approx(1)
    assert 2010 not in found


def test_trend_is_per_decade():
    d = pd.DataFrame({"year": range(2000, 2020), "reach": [0.05 * i for i in range(20)],
                      "franchise": [[str(i)] for i in range(20)]})
    assert trend(d) == pytest.approx((0.5, 0.5, 0.5))


def test_leaders_need_enough_shows():
    d = pd.DataFrame({"year": [2001] * 9, "studios": [["A"]] * 4 + [["B"]] * 4 + [["C"]], "reach": [0.0] * 4 + [1.0] * 4 + [2.0]})
    first, *later = leaders(d)
    assert [(s["studio"], s["ratio"]) for s in first["studios"]] == [("B", 10.0), ("A", 1.0)]
    assert not any(p["studios"] for p in later)


def seasons(**changed):
    d = pd.DataFrame({
        "mal_id": [1, 2, 3], "title": ["Overlord", "Overlord II", "Overlord III"], "franchise": [["overlord"]] * 3,
        "year": [2015, 2016, 2019], "date": pd.to_datetime(["2015-07-01", "2016-07-01", "2019-07-01"]),
        "members": [100000, 50000, 40000], "score": [8.0, 7.5, 7.7], "creator": [["A"]] * 3,
        "studios": [["Bones"], ["Bones Film"], ["Madhouse"]], "director": [["D"], ["D"], ["E"]]})
    return season_pairs(d.assign(**changed))


def test_season_pairs_compare_with_the_season_before():
    p = seasons()
    assert p["season"].tolist() == [2, 3]
    assert p["kept"].tolist() == [0.5, 0.8] and p["of_first"].tolist() == [0.5, 0.4]
    assert p["score_change"].tolist() == pytest.approx([-0.5, 0.2])
    # Bones and Bones Film are one house, Madhouse is another.
    assert p["new_studio"].tolist() == [False, True] and p["same_director"].tolist() == [True, False]
    assert p["wait"].round().tolist() == [1, 3]


def test_season_pairs_need_the_same_author():
    assert len(seasons(creator=[["A"], ["B"], ["B"]])) == 1


def test_house_ignores_common_words():
    assert house(["Studio Pierrot"]) & house(["Pierrot Films"])
    assert not house(["Studio Deen"]) & house(["Studio Comet"])


def test_experience_counts_earlier_years_only():
    d = pd.DataFrame({"year": [2001, 2002, 2002, 2003], "director": [["A"], ["A"], ["A"], ["A", "B"]]})
    assert experience(d, "director").tolist() == [0, 1, 1, 3]


def test_workload_compares_a_studio_with_itself():
    # Studio A scores the same in busy and quiet years, studio B is always better but never busy.
    d = pd.DataFrame({"mal_id": range(9), "year": [2000, 2001, 2001, 2002, 2002, 2002, 2002, 2003, 2004],
                      "studios": [["A"]] * 7 + [["B"]] * 2, "reach": [0.0] * 7 + [1.0] * 2, "score": [6.0] * 7 + [9.0] * 2})
    assert workload(d, min_titles=2)["ratio"][0] == 1


def test_covers_leave_out_nudity_and_placeholders():
    at = "https://cdn.myanimelist.net/images/anime/%s.jpg"
    d = pd.DataFrame({"image_url": [at % "10/47347", at % "1/2", at % "3/4", "https://cdn.myanimelist.net/img/sp/icon/x.png"],
                      "content_rating": ["R - 17+ (violence & profanity)", "R+ - Mild Nudity", "PG-13 - Teens 13 or older", None],
                      "genres": [["Action"], ["Action"], ["Ecchi"], ["Action"]]})
    assert covers(d) == ["10/47347", "", "", ""]


def test_fonts_have_every_character():
    """After a change of words or data, run fonts.py again."""
    css = (fonts.OUT / "fonts.css").read_text(encoding="utf-8")
    for family, pieces in fonts.wanted().items():
        assert not "".join(map(chr, sorted(set().union(*pieces.values()) - fonts.covered(css, family)))), family
    assert set(re.findall(r"url\((.*?)\)", css)) == {f.name for f in fonts.OUT.glob("*.woff2")}
