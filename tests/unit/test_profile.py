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


def test_the_dnb_has_no_article_detector_yet():
    """The DNB marks articles with `<section>` runs, not typography; its
    detector arrives in Phase 2, and until then detection refuses it."""
    from wikikit.pipeline.stages.super_detect import detect_boundaries
    with pytest.raises(NotImplementedError, match="names no article detector"):
        detect_boundaries(1)


def test_the_dnb_has_no_domain_yet():
    """An absent name must fail, never print 'None' into a published file."""
    with pytest.raises(LookupError):
        DNB.need("site")


def test_the_dnb_declares_no_data_yet():
    """A declaration is a promise; the DNB has made none."""
    assert not DNB.data_files
    assert not DNB.has_data("corrections.json")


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
