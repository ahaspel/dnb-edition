"""Where a DNB heading ends: the subject's FULL NAME, not just the bold.

The Dictionary bolds only the surname it alphabetises by — the scan of vol 49
p. 304 shows **ROTHSCHILD,** in heavy bold and LIONEL NATHAN in ordinary
capitals — and Wikisource's `'''ROTHSCHILD''', LIONEL NATHAN {{sc|de}}` is
faithful to that.  But a biographical dictionary's title is its subject's full
name (decided 2026-09-30): the book's own volume indexes list "Rothschild,
Lionel Nathan de", and a surname alone would title dozens of SMITHs — or
twelve ADAMs — alike.  So the heading runs on past the bold through the rest
of the name; the markup travels with it, so it still renders as printed.

This is the DNB's, not the engine's: EB1911 bolds the whole name, and what
follows its bold (`MOUNTSTEPHEN, GEORGE STEPHEN,` **BARON**) is body.

THE COMMA LINE (decided 2026-09-30).  After the bold, the name runs through:
  * CAPITALS words — forenames (`SAMUEL`, `D'ARCY`, `D.D.`);
  * small capitals joined WITHOUT a comma — part of the name, as the index
    gives it: `ANNE {{sc|of Bohemia}}`, `ADAM {{sc|the Carthusian}}`,
    `LIONEL NATHAN {{sc|de}}`, `ADOLPHUS FREDERICK {{sc|Duke of Cambridge}}`;
  * small capitals AFTER a comma only as an infix before a capitals word
    (`GORDON, {{sc|Sir}} ROBERT`) — a trailing one is a rank, and body
    (`SCOTT, WALTER, {{sc|Earl of Tarras}}`, `ABOYNE, {{sc|Viscount}} and …`);
  * `or` before a capitals or small-capitals alternative
    (`MAURICE or MORRIS`, `{{sc|Levita}} or {{sc|Diaconus}}`).
Anything else — a lower-case word (`first Duke of Chandos`, `called Bata`),
`(`, `[` — ends it, and the run counts only where a heading ends: at `(`, `[`,
a comma or a period, an author link's `]]` perhaps first.  Being the DNB's own
rule, it can be moved without touching any other book.
"""
from __future__ import annotations

import re

# Separators: spaces, one comma, or a single newline (a wrapped heading —
# `McDONNELL, Sir ALEXANDER` / `(1794–1875)`; never a blank line).
_SEP = re.compile(r"[ \t]*(?:,[ \t]*)?(?:\n(?![ \t]*\n)[ \t]*)?")
_OR = re.compile(r"or[ \t]+")
_WORD = re.compile(r"[^\s,;:(){}\[\]«»|]+")
_SMALL_CAPS = re.compile(r"\{\{(?:sc|asc|small[\s\-]?caps?)\|[^{}|]*\}\}", re.I)
_LINK_CLOSE = re.compile(r"\s*\]\]")
_END = re.compile(r"\s*(?:\]\]\s*)?[(\[,.]")


def _capitals(word: str) -> bool:
    """At least two letters, none lower case — a lone capital is no forename."""
    letters = [c for c in word if c.isalpha()]
    return len(letters) >= 2 and not any(c.islower() for c in letters)


def heading_end(opening: str, bold_end: int) -> int:
    """Where the heading whose bold run ends at `bold_end` really ends: at the
    end of the name, and past the `]]` of an author link that ends with it
    (`afterwards [[Author:…|«B»HALLIWELL-PHILLIPPS«/B», JAMES ORCHARD]]`)."""
    end = _name_end(opening, bold_end)
    close = _LINK_CLOSE.match(opening, end)
    if close and opening.count("[[", 0, end) > opening.count("]]", 0, end):
        return close.end()
    return end


def _name_end(opening: str, bold_end: int) -> int:
    """Where the full name ends."""
    committed = pos = bold_end   # the end of the last CAPITALS word taken
    closing = None               # the end of small capitals that may close the name
    while True:
        sep = _SEP.match(opening, pos)
        at = sep.end()
        if at == pos and pos != bold_end and not opening.startswith("{{", at):
            break                                   # tokens must be separated
        comma = "," in sep.group(0)
        alt = _OR.match(opening, at)
        if alt:                                     # `MAURICE or MORRIS`
            at = alt.end()
            comma = False           # `, or` introduces an alternative, not a rank
        sc = _SMALL_CAPS.match(opening, at)
        if sc:
            pos = sc.end()
            # Joined without a comma, small capitals may close the name; after
            # a comma they are an infix at most, kept only if a word follows.
            closing = pos if not comma else None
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
        closing = None
    if closing is not None and _END.match(opening, closing):
        return closing
    if committed != bold_end and _END.match(opening, committed):
        return committed
    return bold_end
