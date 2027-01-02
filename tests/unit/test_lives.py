"""The facts a life opens with, for finding lives by date and occupation."""
from pathlib import Path

import pytest

from dnb.lives import groups, load_groups, read

GROUPS = load_groups(Path(__file__).parents[2] / "data" / "occupations.txt")


def _life(after: str):
    return read("«TITLE:«B»SMITH«/B», JOHN«/TITLE»" + after)


@pytest.mark.parametrize("printed, dates", [
    ("(1852–1902), a poet.", ("life", 1852, False, 1902, False)),
    ("(1759?–1824), a poet.", ("life", 1759, True, 1824, False)),
    ("(«I»d«/I». 1605), a poet.", ("died", None, False, 1605, False)),
    ("(«I»d«/I». 1563?), a poet.", ("died", None, False, 1563, True)),
    ("(«I»fl«/I». 1672–1709), a poet.", ("fl", 1672, False, 1709, False)),
    ("(«I»fl«/I». 1583), a poet.", ("fl", 1583, False, 1583, False)),
    ("(1741–6), a poet.", ("life", 1741, False, 1746, False)),
    ("(1546-7–1616), a poet.", ("life", 1546, False, 1616, False)),
    ("(12th cent.), a poet.", ("fl", 1101, True, 1200, True)),
    ("(18171860), a poet.", ("life", 1817, False, 1860, False)),
    ("(«I»fl«/I». 54 B.C.), a British prince.", None),
])
def test_the_dates_as_the_book_gives_them(printed, dates):
    assert _life(printed).dates == dates


def test_the_errata_correct_the_dates_and_the_printed_ones_are_kept():
    life = _life("(1809«FN:Errata, 1904: «I»for«/I» 1809 «I»read«/I» 1806«/FN»–1861), poetess, was born")
    assert life.dates == ("life", 1806, False, 1861, False)
    assert (life.printed, life.amended, life.description) == ("1809–1861", True, "poetess")


def test_an_erratum_further_on_leaves_the_dates_alone():
    life = _life("(1738–1803), politician, was member for Ballyshannon«FN:Errata, 1904: «I»for«/I» 1738 «I»read«/I» 1727«/FN» in 1738.")
    assert life.dates == ("life", 1738, False, 1803, False) and not life.amended


@pytest.mark.parametrize("opening, description", [
    ("(1714–1794), second «SC»Earl Bathurst«/SC», lord chancellor, was the second son of Allen", "second Earl Bathurst, lord chancellor"),
    ("(1787–1848), the railway pioneer, son of Robert Gray, engineer, was born", "the railway pioneer"),
    ("(1619–1708), ejected divine, eldest son of Philip Tallents", "ejected divine"),
    ("(«I»fl«/I». 1600), was author of a treatise on fishing", "author of a treatise on fishing"),
    ("(1609–1655), the eldest son of William, eleventh earl of Angus", ""),
])
def test_what_the_person_was_and_not_whose_child(opening, description):
    assert _life(opening).description == description


def test_a_pointer_is_no_life_but_a_life_told_in_another_is():
    assert _life("(«I»d«/I». 1570), sergeant-painter. [See «SC»Lyzarde«/SC».]") is None
    assert _life("«SC»Earls of«/SC». [See Bohun, Henry de, first Earl, 1176–1220.]") is None
    assert _life("(1797–1871), claiming to be Princess. [See under «SC»Serres«/SC».]").dates[1] == 1797


@pytest.mark.parametrize("description, expected", [
    ("architect and civil engineer", {"Architects and builders", "Engineers"}),
    ("lord mayor of London", {"Officials and civil servants"}),
    ("British consul-general in Egypt", {"Diplomatists"}),
    ("lord provost of Edinburgh", {"Officials and civil servants"}),
    ("chess player", {"Sportsmen"}),
    ("secretary to the bishop of London", {"Officials and civil servants"}),
    ("author", {"Writers, other"}),
    ("dramatic author", {"Dramatists"}),
])
def test_the_groups(description, expected):
    assert set(groups(description, GROUPS)) == expected
