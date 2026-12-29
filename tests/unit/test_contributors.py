"""Bylines from the lists of writers: a name's credentials come off only when
the tail is wholly credentials, and rows group into people by what the book
prints — split where printed forenames conflict, never merged against them."""
import json

import pytest

from dnb import DNB
from dnb.contributors import (WriterIndex, _display_name, _person_keys, _volumes, add_lives, join_writers,
                              split_credentials)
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


def _entry(slug):
    return {"slug": slug, "description": ""}


def test_a_writer_is_said_to_be_who_their_own_life_says():
    e = _entry("l-s-stephen")
    add_lives([e], {"p": {"stable_id": "69-0408-abc123", "title": "STEPHEN, SIR LESLIE"}},
              [{"writer": "l-s-stephen", "life": "69-0408 STEPHEN, SIR LESLIE", "who": "1832–1904. First editor."}])
    assert e["bio_article_filename"] == "69-0408-abc123.json" and e["description"].startswith("1832–1904")


def test_another_book_s_word_is_credited():
    e = _entry("a-g-gordon")
    add_lives([e], {}, [{"writer": "a-g-gordon", "britannica": "a-go", "who": "Lecturer."}])
    assert e["description_source"]["url"].endswith("#a-go") and "bio_article_filename" not in e


@pytest.mark.parametrize("life, writer", [("69-0408 STEPHEN, SIR LESLIE", "l-s-stephen"), (None, "nobody")])
def test_a_writer_or_life_that_is_gone_stops_the_build(life, writer):
    x = {"writer": writer, "who": ""} | ({"life": life} if life else {"britannica": "x"})
    with pytest.raises(ValueError):
        add_lives([_entry("l-s-stephen")], {}, [x])


def test_every_writer_is_said_once():
    who = json.loads(DNB.data("writer_lives.json").read_text(encoding="utf-8"))["writers"]
    assert len({x["writer"] for x in who}) == len(who)
    assert all(len({"life", "britannica", "wikipedia"} & set(x)) == 1 and (x["who"] or "britannica" in x) for x in who)


def test_wikipedia_s_article_is_named():
    e = _entry("c-t-trotter")
    add_lives([e], {}, [{"writer": "c-t-trotter", "wikipedia": "Coutts Trotter (writer)", "who": "Author."}])
    assert e["description_source"] == {"label": "Wikipedia",
                                       "url": "https://en.wikipedia.org/wiki/Coutts_Trotter_%28writer%29"}


def _bradley():
    return {Row(18, 9, "E. T. B.", "Miss Bradley", "surname"): ("etb", "bradley", ""),
            Row(37, 7, "E. T. S.", "Mrs. A. Murray Smith", "surname"): ("ets", "smith", "")}


def test_one_writer_under_two_names_is_one_person():
    person = _bradley()
    join_writers(person, lambda pk: pk[1], [{"writer": "bradley", "also": "smith"}])
    assert set(person.values()) == {("etb", "bradley", "")}


def test_a_join_of_nobody_stops_the_build():
    with pytest.raises(ValueError, match="nobody"):
        join_writers(_bradley(), lambda pk: pk[1], [{"writer": "bradley", "also": "nobody"}])


def test_every_join_gives_its_reason_and_none_is_chained():
    joins = json.loads(DNB.data("writer_rulings.json").read_text(encoding="utf-8"))["one_writer"]
    also = [x["also"] for x in joins]
    assert all(x["why"] for x in joins) and len(also) == len(set(also))
    assert not {x["writer"] for x in joins} & set(also)


def test_volumes_signed_in():
    assert _volumes([{"stable_id": "26-0001-a"}]) == "vol. 26"
    assert _volumes([{"stable_id": "66-0001-a"}, {"stable_id": "01-0001-a"}]) == "vols. 1–66"


def test_two_namesakes_on_one_page_are_told_apart_by_the_whole_address():
    twins = {s: {"stable_id": s, "title": "HUNT, ROBERT"} for s in ("28-0283-0ca762", "28-0283-8c18eb")}
    x = {"writer": "r-h_t-hunt", "life": "28-0283 HUNT, ROBERT", "who": "Scientific writer."}
    with pytest.raises(ValueError):
        add_lives([_entry("r-h_t-hunt")], twins, [x])
    e = _entry("r-h_t-hunt")
    add_lives([e], twins, [x | {"life": "28-0283-0ca762 HUNT, ROBERT"}])
    assert e["bio_article_filename"] == "28-0283-0ca762.json"
