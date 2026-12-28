import pandas as pd

from anime import clean, group_of, original_rows, tokens


def test_credit_lines_are_removed():
    assert clean("A boy fights.\n\n[Written by MAL Rewrite]") == "A boy fights."
    assert clean("A girl sings. (Source: ANN)") == "A girl sings."
    assert clean(float("nan")) == ""


def test_story_words_survive_and_listing_words_do_not():
    assert tokens("The anime follows a young pilot") == ["follows", "young", "pilot"]


def test_group_edges_are_kept():
    # The notebook dropped ranks 5000 and 10000.
    assert [group_of(r) for r in (1, 4999, 5000, 9999, 10000)] == [
        "popular", "popular", "middle", "middle", "obscure"]


def test_original_rows_uses_rank_as_row_number():
    raw = pd.DataFrame({"title": list("abcd"), "popularity": [3, 1, 2, 0]})
    assert original_rows(raw, -1, 3)["title"].tolist() == ["b", "c", "a"]
