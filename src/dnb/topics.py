"""The Topics page's index of lives: family, group, kind.

The Dictionary prints no classified index, so this one is ours, drawn from the
words each life opens with (dnb.lives) and the groups in data/occupations.txt.
Large groups are divided by kind: painters by what they painted, bishops by
see, the clergy by church.  Dates are the page's own business, not the index's.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import NamedTuple

CLERGY = "Clergy and divines"
UNGROUPED = ("Other lives", "No occupation given")
#: Groups that name a clergyman's church already.  He is listed under another
#: as well only if his description says so; a puritan may have had a living.
CHURCHES = {"Nonconformists", "Roman Catholics", "Quakers", "Jesuits", "Abbots, monks, friars and nuns"}
ANGLICAN, SCOTS, MEDIEVAL, OTHER = ("Anglican clergy", "Scottish and Irish presbyterian clergy",
                                    "Clergy before the Reformation", "Other")
REFORMATION = 1540

_SCOTS = re.compile(r"church of scotland|general assembly|free church|presbytery of|covenanter|covenanting|secession church|licensed to preach|associate synod")
_ANGLICAN = re.compile(r"church of england|church of ireland|prebend|rector of|vicar of|rectory|vicarage|canon of|canonry|dean of|deanery|archdeacon|"
                       r"curacy|curate|living of|holy orders|took orders|benefice|ordained (?:deacon|priest)|chaplain to|chaplain in ordinary|instituted to|incumbent")
_ANGLICAN_WORDS = re.compile(r"\bdean\b|canon\b|archdeacon|prebendary|rector\b|vicar\b|evangelical|nonjur|royalist|high church|conformist")
_SCOTS_WORDS = re.compile(r"scot|free church|relief minister|secession|seceding|covenant")


class Kind(NamedTuple):
    path: tuple[str, ...]               # under its group: ("Scotland", "Glasgow")
    pattern: re.Pattern | None          # None: what no other kind takes


def load_kinds(path) -> dict[str, list[Kind]]:
    """{group: its kinds}, from the "- " lines of data/occupations.txt."""
    kinds, group = defaultdict(list), ""
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.startswith("- "):
            group = line.split(" | ")[0]
        elif " = " in line:
            country, sees = line[2:].split(" = ", 1)
            for see in sees.split("; "):
                see, _, unless = see.partition("!")
                names = see.split("/")
                bar = f"(?!.*{unless})" if unless else ""
                places = "|".join(re.escape(n.lower()) for n in names)
                kinds[group].append(Kind((country, names[0]), re.compile(
                    rf"^{bar}.*?(?:bishops?|primate)\b(?:(?!catholic|chancellor|dean|master|president|canon|prebend|professor|college|born|son|near).)*?\b(?<!new )(?:{places})(?!\w)")))
        else:
            name, pattern = line[2:].split(" | ", 1)
            kinds[group].append(Kind((name,), None if pattern == "*" else re.compile(pattern)))
    return dict(kinds)


def church(description: str, text: str, last: int | None) -> str:
    """The church of a clergyman whose description names none.  The book calls a
    man of the established church simply "divine" and says so of any other, so
    a living is enough to place him there."""
    description, text = description.lower(), text.lower()
    if last and last <= REFORMATION:
        return MEDIEVAL
    if _SCOTS_WORDS.search(description):
        return ANGLICAN if "episcopal" in description or not _SCOTS.search(text) and _ANGLICAN.search(text) else SCOTS
    if _ANGLICAN_WORDS.search(description):
        return ANGLICAN
    scots = len(_SCOTS.findall(text))
    if scots > len(_ANGLICAN.findall(text)):
        return SCOTS
    return ANGLICAN if _ANGLICAN.search(text) else OTHER


def places(row: dict, text: str, families: dict[str, str], kinds: dict[str, list[Kind]]) -> list[tuple[str, ...]]:
    """Every place in the index a life has, each a path from its family down."""
    words = f"{row['rank']} {row['description']}".lower()
    found = []
    for group in row["groups"]:
        family = families[group]
        if group == CLERGY:
            dates = row["dates"] or (None,) * 5
            if not CHURCHES & set(row["groups"]):
                found.append((family, church(row["description"], text, dates[3] or dates[1])))
            elif _ANGLICAN_WORDS.search(row["description"].lower()) and "Jesuits" not in row["groups"]:
                found.append((family, church(row["description"], "", dates[3] or dates[1])))
            continue
        mine = [k.path for k in kinds.get(group, ()) if k.pattern and k.pattern.search(words)]
        if group == "Bishops and archbishops" and ("Roman Catholic",) in mine:
            mine = [("Roman Catholic",)]
        if not mine and group in kinds:
            mine = [k.path for k in kinds[group] if k.pattern is None]
        found += [(family, group, *path) for path in mine or [()]]
    return found or [UNGROUPED]


def tree(filed: list[tuple[dict, list[tuple[str, ...]]]], order: list[tuple[str, ...]]) -> dict:
    """The index in the form of wikikit's classified_toc.json.  `filed`: each
    life (`filename`, `title`), in the order to list them, with its places;
    `order`: every place that may be, as they are to stand."""
    members = defaultdict(list)
    for life, paths in filed:
        for path in paths:
            members[path].append({"display": life["title"], "filename": life["filename"]})
    unknown = members.keys() - set(order)
    if unknown:
        raise ValueError(f"no such place in the index: {sorted(unknown)}")
    categories: list[dict] = []
    for path in order:
        if path not in members:
            continue
        nodes, key = categories, "subsections"
        for name in path:
            node = next((n for n in nodes if n["name"] == name), None)
            if node is None:
                node = {"name": name, key: []}
                nodes.append(node)
            nodes, key = node[key], "children"
        node["articles"] = members[path]
    return {"categories": categories}


def standing(known: list[tuple], kinds: dict[str, list[Kind]]) -> list[tuple[str, ...]]:
    """Every place in the index, in the order of data/occupations.txt; the
    clergy of no stated church close their family."""
    out, clergy = [], next(family for family, group, *_ in known if group == CLERGY)
    last = max(n for n, (family, *_) in enumerate(known) if family == clergy)
    for n, (family, group, *_) in enumerate(known):
        if group == CLERGY:
            out += [(family, name) for name in (ANGLICAN, SCOTS, MEDIEVAL)]
        else:
            out += [(family, group, *k.path) for k in kinds.get(group, ())] or [(family, group)]
        if n == last:
            out.append((clergy, OTHER))
    return [*out, UNGROUPED]
