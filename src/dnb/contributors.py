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
another, so nothing merges against the page.  A person's roster name is the
form their rows print most often; each byline keeps its own volume's form.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict

from dnb.writers import TITLES, rows
from wikikit.contributors.names import contributor_slug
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
    while tail and all(_CREDENTIAL.fullmatch(t.strip()) for t in tail[-1].split()):
        creds.insert(0, tail.pop())
    return ", ".join([head] + tail).strip(), ", ".join(creds)


def _words(name: str) -> list[str]:
    bare = split_credentials(name)[0]
    return [w for w in bare.replace(".", ". ").split() if w.lower().strip(".") not in TITLES]


def surname(name: str) -> str:
    w = _words(name)
    return _fold(w[-1]).strip(".") if w else ""


def forename(name: str) -> str | None:
    """The first printed forename in full ("Goldwin"), or None (initials only)."""
    w = _words(name)[:-1]
    full = [x for x in w if len(x.strip(".")) > 1 and not x.endswith(".")]
    return _fold(full[0]) if full else None


def _person_keys(all_rows) -> dict[tuple, tuple]:
    """(volume, initials key) -> person key.  Same initials + surname, split by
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
            out[(r.volume, initials_key(r.initials))] = (ik, sur, split)
    return out


def _display_name(full_name: str) -> str:
    """"Lee, Sidney" from "Sidney Lee"; titles stay in front of the forenames."""
    parts = full_name.rsplit(None, 1)
    return f"{parts[1]}, {parts[0]}" if len(parts) == 2 else full_name


def bind_contributors(session, payloads: dict) -> bool:
    """Fill each payload's `contributors` and write `contributors.json`."""
    all_rows = [r for v in range(1, 71) for r in rows(v)]
    by_volume = defaultdict(dict)
    for r in all_rows:
        by_volume[r.volume].setdefault(initials_key(r.initials), r)
    person = _person_keys(all_rows)

    names = defaultdict(Counter)                     # person -> printed names
    sigs = defaultdict(Counter)                      # person -> printed signatures
    for r in all_rows:
        names[person[(r.volume, initials_key(r.initials))]][split_credentials(r.name)[0]] += 1

    def slug_of(pk: tuple, initials: str) -> str:
        ik, sur, fn = pk
        return "-".join(p for p in (contributor_slug(initials), sur.replace("'", ""), fn) if p)

    roster = {}
    bound = signed = 0
    for path, d in payloads.items():
        found = []
        for printed in _SIGNATURE.findall(d.get("body", "")):
            printed = printed.strip()
            row = by_volume.get(d.get("volume"), {}).get(initials_key(printed))
            signed += 1
            if row is None:
                continue
            bound += 1
            pk = person[(row.volume, initials_key(row.initials))]
            name, creds = split_credentials(row.name)
            rec = {"initials": printed, "slug": slug_of(pk, row.initials), "full_name": name,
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
                        "articles": e["articles"], "display_name": _display_name(full)})
    slugs = Counter(e["slug"] for e in entries)
    clash = [s for s, n in slugs.items() if n > 1]
    if clash:
        raise ValueError(f"contributor slugs not unique: {clash[:10]}")
    entries.sort(key=lambda e: (e["display_name"].lower(), e["slug"]))
    (ARTICLES_DIR / "contributors.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"contributors: {signed} signatures, {bound} bound to their volume's list; "
          f"{len(entries)} writers in the roster")
    return True
