"""What the links of Wikisource's transcribers mean in the DNB.

`{{DNB lkpl|Cromwell, Oliver (1599-1658)|the Protector}}` names a page of the
book too (its year= says which supplement), and that page's name is the name of
the section the life was transcribed in, so the life's own address answers it:
no two Oliver Cromwells to choose between.

`[[Hastings, Selina (DNB00)|Selina Hastings, countess of Huntingdon]]` names a
page of the book, and the life so titled is the one meant, whatever else its
words fit.  `[[w:Padua|Padua]]` names an article of Wikipedia, which is a life of
ours only where the whole name is: a surname alone made links of towns."""
from __future__ import annotations

import functools
import hashlib
import json
import re
from collections import defaultdict

from wikikit.corpora import current_corpus
from wikikit.export.article_json import _section_slug
from wikikit.xrefs.normalizer import normalize_xref_target

#: The page name's suffix -> the volumes of that part of the work.
_VOLUMES = {"00": range(1, 64), "01": range(64, 67), "12": range(67, 70), "27": range(70, 71)}
_PAGE = re.compile(r"^(?P<title>.*?)\s*\(DNB ?(?P<part>\d\d)\)\s*$")
_WIKIPEDIA = re.compile(r"^:?w:\s*(?P<name>.+)$", re.I)
#: A bare pointer: "[See «SC»«LN:Hastings, Selina (DNB00)|…", or its name unlinked.
_SEE = re.compile(r"\[\s*See\s+(?:under\s+)?(?:«\w+»)*(?:«LN(?:\[\w+\])?:)?([^|«\]]+)", re.I)
_A_POINTER_IS_SHORT = 600
_ITS_YEARS_ARE_WITHIN = 260
_RANK = {"sir", "lord", "lady", "saint", "st", "dame", "dr", "bishop"}
_TAIL = re.compile(r"\d+-\d+-([0-9a-f]{6})\b")          # "61-0207-8a3b64.json"
_YEAR = re.compile(r"\d{3,4}")
_NUMERAL = re.compile(r"^(?:[ivx]+)$")
_OUR_CROWNS = re.compile(r"\b(?:england|scotland|britain|united kingdom|ireland|wales)\b")


_LKPL = re.compile(r"\{\{\s*DNB[\s_]+lkpl\s*\|(?P<slots>.*)\}\}\s*$", re.I | re.S)
_FILED = re.compile(r"filed: (?P<name>[^;]+)")
_NAMED_SLOT = re.compile(r"^\s*(\w+)\s*=\s*(.*?)\s*$", re.S)


def own_link(raw: str) -> str | None:
    """`{{DNB lkpl|Page|words|year=12}}` -> "Page (DNB12)", as a plain link names it."""
    m = _LKPL.match(raw)
    if not m:
        return None
    part, page = "00", None
    for slot in m["slots"].split("|"):
        named = _NAMED_SLOT.match(slot)
        if named:
            part = named[2] if named[1] == "year" and named[2] in _VOLUMES else part
        elif page is None:
            page = slot.partition("#")[0].strip()
    return f"{page} (DNB{part})" if page else None


def _address(page: str) -> str:
    """The tail of the address a life transcribed as section ``page`` has."""
    return hashlib.sha1(_section_slug(page).encode("utf-8")).hexdigest()[:6]


def _alike(page: str, title: str) -> bool:
    """Could page "Kirkcaldy, William" be the life titled KIRKALDY, SIR WILLIAM?
    The address is six digits, and two names in some thousands share one."""
    theirs, ours = _words(page), _words(title)
    return bool(set(theirs) & set(ours)) or any(a[:3] == b[:3] for a in theirs for b in ours)


def _as_spoken(page: str) -> str:
    """"Hall, Spencer T. (1812-1885)" -> "Spencer T. Hall (1812-1885)"."""
    name, paren, years = page.partition("(")
    surname, _, forenames = name.strip().partition(",")
    return f"{forenames.strip()} {surname} {paren}{years}".strip()


def _key(title: str) -> str:
    return " ".join(re.findall(r"\w+", normalize_xref_target(title).replace("'", "")))


def _words(name: str) -> list[str]:
    return [w for w in _key(name).lower().split() if w not in _RANK]


def names_this_life(name: str, title: str) -> bool:
    """Is Wikipedia's article ``name`` ("John Dunning, 1st Baron Ashburton")
    the person our ``title`` ("DUNNING, JOHN") names?"""
    head = _words(re.split(r"[,(]", name.replace("_", " "))[0])
    surname, comma, rest = title.partition(",")
    ours = _words(title)
    if "the" in head[1:] and not set(head) <= set(ours):       # William Pitt the Younger
        head = head[:head.index("the", 1)]
    if len(head) < 2:
        return False
    if _NUMERAL.match(head[1]):                                # a king, and of where
        return head[:2] == ours[:2] and (
            set(head) <= set(ours) or len(head) == 2 or bool(_OUR_CROWNS.search(name.lower())))
    if not comma:
        return set(head) <= set(ours)
    first = _words(rest)[:1]
    return head[-1] in _words(surname) and first == head[:1] or sorted(head) == sorted(ours)


def settle_link(rows: list):
    lives, addressed, titles = defaultdict(list), defaultdict(list), {}
    for r in rows:
        titles[r["filename"]] = r["title"]
        lives[frozenset(_words(r["title"]))].append(r)
        tail = _TAIL.match(r["filename"])
        addressed[tail and tail[1]].append(r)

    @functools.cache
    def body(filename: str) -> str:
        return json.loads((current_corpus().derived("articles") / filename).read_text(encoding="utf-8"))["body"]

    def opening(filename: str) -> str:
        return body(filename)[:_ITS_YEARS_ARE_WITHIN]

    def another_time(title: str, picked: str) -> bool:
        """Do the years in the page's name rule out the life picked?"""
        named, theirs = (set(map(int, _YEAR.findall(s))) for s in (title.partition("(")[2], opening(picked)))
        return bool(named and theirs) and min(abs(a - b) for a in named for b in theirs) > 5

    def titled(title: str, part: str, picks=lambda: ()) -> str | None:
        """The one life of that page name; else the one so called, of those
        years.  Of several, the first of ``picks()`` that is among them; and
        where the part named has none, theirs before another part's."""
        name, _, years = title.partition("(")
        years = set(_YEAR.findall(years))
        named = [r for r in addressed.get(_address(title), []) if _alike(name, r["title"])]
        called = [r for r in lives.get(frozenset(_words(name)), ())
                  if years & set(_YEAR.findall(opening(r["filename"])))] if years else []
        for rows in (named, called):
            here = [r for r in rows if r["volume"] in _VOLUMES.get(part, ())]
            lives_here = [r for r in here if r.get("body_length", 999) >= _A_POINTER_IS_SHORT]
            for found in (here, lives_here, rows):
                files = [r["filename"] for r in found]
                if len(files) == 1:
                    return files[0] if here else next(iter(picks()), None) or called_so(title, part) or files[0]
                if files and (pick := next((p for p in picks() if p in files), None)):
                    return pick
        return None

    def called_so(title: str, part: str) -> str | None:
        """The only life of that name, in its part of the work or in all."""
        found = [r for r in lives.get(frozenset(_words(title.partition("(")[0])), ())
                 if not another_time(title, r["filename"])]
        here = [r for r in found if r["volume"] in _VOLUMES.get(part, ())]
        return next((rows[0]["filename"] for rows in (here, found) if len(rows) == 1), None)

    def sent_to(see: str, part: str, hops: int, picks) -> str | None:
        """Where a bare "[See …]" sends: linked already, stamped, or in words."""
        if see in titles:
            return see
        m = _PAGE.match(see)
        if m:
            return page(m["title"], m["part"], hops, picks)
        stamped = _FILED.match(see)                              # "filed: Richard Talbot; second baron"
        name = stamped["name"] if stamped else see.strip(" .,")
        if len(_words(name)) < 2:                                # "See Stephen" is no king
            return None
        return page(name, part, hops, picks)

    def page(title: str, part: str, hops: int = 3, picks=lambda: ()) -> str | None:
        """The life so titled; where that is a bare "See", the one it sends to,
        or failing that whom the words of the link name."""
        named = titled(title, part, picks) or next(iter(picks()), None) or called_so(title, part)
        if not named:
            return None
        text = body(named)
        see = _SEE.search(text) if len(text) < _A_POINTER_IS_SHORT else None
        if not see or not hops:
            return named
        return sent_to(see[1], part, hops - 1, picks) or next(iter(picks()), None) or named

    def settle(target: str, picked: str | None, person=lambda clue=None: None) -> str | None:
        wikipedia = _WIKIPEDIA.match(target)
        if wikipedia:
            return picked if picked and names_this_life(wikipedia["name"], titles[picked]) else None
        m = _PAGE.match(target)
        if not m:
            return picked
        title = m["title"]

        @functools.cache
        def picks() -> tuple:
            """Whom the text about the link names, and whom the page's name does."""
            found = person(), person(_as_spoken(title))
            return tuple(f for f in found if f and not another_time(title, f))

        whole = picked and set(_words(title.partition("(")[0])) <= set(_words(titles[picked]))
        return page(title, m["part"], picks=picks) or (
            picked if whole and not another_time(title, picked) else None)

    return settle
