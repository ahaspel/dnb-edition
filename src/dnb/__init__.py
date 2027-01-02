"""The Dictionary of National Biography, as a book this engine builds.

Moved out of the engine's corpora.py (wikikit step 4), and out of
britannica-edition into this repository of its own.  Selected by this
repository's ``book.env`` (``WIKIKIT_CORPUS=dnb:DNB``); the database URL is in
its private ``.env``.
"""
from __future__ import annotations

from wikikit.scan.vocabulary import Construct
from wikikit.corpora import Corpus
from wikikit.xrefs.cues import after, before

from dnb.boundaries import article_starts
from dnb.headings import heading_end
from dnb.links import own_link, settle_link


def _bind_contributors(session, payloads):
    """`dnb.contributors.bind_contributors`, imported when the post-export pass
    calls it: that module reads the export's paths, which need this profile."""
    from dnb.contributors import bind_contributors
    return bind_contributors(session, payloads)


def _page_scan(volume, page):
    """`dnb.scans.scan`, imported when a transcription asks for a page."""
    from dnb.scans import scan
    return scan(volume, page)


def _page_scan_url(volume, page):
    from dnb.scans import scan_url
    return scan_url(volume, page)


def _page_layout(volume, page):
    from dnb.scans import page_layout
    return page_layout(volume, page)

# --- how many scanned pages each volume has ----------------------------------
# The DNB's were measured from the DjVu files themselves through the Wikisource
# API, all 71 volumes resolving, 33,824 pages in total.

_DNB_PAGES = {
    1: 504, 2: 472, 3: 474, 4: 472, 5: 462, 6: 490,
    7: 465, 8: 466, 9: 474, 10: 466, 11: 482, 12: 463,
    13: 462, 14: 467, 15: 468, 16: 430, 17: 458, 18: 454,
    19: 453, 20: 454, 21: 452, 22: 460, 23: 460, 24: 468,
    25: 468, 26: 454, 27: 441, 28: 450, 29: 463, 30: 452,
    31: 454, 32: 451, 33: 453, 34: 456, 35: 454, 36: 453,
    37: 476, 38: 461, 39: 461, 40: 457, 41: 463, 42: 470,
    43: 462, 44: 464, 45: 472, 46: 461, 47: 456, 48: 449,
    49: 504, 50: 468, 51: 473, 52: 424, 53: 491, 54: 453,
    55: 494, 56: 459, 57: 467, 58: 477, 59: 465, 60: 475,
    61: 482, 62: 457, 63: 466, 64: 500, 65: 468, 66: 542,
    67: 678, 68: 702, 69: 738, 70: 650, 71: 314,
}

_ROMAN = {1: "I", 2: "II", 3: "III"}


# --- which pages hold entries (Corpus.article_pages) ------------------------
# The walk admits only these pages, so front matter (title pages, prefatory
# notes, lists of writers, the 1901 and 1927 supplements' memoirs) and back
# matter (each volume's INDEX, 'END OF THE … VOLUME', advertisements) never
# enter an entry.  Derived 2026-09-30 from the text — first page: the first
# headword's; last page: the page where the last entry ends (its signature, or
# its own line for a closing cross-reference) — then checked page by page
# against what follows: blank pages, the index, back matter.  Two exceptions
# reviewed by eye: vol 18 runs to p. 448 (FINAN is unsigned and continues onto
# it); vol 27's p. 437 is an unproofread DUPLICATE of p. 429 bound at the back,
# and stays out.  Vol 71, the Errata, has no span: it is apparatus, not
# entries, and the build does not walk it as articles.
_ARTICLE_PAGES = {
    1: (15, 488), 2: (13, 460), 3: (7, 468), 4: (5, 468), 5: (9, 456), 6: (13, 483),
    7: (7, 459), 8: (5, 462), 9: (7, 466), 10: (9, 464), 11: (7, 476), 12: (7, 458),
    13: (7, 457), 14: (7, 462), 15: (7, 456), 16: (8, 425), 17: (7, 453), 18: (7, 448),
    19: (7, 447), 20: (7, 446), 21: (7, 446), 22: (7, 450), 23: (9, 450), 24: (15, 454),
    25: (7, 457), 26: (7, 450), 27: (7, 436), 28: (7, 444), 29: (7, 458), 30: (7, 446),
    31: (7, 448), 32: (7, 445), 33: (7, 447), 34: (7, 450), 35: (7, 448), 36: (7, 448),
    37: (15, 461), 38: (7, 456), 39: (7, 452), 40: (7, 452), 41: (7, 456), 42: (7, 464),
    43: (7, 452), 44: (13, 454), 45: (9, 459), 46: (7, 456), 47: (7, 450), 48: (7, 444),
    49: (7, 496), 50: (13, 462), 51: (9, 465), 52: (11, 419), 53: (7, 486), 54: (8, 448),
    55: (7, 486), 56: (7, 454), 57: (7, 462), 58: (9, 465), 59: (7, 460), 60: (7, 469),
    61: (7, 478), 62: (7, 451), 63: (25, 455), 64: (63, 488), 65: (13, 460), 66: (15, 532),
    67: (21, 664), 68: (21, 689), 69: (11, 732), 70: (27, 626),
}


# --- the Dictionary of National Biography -------------------------------------
# Volume numbers are OURS, not the book's, because the pipeline is keyed on
# `volume: int` throughout and the DNB's own numbering restarts at each
# supplement.  The mapping is the corpus profile's whole job.
#
#    1-63  the original 1885-1900 series
#   64-66  the 1901 supplement          (the book calls them Sup. Vol I-III)
#   67-69  the 1912 supplement          (the book calls it the Second Supplement)
#      70  the 1927 supplement          (the Third Supplement, one volume)
#      71  the 1904 Errata
#
# The errata volume is a source in its own right: 314 transcribed pages holding
# some 9,000 corrections, each already keyed to its article by a `<section begin=>`
# its transcribers wrote.  Those of fact are footnotes (`data/notes.json`)
# — the first edition stays as printed and the correction travels beside it;
# a mere slip of spelling is corrected in the text (`data/corrections.json`).
# Rewriting the body would destroy the distinction between what the first
# edition said and what its editors later corrected.

def _dnb_scan(volume: int) -> str:
    if 1 <= volume <= 63:
        return f"Dictionary of National Biography volume {volume:02d}.djvu"
    if 64 <= volume <= 66:
        return f"Dictionary of National Biography. Sup. Vol {_ROMAN[volume - 63]} (1901).djvu"
    if 67 <= volume <= 69:
        return f"Dictionary of National Biography, Second Supplement, volume {volume - 66}.djvu"
    if volume == 70:
        return "Dictionary of National Biography, Third Supplement.djvu"
    if volume == 71:
        return "Dictionary of National Biography. Errata (1904).djvu"
    raise ValueError(f"the DNB has volumes 1-71; got {volume}")


#: What Wikisource's people wrote that the desk must show (`wikikit.scan.lift`):
#: a link to a life, words broken over a page's end, Victoria's marginal heads.
_FETCHED_MARKUP = (
    Construct("dnb lkpl", "{{DNB lkpl|", "}}", "a link to a life", args=("Glover, George", "his brother"), fetched=True),
    Construct("hws", "{{hws|", "}}", "a word begun on this page", args=("inti", "whole word"), fetched=True),
    Construct("hwe", "{{hwe|", "}}", "a word ended on this page", args=("mate", "whole word"), fetched=True),
    Construct("pt shoulder heading", "{{PT Shoulder Heading|", "}}", "a marginal heading", fetched=True),
    Construct("small", "<small>", "</small>", "small type", fetched=True),
)

DNB = Corpus(
    key="dnb",
    title="Dictionary of National Biography",
    scan_name=_dnb_scan,
    pages=_DNB_PAGES,
    raw_dir="dnb",
    # Where entries start: a paragraph opening with a bold capitals headword
    # (dnb/boundaries.py) — not the `<section>` runs, which do not mark them.
    article_starts=article_starts,
    article_pages=_ARTICLE_PAGES,
    # Where a heading ends: the subject's full name, past the bold surname
    # (dnb/headings.py).
    heading_end=heading_end,
    # Who wrote what: each signature bound to its volume's LIST OF WRITERS
    # (dnb/contributors.py); the signatures render from data/signatures.json.
    bind_contributors=_bind_contributors,
    # How it refers to its own entries.
    # "William Maitland [q. v.]"; and, for a life in a supplement, "[q. v. Suppl. I]".
    reference_cues=(
        *before("[q. v.]"),
        *before("[q. v. Suppl. I]", volumes=(64, 65, 66)),
        *before("[q. v. Suppl. II]", volumes=(67, 68, 69)),
        *before("[q. v. Suppl. III]", volumes=(70,)),
        *before("[q. v. Suppl.]", volumes=(64, 65, 66, 67, 68, 69, 70)),
        # "[See Maitland, Thomas]", as he is filed; its other "see"s cite books.
        *after("[see", "(see", small_caps=True)),
    articles_are_people=True,
    # An index of lives by occupation (dnb/topics.py, tools/lives.py).
    topics=True,
    topics_note="The Dictionary printed no classified index. These groups are ours, and a life may stand in several.",
    settle_link=settle_link,
    own_link=own_link,
    # Pages the book transcribes itself: the Wikisource DjVu, or an Archive
    # leaf where that file is poor (dnb/scans.py).
    scan_constructs=_FETCHED_MARKUP,
    page_scan=_page_scan,
    page_scan_url=_page_scan_url,
    # The lists of writers print two columns (dnb/scans.py).
    page_layout=_page_layout,
    # Transcription faults, corrected before anything reads the source.
    data_files=frozenset({"corrections.json", "notes.json", "templates/scan_page.md", "signatures.json",
                          "hyphen_map.json", "writer_rulings.json", "writer_lives.json",
                          "pages_read.json"}),
    # Under this repository's root — a book of its own, so no other book's
    # outputs can share them.
    derived_dir="data/derived",
    images_dir="data/images",
    # The site: a domain of its own, as every book has.
    site="https://dnb1900.org",
    work_name="Dictionary of National Biography",
    edition_label="1885–1927",
    monogram="DNB",
    contributor_example="Lee",
    one_alphabet=True,
    curly_quotes=True,
    curly_singles=True,
    text_face='"Greek Didot", "Latin Modern", Georgia',  # its files and face.css are in site/
    site_dir="site",
    search_index="dnb",
    # public: it can only search, and only this index
    search_key="9f7a2cb3213ec89193651370383e2389aca86001a9a23e98cdafde8668e476a6",
    # Not yet: no analytics site and no volume-scan address.  Empty, not absent.
    analytics_code="",
    volume_scans_url="",
)
