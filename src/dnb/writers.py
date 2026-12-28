"""The DNB's lists of writers: who signs with which initials, as the book prints it.

Each volume opens (vol 64: after its memoir) with a LIST OF WRITERS — initials,
then the writer's name as the book gives it ("R. B. . . The Rev. Ronald
Bayne.").  It is the book's own roster: a signature `{{DNB RB}}` at the foot
of an entry binds to the row with those initials in that entry's volume.

Wikisource has the lists in three states — clean tables, dot-leader tables,
raw OCR text — and three volumes (42, 57, 59) not at all.  Every shape is the
same thing once flattened (`flatten`): initials, leaders or a cell break, the
name.  The book itself checks the parse: the initials are MADE FROM the name
(`agrees`), so "B. K. D." against "R. K. Douglas" is an OCR fault caught
without any other source.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass

from wikikit.source_pages import load_pages

_LIST = re.compile(r"list\s+of\s+(writers|contributors)", re.I)
_NOINC = re.compile(r"<noinclude>.*?</noinclude>", re.S)
_LINK = re.compile(r"\[\[[^|\]]*\|([^\]]*)\]\]|\[\[([^\]]*)\]\]")
_TEMPLATE = re.compile(r"\{\{\s*[^{}|]+\|((?:[^{}|]*\|)*)([^{}|]*)\}\}")
_BARE_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
_TAG = re.compile(r"<[^>]+>")
#: Tags that set type inside a line: "W. J. H-<small>Y</small>." is "W. J. H-Y."
_INLINE_TAG = re.compile(r"</?(?:small|big|b|i|u|span|sup|sub)\b[^>]*>", re.I)

#: One initial: a capital and a full stop, or the book's distinguishing forms
#: "B-e.", "C.-r.", "D'A.", "McC.", "M-T." — and OCR's "B."-for-"R." errors alike.
_INITIAL = r"(?:(?:Mc|M['’‘])?[A-ZÆŒ][a-z]?['’‘]?[A-Z]?\.?-?[A-Za-z]{0,3}\.)"
#: A name's particle, printed among the initials as in the name, without a
#: stop: "G. Le G. N." (G. Le Grys Norgate), "J. E. G. de M.", "E. im T." —
#: or cut to its letter: "H. v. L." (Henri van Laun).
_PARTICLE = r"(?:[Ll][eE]|[Dd]e|[Dd]u|[Ll]a|im|[Vv]an|[Vv]on|v\.)"
_INI_TOKEN = rf"(?:{_INITIAL}|{_PARTICLE}(?=\s))"
_LEADERS = re.compile(r"\s*(?:\.\s*){2,}|\s*…+\s*")
_LEAD = " ⟫ "
#: An entry with its leaders: initials, then ⟫, then the name up to the next one.
_ENTRY = re.compile(rf"(?P<ini>(?:{_INI_TOKEN}\s*){{1,6}})⟫\s*(?P<name>.*?)(?=\s*(?:{_INI_TOKEN}\s*){{1,6}}⟫|$)")
_TOKEN_INITIAL = re.compile(rf"^{_INITIAL}$|^{_PARTICLE}$|^(?:Mc|M['’‘])?[A-ZÆŒ][a-z]?$")

TITLES = {"the", "rev", "rev.", "late", "miss", "mrs", "mr", "sir", "professor", "canon", "colonel",
          "major", "captain", "dr", "lord", "lady", "right", "hon", "hon.", "bishop", "dean",
          "general", "admiral", "lieutenant-colonel", "very", "venerable", "archdeacon", "principal"}


@dataclass(frozen=True)
class Row:
    volume: int
    page: int
    initials: str      # as printed, normalised spacing: "G. A. A."
    name: str          # as printed, flattened: "The Rev. Ronald Bayne"
    agrees: str        # "full", "surname", or "no" — see `agrees`


def list_pages(volume: int) -> list[tuple[int, str]]:
    """The volume's list pages: those naming the list, and their neighbours
    that read as list lines (a heading lost to OCR does not lose its page)."""
    pages, _ = load_pages(volume, pages=range(1, 81), strict=False)
    by = {p.page: p.text for p in pages}

    def reads_as_list(text):
        """Most of its rows agree with themselves: a list, not an article
        that happens to mention one."""
        rs = rows_of(text)
        return len(rs) >= 5 and sum(agrees(i, n) != "no" for i, n in rs) >= 0.4 * len(rs)

    named = sorted(n for n, t in by.items() if _LIST.search(t) and reads_as_list(t))
    keep = set(named)
    for n in named:
        for m in (n - 1, n + 1):
            if m in by and m not in keep and reads_as_list(by[m]):
                keep.add(m)
    return [(n, by[n]) for n in sorted(keep)]


def flatten(text: str) -> list[str]:
    """A list page as lines of "INITIALS . . NAME" — markup, cells and wrappers
    flattened the same way for every shape."""
    # a table opened in a page's header can leave its first cell's bar there
    t = _NOINC.sub(lambda m: "\n|" if re.search(r"\n\|\s*</noinclude>$", m.group(0)) else "\n", text)
    t = html.unescape(t).replace("\xa0", " ")          # "W.&nbsp;B.&nbsp;O." is "W. B. O."
    t = t.replace("–", "-")                        # a tail's dash, however set: "W–t." is "W-t."
    t = re.sub(r"(?<=[A-Z])—(?=[a-z])", "-", t)
    t = re.sub(r"(?<=\b[A-Z]) \.(?=[A-Z])", ". ", t)     # "T .G. B." is "T. G. B."
    t = re.sub(r"\{\{\s*ts\|[^{}]*\}\}[ \t]*\|", "", t)   # a cell's style, "{{ts|it}}|"
    # spacing templates are space, not text: {{gap|1em}} unwrapped would read "1em"
    t = re.sub(r"\{\{\s*(?:gap|em|nop|nbsp|dhr|rule)\b[^{}]*\}\}", " ", t, flags=re.I)
    t = _LINK.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2), t)
    for _ in range(4):                                    # {{sc|x}}, {{left|x}} -> x
        t = _TEMPLATE.sub(lambda m: m.group(2), t)
    t = _BARE_TEMPLATE.sub(" ", t)
    t = _TAG.sub("\n", _INLINE_TAG.sub("", t))
    lines = []
    for row in re.split(r"^\s*\|-.*$", t, flags=re.M):      # a table row, or plain lines
        if re.search(r"^\s*[|!]", row, re.M):
            cells = []
            for line in row.split("\n"):
                line = line.strip()
                if line.startswith(("{|", "|}", "|+", "!")) or not line.startswith("|"):
                    continue
                cells += [c.strip() for c in line[1:].split("||")]
            cells = [c for c in cells if c]
            # cells come as initials, name, initials, name …
            for k in range(0, len(cells) - 1, 2):
                lines.append(f"{cells[k]} . . {cells[k + 1]}")
            if len(cells) % 2:
                lines.append(cells[-1])
        else:
            lines += [l.strip() for l in row.split("\n") if l.strip()]
    return lines


def _norm_initials(s: str) -> str:
    s = re.sub(r"\s+", " ", s.replace("’", "'").replace("‘", "'")).strip()
    return re.sub(r"\.(?=[A-Z])", ". ", s)


def _split_by_agreement(text: str) -> tuple[str, str] | None:
    """A line whose leaders OCR lost ("G. F. R. B. G. F. Russell Barker"):
    the initials run straight into a name that may itself begin with initials.
    The book settles it — try every split of the leading run of initials and
    keep the one whose initials agree with the name (the longest that agrees
    fully, else the longest that agrees on the surname)."""
    tokens = text.split()
    run = 0
    while run < len(tokens) and _TOKEN_INITIAL.match(tokens[run]):
        run += 1
    if run == 0 or run == len(tokens):
        return None
    best = {}
    for k in range(run, 0, -1):
        ini = " ".join(t if t.endswith(".") else t + "." for t in tokens[:k])
        name = " ".join(tokens[k:])
        verdict = agrees(ini, name)
        if verdict != "no" and verdict not in best:
            best[verdict] = (ini, name)
    return best.get("full") or best.get("surname") or \
        (" ".join(t if t.endswith(".") else t + "." for t in tokens[:run]), " ".join(tokens[run:]))


#: What the supplements' lists note of a writer since dead: "[Died 24 October
#: 1911.]", or a dagger before the name.  Neither is his name.
_SINCE_DEAD = re.compile(r"\[\s*Died\b[^\]]*\]?|^\W*†\s*")


def _clean_name(name: str) -> str:
    name = _SINCE_DEAD.sub("", name)
    return re.sub(r"\s+", " ", name).strip(" .,⟫")


#: A bishop signs his name and see, "John Ossory": the list prints both, then
#: who he is ("The Rt. Rev. John Henry Bernard, D.D., Bishop of Ossory").
_BISHOP = re.compile(r"^(?P<sig>[A-Z][a-z]+ [A-Z][a-z]+)\.?\s*⟫\s*(?P<name>.*\bBishop of\b.*)$", re.I)


def parse_line(line: str) -> list[tuple[str, str]]:
    """(initials, name) for each entry on a line — usually one, two where OCR
    ran the page's two columns together."""
    line = _LEADERS.sub(_LEAD, line.strip())
    bishop = _BISHOP.match(line)
    if bishop:
        return [(bishop["sig"], _clean_name(bishop["name"]))]
    # an initial whose own stop the leaders swallowed gets it back:
    # "R. E. A . . " and "R. B-l. . . ." -> "R. E. A. ⟫", "R. B-l. ⟫"
    line = re.sub(r"(?<=[A-Za-z])\s*⟫", ". ⟫", line)
    out = []
    starts = list(_ENTRY.finditer(line))
    head = line[:starts[0].start()] if starts else line
    if head.strip(" ⟫"):                                    # an entry with no leaders
        got = _split_by_agreement(head.strip(" ⟫"))
        if got:
            out.append((_norm_initials(got[0]), _clean_name(got[1])))
    for m in starts:
        name = _clean_name(m.group("name"))
        if name and not _LIST.search(name):
            if "⟫" not in m.group("name") and _TOKEN_INITIAL.match(name.split()[0]) and \
                    agrees(m.group("ini"), name) == "no":
                pass
            out.append((_norm_initials(m.group("ini")).strip(), name))
    return [(i, n) for i, n in out if len(n) >= 3 and re.search(r"[A-Za-z]{2}", n)]


#: A line holding only initials (OCR read the column of initials apart from
#: the column of names): tokens like "J.", "A-N", "W. A. J, A.", "E. I. 0..".
_LOOSE_INITIAL = r"(?:(?:Mc|M['’‘])?[A-Z0-9](?:[a-z]{1,2}|['’‘][A-Z]|-[A-Za-z]{1,3})?[.,]?)"
_INITIALS_ONLY = re.compile(rf"^(?:{_LOOSE_INITIAL}\s*){{1,6}}[\s.,<>;:]*$")
_HEADING = re.compile(r"LIST OF|IN THE .*VOLUME|^\s*VI?\s*$|^\s*[ivx]+\s*$", re.I)


def _initials_from_ocr(line: str) -> str:
    """An initials-only OCR line as initials: commas read for stops, a 0 for
    an O, trailing leaders dropped."""
    s = re.sub(r"[\s.,<>;:]+$", "", line.strip()).replace(",", ".").replace("0", "O")
    toks = s.split()
    return _norm_initials(" ".join(t if t.endswith(".") else t + "." for t in toks))


def _paired_blocks(lines: list[str]) -> tuple[list[tuple[str, str]], set[int]]:
    """Pages OCR'd column by column — a block of initials-only lines, then a
    block of name lines — paired in order.  Returns the pairs and the indexes
    of the lines they used."""
    pairs, used = [], set()
    i = 0
    while i < len(lines):
        if not _INITIALS_ONLY.match(lines[i]) or _HEADING.search(lines[i]):
            i += 1
            continue
        j = i
        while j < len(lines) and _INITIALS_ONLY.match(lines[j]):
            j += 1
        if j - i < 3:                          # a stray line, not a column of initials
            i = j
            continue
        k = j
        while k < len(lines) and k - j < j - i and not _INITIALS_ONLY.match(lines[k]):
            k += 1
        for a, b in zip(range(i, j), range(j, k)):
            pairs.append((_initials_from_ocr(lines[a]), _clean_name(lines[b])))
            used |= {a, b}
        i = k
    return pairs, used


def rows_of(text: str) -> list[tuple[str, str]]:
    lines = [l for l in flatten(text) if not _HEADING.search(l)]
    pairs, used = _paired_blocks(lines)
    return pairs + [e for n, line in enumerate(lines) if n not in used for e in parse_line(line)]


def agrees(initials: str, name: str) -> str:
    """Do the initials belong to the name, as the book makes them?  "full":
    every initial is a name word's first letter, in order, ending at the
    surname; "surname": only the last initial matches the surname (the name is
    printed with a title and no forenames: "The Rev. Canon Perry"); "no".
    Credentials after a comma ("F.S.A.") and titles are not name words."""
    # The initials' letters: one per initial, the book's distinguishing tail
    # ("B-e.", "W-t.") dropped; a Mac surname is its two capitals ("McC." = M C).
    letters = []
    # A particle ("de", "Le") is a letter here, as it is a word of the name.
    for tok in re.findall(rf"(?:Mc|M['’‘])?[A-ZÆŒ][^\s]*|(?<!\S){_PARTICLE}(?!\S)", initials):
        if re.fullmatch(_PARTICLE, tok):
            letters.append(tok[0].upper())
            continue
        tok = re.split(r"-(?=[a-z])", tok)[0]
        m = re.match(r"(?:Mc|M['’‘])([A-Z])", tok)
        letters += ["M", m.group(1)] if m else [c for c in re.findall(r"[A-ZÆŒ]", tok)][:2 if "-" in tok else 1]
    # credentials ("F.R.S", "LL.D", "K.C.B") come off whole before splitting:
    # split first, "F.R.S" would be three one-letter name words
    bare = re.sub(r"(?<!\S)(?:[A-Z][A-Za-z]?\.){2,}[A-Z]?\.?(?!\S)", " ", re.split(r",", name)[0])
    words = re.split(r"\s+", bare.replace(".", ". ").strip())
    # titles, and credentials printed after a stop ("Adamson. LL.D") are not name words
    words = [w for w in words if w and w.lower().strip(".") not in TITLES and w[0].isalpha()
             and not re.fullmatch(r"(?:[A-Z]{1,3}\.){2,}[A-Z]?\.?", w)]
    if not letters or not words:
        return "no"
    heads = []
    for w in words:
        mac = re.match(r"(?:Mac|Mc|M['’‘])(\w)", w)
        heads += ["M", mac.group(1).upper()] if mac else [w[0].upper()]
    if heads[-len(letters):] == letters:
        return "full"
    # a hyphened surname ("Heron-Allen") contributes its parts: E. H.-A.
    parts = [p[0].upper() for w in words for p in w.split("-") if p]
    if parts[-len(letters):] == letters:
        return "full"
    # "surname": the name is printed without (all) its forenames — the surname
    # matches the last initial and whatever forenames ARE printed appear among
    # the other initials, in order.  Printed forenames that contradict the
    # initials ("B. K. D." against "R. K. Douglas") are a "no".
    surname = words[-1]
    mac = re.match(r"(?:Mac|Mc|M['’‘])(\w)", surname)
    if not ((mac and letters[-1] == mac.group(1).upper()) or surname[0].upper() == letters[-1]):
        return "no"
    forenames, pool = [w[0].upper() for w in words[:-1]], iter(letters[:-1])
    return "surname" if all(f in pool for f in forenames) else "no"


def rows(volume: int) -> list[Row]:
    out = []
    for page, text in list_pages(volume):
        for ini, name in rows_of(text):
            out.append(Row(volume, page, ini, name, agrees(ini, name)))
    return out
