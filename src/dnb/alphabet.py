"""One alphabet for the whole Dictionary.  Its supplements each begin again at
A, so a life is where its subject's death put it: Leslie Stephen, who outlived
volume 54, is in volume 69.  Here the lives of volumes 1-63 keep the order they
are printed in, which is not a plain sort (kings by date, Mc among the Macs,
BLUNT with BLOUNT), and each life of a supplement goes in where it disturbs
that order least."""
from __future__ import annotations

import re
import unicodedata

import numpy as np

LAST_OF_THE_MAIN_WORK = 63

_RANK = re.compile(r"^(?:(?:sir|lord|lady|dame|viscount|baron|mrs|saint|st)\.?\s+)+")
_YEAR = re.compile(r"\b(\d{3,4})\b")
_REIGN = re.compile(r" (i{1,3}|iv|vi{0,3}|ix|x)\b")
_ROMAN = {n: i for i, n in enumerate("i ii iii iv v vi vii viii ix x".split(), 1)}
#: Written apart, but filed as one word with what follows: DE LA RUE, ST. JOHN.
_JOINED = re.compile(r"^(?:saint|de|des|le|la|van|von) ")


def _fold(text: str) -> str:
    text = text.replace("Æ", "AE").replace("æ", "ae").replace("Œ", "OE").replace("œ", "oe").replace("’", "'")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).lower()


def _letters(text: str) -> str:
    return re.sub(r"[^a-z]", "", text)


def key(title: str, opening: str) -> tuple:
    """Surname, then forename, then the first year the life gives.  Those known
    by one name (HENRY VIII, ADAM OF DOMERHAM) come before a surname the same,
    kings by number and the rest by date."""
    surname, comma, rest = _fold(title).partition(",")
    surname = re.split(r"\s+or\s+", surname)[0]
    surname = re.sub(r"^(?:mc|m')\s*", "mac", surname)
    surname = re.sub(r"^st\.?\s+", "saint ", surname)
    found = _YEAR.search(opening)
    year = int(found[1]) if found else 9999
    if not comma or re.search(r"\s(?:of|the|[ivx]+)\b", surname):
        name = surname if _JOINED.match(surname) else surname.split()[0]
        reign = _REIGN.search(surname)
        return (_letters(name), 0, ("",), _ROMAN[reign[1]]) if reign else (_letters(name), 0, ("a",), year)
    first = re.split(r"\s+or\s+", rest.split(",")[0].strip())[0]
    first = _RANK.sub("", first)
    return (_letters(surname), 1, tuple(filter(None, map(_letters, first.split()))), year)


def one_alphabet(rows: list[dict]) -> list[dict]:
    """The index's articles (in the book's order), the supplements merged in."""
    late = [r for r in rows if r["volume"] > LAST_OF_THE_MAIN_WORK]
    keys = {r["stable_id"]: key(r["title"], r["body_start"]) for r in rows}
    # the index files the lives that begin on one page by plain title: O’Clery last
    main = sorted((r for r in rows if r["volume"] <= LAST_OF_THE_MAIN_WORK),
                  key=lambda r: (r["volume"], r["ws_page_start"], keys[r["stable_id"]]))
    ranks = {k: n for n, k in enumerate(sorted(set(keys.values())))}
    printed = np.array([ranks[keys[r["stable_id"]]] for r in main])
    after = {}                                     # printed life -> those that follow it
    for r in sorted(late, key=lambda r: ranks[keys[r["stable_id"]]]):
        mine = ranks[keys[r["stable_id"]]]
        # out of order if put at n: the greater before it and the lesser after it
        cost = np.concatenate(([0], np.cumsum(np.where(printed > mine, 1, -1))))
        at = len(cost) - 1 - int(np.argmin(cost[::-1]))
        after.setdefault(at, []).append(r)
    out = list(after.get(0, []))
    for n, r in enumerate(main, 1):
        out += [r, *after.get(n, [])]
    return out


def letters(merged: list[dict]) -> list[dict]:
    """[{label, first}]: the article each letter starts at."""
    out = []
    for r in merged:
        letter = _letters(_fold(r["title"]))[:1].upper()
        if letter and (not out or letter > out[-1]["label"]):
            out.append({"label": letter, "first": r["filename"]})
    return out
