"""Bylines from the lists of writers: a name's credentials come off only when
the tail is wholly credentials, and rows group into people by what the book
prints — split where printed forenames conflict, never merged against them."""
import json

import pytest

from dnb import DNB
from dnb.contributors import WriterIndex, _display_name, _person_keys, split_credentials
from dnb.writers import Row, parse_line


@pytest.mark.parametrize("name, head, creds", [
    ("The Rev. J. W. Ebsworth, F.S.A.", "The Rev. J. W. Ebsworth", "F.S.A."),
    ("Thompson Cooper, F.S.A", "Thompson Cooper", "F.S.A"),          # the last stop lost
    ("Sir Sidney Lee, LL.D., D.Litt", "Sir Sidney Lee", "LL.D., D.Litt"),
    ("Richard Garnett, LL. D", "Richard Garnett", "LL. D"),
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
    assert keys[rows[0]] != keys[rows[1]]


def test_one_person_printed_two_ways_is_one():
    rows = [_row(30, "L. T. S.", "Miss Toulmin Smith"), _row(55, "L. T. S.", "Miss Lucy Toulmin Smith"),
            _row(56, "L. T. S.", "L. T. Smith")]
    keys = set(_person_keys(rows).values())
    assert len(keys) == 1


def test_one_name_over_two_signatures_is_one_person():
    rows = [_row(2, "M. B.", "Mackenzie Bell"), _row(9, "H. T. M. B.", "Mackenzie Bell"),
            _row(9, "J. M.", "John Macdonell"), _row(9, "M. M.", "Mrs. John Macdonell")]
    keys = _person_keys(rows)
    assert keys[rows[0]] == keys[rows[1]] and keys[rows[2]] != keys[rows[3]]


def test_a_note_that_he_has_died_is_not_his_name():
    assert parse_line("W. W. . . Warwick Wroth, F.S.A. [Died 26 September 1911.]") == [("W. W.", "Warwick Wroth, F.S.A")]
    assert parse_line("S. P. . . †Stephen Paget.") == [("S. P.", "Stephen Paget")]


@pytest.mark.parametrize("name, shown", [
    ("Sidney Lee", "Lee, Sidney"),
    ("The late Evelyn Abbott", "Abbott, Evelyn"),
    ("Dr. A. W. Ward, Master of Peterhouse, Cambridge", "Ward, Dr. A. W., Master of Peterhouse, Cambridge"),
    ("The Rev. the President of Corpus Christi College, Oxford", "The Rev. the President of Corpus Christi College, Oxford"),
])
def test_the_roster_files_a_writer_by_surname(name, shown):
    assert _display_name(name) == shown


def _index(rulings=()):
    return WriterIndex([
        _row(3, "S. L.-P.", "Stanley Lane-Poole"), _row(3, "E. M. L.", "Colonel E. M. Lloyd"),
        _row(22, "W. G. B.", "W. G. Black"), _row(22, "W. G. B.", "The Rev. Professor Blaikie, D.D"),
        *(_row(v, "P. E.", "Professor Pelham Edgar") for v in (67, 68, 69))], rulings)


def test_a_signature_may_drop_the_lists_hyphen_and_nothing_else():
    assert _index().find(3, "S. L. P.").name == "Stanley Lane-Poole"
    assert _index().find(3, "E. M-l.") is None                      # Meynell's, not Lloyd's


def test_initials_two_people_share_name_nobody_until_ruled():
    assert _index().find(22, "W. G. B.") is None
    ruled = _index([{"volume": 22, "signature": "W. G. B.", "name": "The Rev. Professor Blaikie, D.D"}])
    assert ruled.find(22, "W. G. B.").name.startswith("The Rev. Professor Blaikie")


def test_other_volumes_do_not_name_a_writer_by_themselves():
    """Vol 3's Baynes, transcribed "P. E.", is by F. E. — not Pelham Edgar."""
    assert _index().find(3, "P. E.") is None


def test_a_ruling_must_use_a_name_the_book_prints():
    with pytest.raises(ValueError, match="Nobody"):
        _index([{"volume": 3, "signature": "X.", "name": "Nobody"}])


def test_every_ruling_gives_its_reason():
    rulings = json.loads(DNB.data("writer_rulings.json").read_text(encoding="utf-8"))["rulings"]
    keys = [(r["volume"], r["signature"]) for r in rulings]
    assert len(keys) == len(set(keys)) and all(r["name"] and r["why"] for r in rulings)
