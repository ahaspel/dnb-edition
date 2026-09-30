"""Where a DNB heading ends: the subject's FULL NAME, not just the bold.

The Dictionary bolds only the surname it alphabetises by — the scan of vol 49
p. 304 shows **ROTHSCHILD,** in heavy bold and LIONEL NATHAN in ordinary
capitals — and Wikisource's `'''ROTHSCHILD''', LIONEL NATHAN {{sc|de}}` is
faithful to that.  But a biographical dictionary's title is its subject's full
name (decided 2026-09-30): the book's own volume indexes list "Rothschild,
Lionel Nathan de", and a surname alone would title dozens of SMITHs alike.  So
the heading runs on past the bold through the forenames — the markup travels
with it, so the heading still renders as printed.

This is the DNB's, not the engine's: EB1911 bolds the whole name, and what
follows its bold (`MOUNTSTEPHEN, GEORGE STEPHEN,` **BARON**) is body.

The run, after the bold: CAPITALS words (`SAMUEL`, `D'ARCY`, `D.D.`), and
small-capitals infixes (`{{sc|Sir}}`, `{{sc|de}}`) — an infix only when a
capitals word follows, so a trailing rank stays in the body (`ABOYNE,
{{sc|Viscount}} and Earl of.`; `TUFTON, SACKVILLE, ninth Earl of Thanet`).  It
counts only if it ends where a heading does: at the date or description `(`,
a `[See …]`, a comma or a period, an author link's `]]` perhaps first.
Measured 2026-09-30: completes 29,613 of 33,608 headings.
"""
from __future__ import annotations

import re

# Separators: spaces, one comma, or a single newline (a wrapped heading —
# `McDONNELL, Sir ALEXANDER` / `(1794–1875)`; never a blank line).
_SEP = re.compile(r"[ \t]*(?:,[ \t]*)?(?:\n(?![ \t]*\n)[ \t]*)?")
_WORD = re.compile(r"[^\s,;:(){}\[\]«»|]+")
_SMALL_CAPS = re.compile(r"\{\{(?:sc|asc|small[\s\-]?caps?)\|[^{}|]*\}\}", re.I)
_END = re.compile(r"\s*(?:\]\]\s*)?[(\[,.]")
_PARTICLE = re.compile(r"(?:[ \t]+\{\{(?:sc|asc|small[\s\-]?caps?)\|[^{}|]*\}\})+", re.I)


def _capitals(word: str) -> bool:
    """At least two letters, none lower case — a lone capital is no forename."""
    letters = [c for c in word if c.isalpha()]
    return len(letters) >= 2 and not any(c.islower() for c in letters)


def heading_end(opening: str, bold_end: int) -> int:
    """Where the heading whose bold run ends at `bold_end` really ends."""
    committed = pos = bold_end
    while True:
        at = _SEP.match(opening, pos).end()
        if at == pos and pos != bold_end and not opening.startswith("{{", at):
            break                                   # tokens must be separated
        sc = _SMALL_CAPS.match(opening, at)
        if sc:
            pos = sc.end()                          # provisional until a word follows
            continue
        w = _WORD.match(opening, at)
        if not w or not _capitals(w.group(0)):
            break
        word = w.group(0)
        # A period that ENDS a word is punctuation (`LAMBE.`); one inside an
        # abbreviation belongs to it (`D.D.`).
        if word.endswith(".") and "." not in word[:-1]:
            word = word[:-1]
        committed = pos = at + len(word)
    if committed == bold_end:
        return bold_end
    # A name's closing PARTICLE, in small capitals and joined by a space only —
    # `LIONEL NATHAN {{sc|de}}`, as the index lists "Lionel Nathan de".  After
    # a comma it is a rank (`WALTER, {{sc|Earl of Tarras}}`), and stays body.
    particle = _PARTICLE.match(opening, committed)
    if particle and _END.match(opening, particle.end()):
        return particle.end()
    return committed if _END.match(opening, committed) else bold_end
