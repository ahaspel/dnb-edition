"""What the links of Wikisource's transcribers mean in the DNB.

`[[Hastings, Selina (DNB00)|Selina Hastings, countess of Huntingdon]]` names a
page of the book, and the life so titled is the one meant, whatever else its
words fit.  `[[w:Padua|Padua]]` names an article of Wikipedia, which is a life of
ours only where the whole name is: a surname alone made links of towns."""
from __future__ import annotations

import json
import re
from collections import defaultdict

from wikikit.corpora import current_corpus
from wikikit.xrefs.normalizer import normalize_xref_target

#: The page name's suffix -> the volumes of that part of the work.
_VOLUMES = {"00": range(1, 64), "01": range(64, 67), "12": range(67, 70), "27": range(70, 71)}
_PAGE = re.compile(r"^(?P<title>.*?)\s*\(DNB ?(?P<part>\d\d)\)\s*$")
_WIKIPEDIA = re.compile(r"^:?w:\s*(?P<name>.+)$", re.I)
#: A bare pointer: "[See «SC»«LN:Hastings, Selina (DNB00)|…", or its name unlinked.
_SEE = re.compile(r"\[\s*See\s+(?:under\s+)?(?:«\w+»)*(?:«LN(?:\[\w+\])?:)?([^|«\]]+)", re.I)
_A_POINTER_IS_SHORT = 600
_RANK = {"sir", "lord", "lady", "saint", "st", "dame", "dr", "bishop"}
_NUMERAL = re.compile(r"^(?:[ivx]+)$")
_OUR_CROWNS = re.compile(r"\b(?:england|scotland|britain|united kingdom|ireland|wales)\b")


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
    lives, titles = defaultdict(list), {}
    for r in rows:
        titles[r["filename"]] = r["title"]
        lives[_key(r["title"])].append(r)

    def titled(title: str, part: str) -> str | None:
        found = [r["filename"] for r in lives.get(_key(title), ()) if r["volume"] in _VOLUMES.get(part, ())]
        return found[0] if len(found) == 1 else None

    def page(title: str, part: str, picked: str | None, hops: int = 3) -> str | None:
        """The life so titled; where that is a bare "See", the one it sends to,
        or what the resolver made of it."""
        named = titled(title, part)
        if not named:
            return picked
        body = json.loads((current_corpus().derived("articles") / named).read_text(encoding="utf-8"))["body"]
        see = _SEE.search(body) if len(body) < _A_POINTER_IS_SHORT else None
        if not see or not hops:
            return named
        m = _PAGE.match(see[1])
        onward = (m["title"], m["part"]) if m else (see[1].strip(" .,"), part)
        return page(*onward, None, hops - 1) or picked or named

    def settle(target: str, picked: str | None) -> str | None:
        wikipedia = _WIKIPEDIA.match(target)
        if wikipedia:
            return picked if picked and names_this_life(wikipedia["name"], titles[picked]) else None
        m = _PAGE.match(target)
        return page(m["title"], m["part"], picked) if m else picked

    return settle
