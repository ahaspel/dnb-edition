"""Bylines from the lists of writers: a name's credentials come off only when
the tail is wholly credentials, and rows group into people by what the book
prints — split where printed forenames conflict, never merged against them."""
import pytest

from dnb.contributors import _person_keys, initials_key, split_credentials
from dnb.writers import Row


@pytest.mark.parametrize("name, head, creds", [
    ("The Rev. J. W. Ebsworth, F.S.A.", "The Rev. J. W. Ebsworth", "F.S.A."),
    ("Thompson Cooper, F.S.A", "Thompson Cooper", "F.S.A"),          # the last stop lost
    ("Sir Sidney Lee, LL.D., D.Litt", "Sir Sidney Lee", "LL.D., D.Litt"),
    ("Sir William Herbert Stephen, Bart", "Sir William Herbert Stephen", "Bart"),
    ("The Rev. the President of Corpus Christi College, Oxford",
     "The Rev. the President of Corpus Christi College, Oxford", ""),  # a place, not a degree
])
def test_credentials_come_off_only_whole(name, head, creds):
    assert split_credentials(name) == (head, creds)


def _row(vol, ini, name):
    return Row(vol, 5, ini, name, "full")


def test_two_people_with_one_signature_are_two():
    rows = [_row(40, "G. S.", "George Smith, C.I.E., LL.D"), _row(66, "G. S.", "Goldwin Smith")]
    keys = _person_keys(rows)
    assert keys[(40, initials_key("G. S."))] != keys[(66, initials_key("G. S."))]


def test_one_person_printed_two_ways_is_one():
    rows = [_row(30, "L. T. S.", "Miss Toulmin Smith"), _row(55, "L. T. S.", "Miss Lucy Toulmin Smith"),
            _row(56, "L. T. S.", "L. T. Smith")]
    keys = {_person_keys(rows)[(r.volume, initials_key(r.initials))] for r in rows}
    assert len(keys) == 1
