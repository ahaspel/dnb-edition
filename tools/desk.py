"""The proofreading desk for the DNB: the engine's (wikikit.scan.desk_site,
which says how it works and what its commands do), with what is the book's own.

The DNB's text is Wikisource's, so its desk takes the pages Wikisource has not
proofread (wikikit.scan.lift), most-cited lives first.  A page at the desk
enters the book only once it is proofread.

    uv run python tools/desk.py lift OWNER N        # N more pages onto the desk, and into desk/volunteers.json
    uv run python tools/desk.py serve [PORT] [VOL:PAGE[-PAGE] ... | FILE]
    uv run python tools/desk.py apply SRC [VOL:PAGE[-PAGE] ...]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from dnb.flags import page_flags
from dnb.pages import printed_page
from dnb.scans import desk_scan, scan_url
from wikikit.scan import lift, supplied
from wikikit.scan.desk_site import DeskBook, main
from wikikit.source_pages import load_pages
from wikikit.volumes import article_ws_range

POOL = Path("desk/volunteers.json")
#: Pages already read against the scan, their mistakes in corrections.json.
READ = Path("data/derived/reread")
_HEAD = re.compile(r"\{\{RunningHeader\|([^{}|]*)\|[^{}|]*\|([^{}|]*)\}\}")


def label(volume: int, page: int) -> str:
    """The page as the book numbers it, with its running head's names."""
    where = f"Vol. {volume}, p. {printed_page(volume, page)}"
    path = supplied.path_for(volume, page)
    m = _HEAD.search(supplied.page_parts(supplied.read(volume, page)["raw_text"])[0]) if path.exists() else None
    names = " – ".join(dict.fromkeys(n.strip() for n in m.groups() if n.strip())) if m else ""
    return f"{where} ({names})" if names else where


def waiting() -> list[tuple[int, int]]:
    """The lives' pages Wikisource has not proofread and we have not read, the
    most-cited lives first."""
    from wikikit.export.corpus import load_corpus
    read = {k for k in json.loads(Path("data/pages_read.json").read_text(encoding="utf-8")) if k[0] != "_"}
    read |= {f"{int(m[1])}:{int(m[2])}" for f in READ.rglob("v*-p*") if (m := re.search(r"v(\d+)-p(\d+)", f.name))}
    read |= {f"{int(m[1])}:{int(m[2])}" for f in READ.rglob("vol*-page*") if (m := re.search(r"vol(\d+)-page(\d+)", f.name))}
    pages = []
    for volume in range(1, 71):
        first, last = article_ws_range(volume)
        pages += [(volume, p.page) for p in load_pages(volume)[0]
                  if 'pagequality level="1"' in p.text and first <= p.page <= last
                  and f"{volume}:{p.page}" not in read and not supplied.path_for(volume, p.page).exists()]
    lives = load_corpus()[0]
    cited = Counter(x.get("target_filename") for a in lives.values() for x in a["xrefs"])
    worth = {}
    for path, a in lives.items():
        for page in range(a["ws_page_start"], a["ws_page_end"] + 1):
            key = (a["volume"], page)
            worth[key] = max(worth.get(key, 0), cited[path.name])
    return sorted(pages, key=lambda k: (-worth.get(k, 0), k))


def lift_pages(owner: str, n: int) -> None:
    pages, taken, passed = waiting(), [], Counter()
    while pages and len(taken) < n:
        some, pages = pages[:n], pages[n:]
        unfit = lift.unfit(some)
        passed.update(unfit.values())
        for volume, page in some:
            if (volume, page) in unfit or len(taken) == n:
                continue
            try:
                img = desk_scan(volume, page)
            except ValueError as e:
                passed[str(e).partition(": ")[2]] += 1
                continue
            supplied.write(lift.lift(volume, page, img, scan_url(volume, page), owner, columns=2))
            taken.append((volume, page))
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    pool["pages"] += [f"{v}:{p}" for v, p in taken]
    POOL.write_text(json.dumps(pool, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(taken)} pages on the desk; {len(pool['pages'])} in the pool; passed over: {dict(passed)}")
    for key in taken:
        print("  " + label(*key))


HELP = """\
      <p><b>The text is Wikisource's</b>, read by machine and never proofread. Look first for misread letters and
      figures, lost full stops, and a line or a paragraph gone astray.</p>
      <p><b>Flags.</b> Words in yellow are those another reading of the same scan has otherwise. Click a flag to find
      it in the text. A flag is a pointer, not a verdict: our text may well be right.</p>
      <p><b>Leave as they are</b> the &lt;section …/&gt; marks, which show where a life begins and ends, and the code for
      a contributor's initials, such as {{DNB LS}}. They show nothing, or the initials, in the middle column.</p>
      <p><b>Quotation marks</b> may be straight or curly: the edition sets them as the book prints them. Accents are easily
      lost (François, Blücher): look for them.</p>
      <p><b>A plain misprint</b> of the printer's is corrected. Old spelling, and anything doubtful, stays as printed.</p>
"""

DNB_DESK = DeskBook(
    name="DNB", repo="ahaspel/dnb-edition", label=label, scan=desk_scan,
    css=Path(__file__).with_name("desk.css"), starts={}, flags=page_flags, help=HELP, several_volumes=True)

if __name__ == "__main__":
    if sys.argv[1:2] == ["lift"]:
        lift_pages(sys.argv[2], int(sys.argv[3]))
        sys.exit(0)
    sys.exit(main(DNB_DESK, sys.argv[1:], __doc__))
