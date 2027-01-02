"""The facts of every life, and the index the Topics page shows them in.

    uv run python tools/lives.py        # part of tools/build_all.sh, after alphabet.py

Writes into data/derived:
  lives.json            one row a life: dates, description, groups
  classified_toc.json   the index (dnb.topics, data/occupations.txt)
  life_dates.json       {life: [its dates as shown, kind, from, in doubt, to, in doubt]}
"""
import json
from collections import Counter

from dnb import DNB
from dnb.lives import _opening, groups, load_groups, read
from dnb.topics import load_kinds, places, standing, tree
from wikikit.export.corpus import load_corpus

GROUPS = "data/occupations.txt"


def main() -> None:
    known, kinds = load_groups(GROUPS), load_kinds(GROUPS)
    families = {group: family for family, group, *_ in known}
    articles, failed = load_corpus()
    if failed:
        raise SystemExit(f"{len(failed)} articles could not be read: {failed[:3]}")
    order = {r["filename"]: r["order"] for r in json.loads(DNB.derived("articles/index.json").read_text(encoding="utf-8"))}
    rows, filed = [], []
    for a in articles.values():
        life = read(a["body"])
        if life is None:
            continue
        row = {"id": a["stable_id"], "filename": f"{a['stable_id']}.json", "title": a["title"], "printed": life.printed,
               "dates": life.dates, "amended": life.amended, "rank": life.rank, "description": life.description,
               "groups": groups(life.description, known, life.rank)}
        rows.append(row)
        filed.append((row, places(row, _opening(a["body"])[0], families, kinds)))
    filed.sort(key=lambda f: order[f[0]["filename"]])
    index = tree(filed, standing(known, kinds))
    _write("lives.json", rows)
    _write("classified_toc.json", index)
    _write("life_dates.json", {r["filename"]: [shown(r), *r["dates"]] for r in rows if r["dates"]})
    print(f"{len(rows):,} lives; dated {sum(bool(r['dates']) for r in rows):,}; "
          f"grouped {sum(bool(r['groups']) for r in rows):,}; {sum(Counter(len(p) for _, p in filed).elements()):,} places")


def shown(row: dict) -> str:
    """The dates as the book prints them, or as its Errata correct them."""
    if not row["amended"]:
        return row["printed"]
    kind, start, start_doubt, end, end_doubt = row["dates"]
    years = [f"{y}{'?' if doubt else ''}" for y, doubt in ((start, start_doubt), (end, end_doubt)) if y]
    lead = {"died": "d. ", "born": "b. ", "fl": "fl. "}.get(kind, "")
    return lead + "–".join(dict.fromkeys(years))


def _write(name: str, data) -> None:
    DNB.derived(name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
