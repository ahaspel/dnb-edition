"""The DNB's profile: the facts this book tells the engine.  The engine's own
side (selection, refusal, declared data) is tested in wikikit, against a
fixture book.
"""
import pytest

from dnb import DNB
from wikikit.corpora import current_corpus


def test_the_committed_book_is_the_dnb():
    """book.env names the DNB.  The engine has no default: the book is named
    by the repository that builds it."""
    assert current_corpus() is DNB


@pytest.mark.parametrize("volume,expected", [
    # the original series — zero-padded
    (1, "Page:Dictionary of National Biography volume 01.djvu/5"),
    (63, "Page:Dictionary of National Biography volume 63.djvu/5"),
    # 1901 supplement — ROMAN numerals, and a different separator
    (64, "Page:Dictionary of National Biography. Sup. Vol I (1901).djvu/5"),
    (66, "Page:Dictionary of National Biography. Sup. Vol III (1901).djvu/5"),
    # 1912 — arabic, NOT zero-padded, and called the Second Supplement
    (67, "Page:Dictionary of National Biography, Second Supplement, volume 1.djvu/5"),
    (69, "Page:Dictionary of National Biography, Second Supplement, volume 3.djvu/5"),
    # 1927 — no volume number at all
    (70, "Page:Dictionary of National Biography, Third Supplement.djvu/5"),
    # the errata, a source in its own right
    (71, "Page:Dictionary of National Biography. Errata (1904).djvu/5"),
])
def test_dnb_names_its_volumes_five_different_ways(volume, expected):
    """A format string would have fitted the main series and silently
    mis-addressed all eight supplement volumes."""
    assert DNB.page_title(volume, 5) == expected


def test_dnb_refuses_a_volume_it_does_not_have():
    with pytest.raises(ValueError, match="volumes 1-71"):
        DNB.page_title(72, 1)


def test_the_dnb_names_its_article_detector():
    """Entries start at the headword (dnb/boundaries.py), not the sections."""
    from dnb.boundaries import article_starts
    assert DNB.article_starts is article_starts


def test_the_dnb_lives_under_a_path_of_its_host():
    """dnb1900.org: a domain of its own, so every address the engine writes
    for this book starts at the root."""
    assert DNB.need("site") == "https://dnb1900.org"
    assert DNB.root == ""


def test_the_dnb_has_no_slug_yet():
    """An absent name must fail, never print 'None' into a published file."""
    with pytest.raises(LookupError):
        DNB.need("slug")


def test_every_file_the_dnb_declares_exists():
    """A declaration is a promise."""
    assert DNB.data_files == {"corrections.json", "notes.json", "templates/scan_page.md", "signatures.json", "hyphen_map.json",
                              "writer_rulings.json", "writer_lives.json", "pages_read.json"}
    for name in DNB.data_files:
        assert DNB.data(name).is_file(), name


def test_every_note_is_well_formed():
    """A place with two sides, keyed 'vol:page', and a note that says whose it
    is.  No hover note is left: the Errata are footnotes."""
    import json
    import re
    notes = json.loads(DNB.data("notes.json").read_text(encoding="utf-8"))
    for key, entries in notes.items():
        if key.startswith("_"):
            continue
        assert re.fullmatch(r"\d+:\d+", key), key
        for n in entries:
            assert set(n) == {"before", "after", "note"} and all(n.values()), (key, n)
            for one in n["note"].split("</ref><ref>"):
                assert one.startswith(("Errata, 1904: ", "Later printing: ")), (key, one)
                assert one.count("{{") == one.count("}}") and one.count("[[") == one.count("]]"), (key, one)
                assert "\n" not in one, (key, one)


def test_every_correction_is_well_formed():
    """Each is a literal from→to with a reason, keyed 'vol:page', and changes
    something."""
    import json
    fixes = json.loads(DNB.data("corrections.json").read_text(encoding="utf-8"))
    entries = {k: v for k, v in fixes.items() if not k.startswith("_")}
    assert entries
    for key, items in entries.items():
        vol, page = key.split(":")
        assert 1 <= int(vol) <= 71 and int(page) > 0, key
        for c in items:
            assert c["from"] and c["from"] != c["to"] and c["why"], (key, c)


def test_the_page_manifest_covers_every_volume():
    """A missing volume means a silently short import, not an error."""
    assert DNB.volumes == list(range(1, 72))
    assert all(n > 0 for n in DNB.pages.values())


def test_dnb_totals_match_what_was_measured():
    """33,824 pages, read from the DjVu files through the Wikisource API."""
    assert sum(DNB.pages.values()) == 33_824
    assert sum(DNB.pages[v] for v in range(1, 64)) == 29_232   # the original series
    assert sum(DNB.pages[v] for v in range(64, 67)) == 1_510   # 1901
    assert sum(DNB.pages[v] for v in range(67, 70)) == 2_118   # 1912
    assert DNB.pages[70] == 650                                # 1927
    assert DNB.pages[71] == 314                                # the Errata


def test_the_dnb_reads_from_its_own_directory():
    from wikikit.source_pages import raw_dir, volume_dir
    assert raw_dir().as_posix() == "data/raw/dnb"
    assert volume_dir(65).as_posix() == "data/raw/dnb/vol_65"


def test_the_dnb_writes_under_its_own_root():
    assert DNB.derived("articles").as_posix() == "data/derived/articles"
    assert DNB.images().as_posix() == "data/images"


def test_the_article_span_keeps_front_and_back_matter_out():
    """Checked page by page (2026-09-30); the two cases reviewed by eye are
    pinned, so a regenerated table cannot silently lose them."""
    span = DNB.article_pages
    assert sorted(span) == list(range(1, 71))      # vol 71, the Errata: no span
    assert span[18] == (7, 448)                    # FINAN runs onto p. 448
    assert span[27][1] == 436                      # p. 437 duplicates p. 429
    assert all(1 <= a < b <= DNB.pages[v] for v, (a, b) in span.items())
