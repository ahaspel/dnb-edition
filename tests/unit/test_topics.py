"""The index of lives the Topics page shows."""
from pathlib import Path

import pytest

from dnb.lives import groups, load_groups
from dnb.topics import ANGLICAN, MEDIEVAL, OTHER, SCOTS, UNGROUPED, load_kinds, places, standing, tree

FILE = Path(__file__).parents[2] / "data" / "occupations.txt"
KNOWN, KINDS = load_groups(FILE), load_kinds(FILE)
FAMILIES = {group: family for family, group, *_ in KNOWN}


def _places(description, text="", dates=("life", 1700, False, 1770, False), rank=""):
    row = {"rank": rank, "description": description, "dates": dates, "groups": groups(description, KNOWN, rank)}
    return {" > ".join(p) for p in places(row, text, FAMILIES, KINDS)}


@pytest.mark.parametrize("description, text, expected", [
    ("divine", "was presented to the rectory of Ashby", {ANGLICAN}),
    ("Scottish divine", "was moderator of the general assembly", {SCOTS}),
    ("divine", "was a preacher in London", {OTHER}),
    ("baptist minister", "had been rector of Ashby", {"Nonconformists > Baptists"}),
    ("catholic divine", "had been vicar of Ashby", {"Roman Catholics > Clergy"}),
    ("dean of Lincoln, afterwards a catholic controversialist", "", {ANGLICAN, "Roman Catholics > Writers and controversialists"}),
    ("puritan divine", "was vicar of Ashby", {ANGLICAN, "Puritans and sectaries"}),
])
def test_the_clergy_are_divided_by_church(description, text, expected):
    found = {p.removeprefix("Church > ") for p in _places(description, text)}
    assert expected <= found and not {ANGLICAN, SCOTS, OTHER} & (found - expected)


def test_before_the_reformation_there_is_one_church():
    assert _places("divine", "was rector of Ashby", ("died", None, False, 1480, False)) == {f"Church > {MEDIEVAL}"}


@pytest.mark.parametrize("description, sees", [
    ("bishop successively of Bristol, Hereford, St. Asaph", {"England and Wales > Bristol", "England and Wales > Hereford", "England and Wales > St. Asaph"}),
    ("bishop of Chichester", {"England and Wales > Chichester"}),
    ("bishop of Cork, Cloyne, Ross", {"Ireland > Cork", "Ireland > Cloyne"}),
    ("bishop of Ross", {"Scotland > Ross"}),
    ("Roman catholic archbishop of Dublin", {"Roman Catholic"}),
    ("first bishop of Melbourne", {"Overseas"}),
    ("bishop of Poitiers", {"Other sees, or none given"}),
])
def test_bishops_stand_under_each_see_they_held(description, sees):
    at = "Church > Bishops and archbishops > "
    assert {p.removeprefix(at) for p in _places(description) if p.startswith(at)} == sees


def test_a_life_stands_in_every_group_it_has():
    assert _places("portrait and landscape painter and poet") == {
        "Arts > Painters > Portrait", "Arts > Painters > Landscape", "Letters > Poets > Other"}
    assert _places("") == {" > ".join(UNGROUPED)}


def test_a_minister_of_the_crown_is_no_clergyman():
    assert _places("prime minister of New Zealand") == {"State and law > Statesmen and politicians > Colonies and dominions"}


def test_the_index_keeps_the_order_of_the_file_and_of_the_lives():
    a, b = ({"title": t, "filename": f"{t}.json"} for t in "AB")
    got = tree([(a, [("Arts", "Sculptors")]), (b, [("Church", "Quakers"), ("Arts", "Sculptors")])], standing(KNOWN, KINDS))
    assert [c["name"] for c in got["categories"]] == ["Church", "Arts"]
    assert [x["display"] for x in got["categories"][1]["subsections"][0]["articles"]] == ["A", "B"]
    church = [p[1] for p in standing(KNOWN, KINDS) if p[0] == "Church"]
    assert church[0] == ANGLICAN and church[-1] == OTHER
    with pytest.raises(ValueError):
        tree([(a, [("Arts", "Jugglers")])], standing(KNOWN, KINDS))
