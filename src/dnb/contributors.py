"""Who wrote which DNB entry: the signature at its foot, bound to the LIST OF
WRITERS printed in its own volume (`dnb.writers`).  The book's `Corpus.
bind_contributors` hook.

A signature reaches the export as the initials the page prints, right-aligned
(`wikikit.contributors.signatures`: the template's table renders it).  Those
initials, keyed as `writers` keys them, find the row with the same initials
in the entry's volume; the byline is that row — the name AS THIS VOLUME PRINTS
IT ("The Rev. Ronald Bayne", "Sidney L. Lee").  Nothing comes from Wikisource's
Author pages: the book names its writers, and that is what is carried.

ONE WRITER, MANY VOLUMES.  The roster (`contributors.json`) groups rows into
people by what the book prints: the same initials and the same surname — split
where printed forenames conflict ("G. S." is George Smith in one volume and
Goldwin Smith in another).  A false split (Sidney Lee signs "S. L." and
"S. L. L.") is harmless; a false merge would credit one person's entries to
another, so nothing merges against the page.  Where the book prints
one person under two names ("The Rev. Professor Creighton", "The Bishop of
Peterborough") the join is ruled by hand, `one_writer` in `writer_rulings.json`.
A person's roster name is the
form their rows print most often; each byline keeps its own volume's form.

A SIGNATURE ITS VOLUME'S LIST DOES NOT SETTLE.  The lists omit people (vol 15's
leaves out Lloyd C. Sanders, who signs seven lives in it) and give two people
the same initials (vol 22's prints "W. G. B." for both Professor Blaikie and
W. G. Black).  Those are ruled by hand, on the page, in `writer_rulings.json`:
the volume, the signature, and the writer by a name one of the book's own lists
prints.  No rule reads across volumes by itself: "P. E." is Pelham Edgar in
three of them, and the vol 3 life carrying it was a misreading of "F. E."
Where neither the list nor a ruling says who it is, the entry shows its
initials and names nobody.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from urllib.parse import quote

from dnb.writers import TITLES, Row, rows
from wikikit.contributors.names import contributor_slug
from wikikit.corpora import current_corpus
from wikikit.export.corpus import ARTICLES_DIR

#: A signature as the engine renders it (`_contributor._process_contributor_footer`).
_SIGNATURE = re.compile(r"«SPAN\[style:float:right\]»([^«]+)«/SPAN»")
#: A credential: "F.S.A.", "LL.D.", "D.Litt.", "K.C.S.I.", "Bart.", "M.D." — and
#: the same with its last stop lost to the line's end ("F.S.A", "LL.D").
_CREDENTIAL = re.compile(r"(?:[A-Z][A-Za-z]{0,4}\.){1,5}(?:[A-Z][A-Za-z]{0,4})?|Bart\.?|[A-Z]{2,5}")


def initials_key(s: str) -> str:
    """Initials as `writers` and the census key them: spacing and stops
    dropped, one apostrophe and one dash however set."""
    s = s.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"[\s.]", "", s).lower()


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def split_credentials(name: str) -> tuple[str, str]:
    """("The Rev. J. W. Ebsworth", "F.S.A.") from "The Rev. J. W. Ebsworth, F.S.A".
    Only a tail made wholly of credentials comes off: "The Rev. the President
    of Corpus Christi College, Oxford" keeps its "Oxford"."""
    head, *tail = [p.strip() for p in name.split(",")]
    creds = []
    while tail and (all(_CREDENTIAL.fullmatch(t) for t in tail[-1].split())
                    or _CREDENTIAL.fullmatch(tail[-1].replace(" ", ""))):      # "LL. D", "D. Mus"
        creds.insert(0, tail.pop())
    return ", ".join([head] + tail).strip(), ", ".join(creds)


def _words(name: str) -> list[str]:
    bare = split_credentials(name)[0]
    return [w for w in bare.replace(".", ". ").split() if w.lower().strip(".") not in TITLES]


def surname(name: str) -> str:
    w = _words(name)
    return _fold(w[-1]).strip(".").replace("’", "'") if w else ""


def forename(name: str) -> str | None:
    """The first printed forename in full ("Goldwin"), or None (initials only)."""
    w = _words(name)[:-1]
    full = [x for x in w if len(x.strip(".")) > 1 and not x.endswith(".")]
    return _fold(full[0]) if full else None


def _person_keys(all_rows) -> dict[Row, tuple]:
    """Row -> person key.  Same initials + surname, split by
    conflicting forenames; rows printing no forename join the one named person
    of their group, or stand alone when there are several."""
    groups = defaultdict(list)
    for r in all_rows:
        groups[(initials_key(r.initials), surname(r.name))].append(r)
    out = {}
    for (ik, sur), rs in groups.items():
        # A "forename" that another row prints INSIDE a fuller name is no
        # conflict: "Miss Toulmin Smith" is "Miss Lucy Toulmin Smith".
        words = {r.name: {_fold(w).strip(".") for w in _words(r.name)} for r in rs}
        def settled(fn):
            if fn is None:
                return None
            fuller = [forename(r.name) for r in rs if fn in words[r.name] and forename(r.name) != fn]
            return fuller[0] if fuller else fn
        named = {settled(forename(r.name)) for r in rs} - {None}
        for r in rs:
            fn = settled(forename(r.name))
            if fn is None:
                fn = next(iter(named)) if len(named) == 1 else None
            split = (fn or "") if len(named) > 1 else ""    # the forename only where it tells people apart
            out[r] = (ik, sur, split)
    # One name printed the same, forename and all, over two signatures
    # ("Mackenzie Bell", "Stephen Paget"): one person.
    same = {}
    for r, key in list(out.items()):
        if forename(r.name):
            same.setdefault(_fold(split_credentials(r.name)[0]).replace("’", "'"), []).append(key)
    to = {}
    def settle(key):
        while key in to:
            key = to[key]
        return key
    for keys in same.values():
        first = settle(keys[0])
        for key in map(settle, keys[1:]):
            if key != first:
                to[key] = first
    return {r: settle(key) for r, key in out.items()}


def _stops_key(printed: str) -> tuple[str, int]:
    """A signature with its hyphens aside, and how many stops it has: the list's
    "S. L.-P." may be signed "S. L. P.", but "E. M-l." is never "E. M. L."."""
    return initials_key(printed).replace("-", ""), printed.count(".")


class WriterIndex:
    """(volume, printed signature) -> the `Row` that names its writer, or None."""

    def __init__(self, all_rows, rulings=()):
        self.person = _person_keys(all_rows)
        self._own = defaultdict(lambda: defaultdict(list))     # volume -> key -> rows
        self._loose = defaultdict(lambda: defaultdict(list))   # the same, hyphens aside
        by_name = defaultdict(list)
        for r in all_rows:
            self._own[r.volume][initials_key(r.initials)].append(r)
            self._loose[r.volume][_stops_key(r.initials)].append(r)
            by_name[r.name].append(r)
        self._ruled = {}
        for x in rulings:
            named = by_name.get(x["name"])
            if not named:
                raise ValueError(f"writer_rulings.json: no list of writers prints {x['name']!r}")
            self._ruled[(x["volume"], initials_key(x["signature"]))] = \
                min(named, key=lambda r: abs(r.volume - x["volume"]))

    def _the_one(self, candidates):
        """The row, where the candidates are all one person; two people are none."""
        return candidates[0] if len({self.person[r] for r in candidates}) == 1 else None

    def find(self, volume: int, printed: str) -> Row | None:
        k = initials_key(printed)
        if (volume, k) in self._ruled:
            return self._ruled[(volume, k)]
        own = self._own[volume].get(k)
        return self._the_one(own) if own else self._the_one(self._loose[volume].get(_stops_key(printed), ()))


def _display_name(full_name: str) -> str:
    """"Lee, Sidney" from "Sidney Lee"; titles stay in front of the forenames,
    and an office after them: "Ward, Dr. A. W., Master of Peterhouse"."""
    name, comma, office = re.sub(r"^The late\s+", "", full_name, flags=re.I).partition(",")
    parts = name.rsplit(None, 1)
    if len(parts) < 2 or " of " in name:                  # "The Rev. the President of Corpus Christi College"
        return full_name
    return f"{parts[1]}, {parts[0]}{comma}{office}"


def _volumes(articles: list[dict]) -> str:
    """The volumes a writer signed in: "vol. 26", "vols. 1–66"."""
    vols = sorted({int(a["stable_id"][:2]) for a in articles})
    return f"vol. {vols[0]}" if len(vols) == 1 else f"vols. {vols[0]}–{vols[-1]}"


def add_lives(entries: list[dict], payloads: dict, lives: list[dict]) -> None:
    """Say who each writer was (`writer_lives.json`): the opening of their own
    life in the DNB, linked, or Britannica's list of contributors or an article
    in Wikipedia, named as the source.  A writer or a life the build no longer has stops it."""
    by_slug = {e["slug"]: e for e in entries}
    filed = defaultdict(list)
    for d in payloads.values():
        for at in (d.get("stable_id", "")[:7], d.get("stable_id")):   # the whole of it for namesakes on one page
            filed[f"{at} {d.get('title')}".replace("’", "'")].append(d["stable_id"])
    for x in lives:
        e = by_slug.get(x["writer"])
        if e is None:
            raise ValueError(f"writer_lives.json: no writer {x['writer']!r} in the roster")
        e["description"] = x["who"]
        if "life" in x:
            found = filed[x["life"]]
            if len(found) != 1:
                raise ValueError(f"writer_lives.json: {len(found)} lives are filed {x['life']!r}")
            e["bio_article_filename"] = f"{found[0]}.json"
        elif "wikipedia" in x:
            e["description_source"] = {"label": "Wikipedia",
                                       "url": "https://en.wikipedia.org/wiki/" + quote(x["wikipedia"].replace(" ", "_"))}
        else:
            e["description_source"] = {"label": "Encyclopædia Britannica, 1911",
                                       "url": f"https://britannica11.org/contributors.html#{x['britannica']}"}


def join_writers(person: dict[Row, tuple], slug_of, ruled: list[dict]) -> None:
    """Fold together the entries ruled to be one writer (`one_writer` in
    `writer_rulings.json`), in place.  A slug the lists no longer make stops the
    build."""
    by_slug = {slug_of(pk): pk for pk in set(person.values())}
    to = {}
    for x in ruled:
        for slug in (x["writer"], x["also"]):
            if slug not in by_slug:
                raise ValueError(f"writer_rulings.json: no writer {slug!r} in the lists")
        to[by_slug[x["also"]]] = by_slug[x["writer"]]
    for r, pk in person.items():
        person[r] = to.get(pk, pk)


def bind_contributors(session, payloads: dict) -> bool:
    """Fill each payload's `contributors` and write `contributors.json`."""
    all_rows = [r for v in range(1, 71) for r in rows(v)]
    ruled = json.loads(current_corpus().data("writer_rulings.json").read_text(encoding="utf-8"))
    index = WriterIndex(all_rows, ruled["rulings"])
    person = index.person
    names = defaultdict(Counter)                     # person -> printed names, before any join: the
    for r in all_rows:                               # entry joined to keeps its own ("MacArthur")
        names[person[r]][split_credentials(r.name)[0]] += 1

    printed_as = {}                                  # person -> the initials their key is made of
    for r in all_rows:
        if initials_key(r.initials) == person[r][0]:
            printed_as.setdefault(person[r], r.initials)

    def slug_of(pk: tuple) -> str:
        ik, sur, fn = pk
        return "-".join(p for p in (contributor_slug(printed_as[pk]), sur.replace("'", ""), fn) if p)

    join_writers(person, slug_of, ruled["one_writer"])
    sigs = defaultdict(Counter)                      # person -> printed signatures

    roster = {}
    bound = signed = 0
    for path, d in payloads.items():
        found = []
        for printed in _SIGNATURE.findall(d.get("body", "")):
            printed = printed.strip()
            row = index.find(d.get("volume"), printed)
            signed += 1
            if row is None:
                continue
            bound += 1
            pk = person[row]
            name, creds = split_credentials(row.name)
            rec = {"initials": printed, "slug": slug_of(pk), "full_name": name,
                   "credentials": creds, "description": ""}
            if all(f["slug"] != rec["slug"] for f in found):
                found.append(rec)
            sigs[pk][printed] += 1
            e = roster.setdefault(pk, {"slug": rec["slug"], "articles": []})
            e["articles"].append({"id": d.get("id"), "stable_id": d.get("stable_id"),
                                  "title": d.get("title"), "filename": f"{d.get('stable_id')}.json"})
        d["contributors"] = found

    entries = []
    for pk, e in roster.items():
        full = names[pk].most_common(1)[0][0]
        entries.append({"initials": sigs[pk].most_common(1)[0][0], "slug": e["slug"],
                        "full_name": full, "credentials": "", "description": "",
                        "volumes": _volumes(e["articles"]),
                        "articles": e["articles"], "display_name": _display_name(full)})
    slugs = Counter(e["slug"] for e in entries)
    clash = [s for s, n in slugs.items() if n > 1]
    if clash:
        raise ValueError(f"contributor slugs not unique: {clash[:10]}")
    add_lives(entries, payloads, json.loads(
        current_corpus().data("writer_lives.json").read_text(encoding="utf-8"))["writers"])
    entries.sort(key=lambda e: (e["display_name"].lower(), e["slug"]))
    (ARTICLES_DIR / "contributors.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"contributors: {signed} signatures, {bound} bound to their volume's list; "
          f"{len(entries)} writers in the roster")
    return True
