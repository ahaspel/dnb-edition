"""The DNB's proofreading desk: what it flags, and that what waits there is
not yet in the book."""
import json
from collections import Counter
from pathlib import Path

from dnb.flags import accented, differences, worth_a_look
from wikikit.scan import supplied
from wikikit.scan.desk_site import named_pages

BOOK = Counter({"battle": 900, "hattle": 1, "stewart": 400, "steuart": 30})


def test_only_a_word_the_other_reading_has_otherwise_is_found():
    ours = "at the ''hattle'' of {{sc|Worcester}} in 1651, he"
    [(a, b, other)] = differences(ours, "at the battle of Worcester in 1651, he")
    assert (ours[a:b], other) == ("hattle", "battle")


def test_a_word_broken_over_a_line_is_one_word():
    assert differences("the command of", "the com-\nmand of") == []


def test_a_rare_word_against_a_common_one_is_flagged_and_a_name_s_spelling_is_not():
    assert worth_a_look("hattle", "battle", BOOK)
    assert not worth_a_look("battle", "hattle", BOOK)
    assert not worth_a_look("Steuart", "Stewart", BOOK)


def test_an_old_spelling_made_modern_is_flagged():
    assert worth_a_look("every", "euery", Counter(every=9000, euery=5))
    assert not worth_a_look("every", "euery", Counter(every=9000))          # the other reading's slip


def test_a_word_the_book_oftener_prints_with_an_accent():
    assert accented(Counter({"françois": 142, "francois": 18, "role": 50, "rôle": 4})) == {"francois": "françois"}


def test_numbers_that_differ_are_flagged():
    assert worth_a_look("1651", "1657", BOOK)
    assert not worth_a_look("1651", "i65i", BOOK)


def test_every_page_in_the_pool_is_one_waiting_to_be_proofread():
    pool = json.loads(Path("desk/volunteers.json").read_text(encoding="utf-8"))
    pages = named_pages(pool["pages"])
    assert len(pages) == len(pool["pages"])
    for key in pages:
        page = supplied.read(*key)
        assert page["provenance"]["lifted"] and supplied.owner(page) == pool["from"]
