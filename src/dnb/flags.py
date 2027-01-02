"""Words worth a proofreader's second look, on a page Wikisource has not
proofread: where the Internet Archive's own reading of the same leaf
(tools/match_scans.py) has another word or number, and nothing else decides.

A flag is a pointer, not a verdict: either reading may be the wrong one.  Most
differences are the Archive's slips, so a word is flagged only if the Archive's
is a word this book prints often and ours one it hardly ever does; a number,
which no book can vouch for, whenever the two differ.  So is an old spelling
the Archive kept and ours made modern (euery, every); and, whatever the Archive
reads, a word the book oftener prints with an accent (Francois), which both
readings lose (vol. 22 p. 311, 2027-01-02).
"""
from __future__ import annotations

import difflib
import json
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

from wikikit.scan import supplied

#: A word is common at this many pages of the book, rare at no more than that.
COMMON, RARE = 25, 2
#: An accented form or an old spelling counts as the book's own at this many.
KNOWN = 3
_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")
#: Markup, blanked out character for character, so places in the text hold.
_MARKUP = re.compile(r"<[^<>]*>|\{\{[^{}|]*(?:\||\}\})|\[\[[^\[\]|]*\||''+|[{}\[\]]")
_BROKEN = re.compile(r"-[ \t]*\n\s*")


@lru_cache(maxsize=1)
def _book_words() -> Counter:
    """{word: how many of the book's pages have it}."""
    from wikikit.source_pages import load_pages
    seen: Counter = Counter()
    for p in load_pages()[0]:
        seen.update({w.lower() for w in _WORD.findall(_MARKUP.sub(" ", p.text))})
    return seen


def _words(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0).replace("’", "'"), m.start(), m.end()) for m in _WORD.finditer(text)]


def differences(ours: str, theirs: str) -> list[tuple[int, int, str]]:
    """(start, end, the Archive's reading) of each of our words it reads otherwise."""
    bare = _MARKUP.sub(lambda m: " " * len(m.group(0)), ours)
    a, b = _words(bare), _words(_BROKEN.sub("", theirs))
    out = []
    match = difflib.SequenceMatcher(None, [w for w, *_ in a], [w for w, *_ in b], autojunk=False)
    for op, i, j, k, n in match.get_opcodes():
        if op == "replace" and j - i == n - k:
            out += [(a[i + x][1], a[i + x][2], b[k + x][0]) for x in range(j - i)]
    return out


def worth_a_look(mine: str, other: str, book: Counter) -> bool:
    if any(c.isdigit() for c in mine + other):
        return mine.isdigit() and other.isdigit()
    if min(len(mine), len(other)) < 3 or mine.lower() == other.lower():
        return False
    if _old_form(mine) == _old_form(other):
        return book[other.lower()] >= KNOWN
    return book[mine.lower()] <= RARE and book[other.lower()] >= COMMON


def _old_form(word: str) -> str:
    """The word as spelt when u and v, and i, j and y, were one letter each."""
    return word.lower().translate(str.maketrans("vjy", "uii"))


def _bare(word: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))


@lru_cache(maxsize=1)
def _accented() -> dict[str, str]:
    """{a word without its accents: the accented form the book prints oftener}."""
    return accented(_book_words())


def accented(book: Counter) -> dict[str, str]:
    best: dict[str, str] = {}
    for word, n in book.items():
        bare = _bare(word)
        if bare != word and n >= KNOWN and n >= book[bare] and n > book.get(best.get(bare), 0):
            best[bare] = word
    return best


def _leaf_text(volume: int, page: int) -> str | None:
    """The Archive's reading of our page's leaf, or None."""
    import sys
    sys.path.insert(0, str(Path(__file__).parents[2] / "tools"))
    from match_scans import ocr
    runs = json.loads(Path("data/scan_pages.json").read_text(encoding="utf-8"))["volumes"][str(volume)]
    step = next((s for a, b, s in runs if a <= page <= b), None)
    return None if step is None else _ocr(ocr, volume)[page + step]


@lru_cache(maxsize=4)
def _ocr(read, volume: int) -> list[str]:
    return read(volume)


def _place(body: str, start: int, end: int) -> str:
    """Enough of the line to be found by: a number alone is anywhere."""
    a = body.rfind(" ", 0, max(0, start - 12)) + 1
    return body[a:end].split("\n")[-1].split("}}")[-1].split("''")[-1]


def page_flags(payload: dict) -> dict[str, list[dict]]:
    theirs = _leaf_text(payload["volume"], payload["page_number"])
    if theirs is None:
        return {}
    body, book, flags = supplied.page_parts(payload["raw_text"])[1], _book_words(), []
    for start, end, other in differences(body, theirs):
        if worth_a_look(body[start:end], other, book):
            flags.append({"text": _place(body, start, end),
                          "reason": f"Another reading of this scan has “{other}” here, not “{body[start:end]}”."})
    bare = _MARKUP.sub(lambda m: " " * len(m.group(0)), body)
    for word, start, end in _words(bare):
        usual = _accented().get(word.lower())
        if usual:
            flags.append({"text": _place(body, start, end),
                          "reason": f"The Dictionary more often prints “{usual}”: look for an accent."})
    return {"page": flags}
