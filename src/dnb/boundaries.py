"""Where the Dictionary's entries start: its HEADWORD, not its `<section>` runs.

The engine asks each book where its articles start (`Corpus.article_starts`)
and hands it the volume's clean stream with its page and section keys.  The
DNB answers by typography, as EB1911 does: an entry opens a paragraph with its
headword in bold capitals —

    «B»JOHNSON«/B», SAMUEL (1709–1784), lexicographer …
    «B»EDWARD«/B» or «B»EADWARD«/B», called the Confessor …
    [[Author:Robert Abbot|«B»ABBOT«/B», ROBERT]] (1588?–1662?), divine …
    «B»ABOYNE«/B», Viscount and Earl of. [See Gordon.]

WHY NOT THE SECTIONS (census 2026-09-30, docs/dnb_project.md): Wikisource's
section names are unreliable — 4,204 sections split by name spelling, 14 new
entries under the previous entry's name — and about 2,150 entries have no
section of their own: 2,105 cross-reference entries and ~45 biographies that
share a neighbour's.  A section rule merges or glues all of them.

A headword is BOLD, and its FIRST WORD is CAPITALS.  Only the first word: the
rest may carry lower case — `EDWIN or EADWINE`, `POCKRICH, POKERIDGE, or
PUCKERIDGE`, `AYLESFORD, Earl of` — and the first word may be a Scottish or
Irish name printed with a small c (`McARTHUR`, `M'CRIE`: ~75, all in the Mc
volumes; `MacCUNN`, `MacGREGOR` in the 1912–21 supplement).  Two lookalikes are not headwords:
  * bold SMALL capitals, `«B»{{sc|Hugford, Ferdinando Enrico}}«/B»` — a relative
    treated inside another entry, or in-entry emphasis (`«B»{{sc|Bacon's
    Works}}«/B» may be divided …`);
  * bold whose first word is not capitals — title pages (`«B»New York«/B»`).
An entry whose headword LOST its bold in transcription (e.g. `LAMBE, JOHN (d.
1628)`) is a source correction, not a looser rule: unbolded capitals also open
continuations (`MSS. British Museum …`).

Where: at the start of a line, or directly after a section begin — a few
dozen headwords follow their `<section begin>` without a line break.  NOT a
bold line that CONTINUES a headword wrapped after `or`:

    «B»BRICMORE«/B», «B»BRICHEMORE«/B», or
    «B»BRYGEMOORE«/B», H—— (14th cent.) …
"""
from __future__ import annotations

import re

_BOLD = re.compile(
    r"(?:\[\[\s*[Aa]uthor\s*:[^|\]\n]*\|\s*)?"      # inside an author link, or not
    r"«B»(?:\[\[\s*[Aa]uthor\s*:[^|\]\n]*\|\s*)?"   # the link may sit inside the bold
    r"([^«\n]{2,80}?)(?:\]\])?«/B»")

_LINE_HEAD = re.compile(r"(?m)^[ \t]*")
_WHITESPACE = re.compile(r"[ \t\n]*")
# The first word of the bold: up to a space or the punctuation that ends a
# surname (`KER,` `ST.` `EDWIN or`), with a Mc / Mac / M' prefix set aside.
_FIRST_WORD = re.compile(r"\s*(?:Ma?c(?=[A-Z])|M['’])?([^\s,.;(]+)")
# A line that ends a headword still being written: `…, or` wraps it.
_WRAPS = re.compile(r"\bor[ \t]*\n[ \t]*$")


def _is_headword(stream: str, at: int) -> bool:
    """A bold run at `at` whose FIRST WORD is capitals — at least two capital
    letters and no lower-case one — and which holds no template, since small
    capitals are `{{sc|…}}`.  Case is asked of each character, not a range:
    Latin Extended-A interleaves its capitals and small letters."""
    m = _BOLD.match(stream, at)
    if not m or "{" in m.group(1):
        return False
    first = _FIRST_WORD.match(m.group(1))
    word = first.group(1) if first else ""
    return (not any(c.islower() for c in word)
            and sum(c.isupper() for c in word) >= 2)


def article_starts(stream: str, page_keys: list, section_keys: list) -> list[int]:
    """Offsets in `stream` where an entry's headword begins."""
    starts = set()
    for line in _LINE_HEAD.finditer(stream):
        at = line.end()
        if _is_headword(stream, at) and not _WRAPS.search(stream, max(0, at - 40), at):
            starts.add(at)
    for off, _name in section_keys:
        at = _WHITESPACE.match(stream, off).end()
        if _is_headword(stream, at):
            starts.add(at)
    return sorted(starts)
