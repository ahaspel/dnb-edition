"""Which leaf of the volume's scan copy (data/scan_copies.json) shows each of
our pages, found by the words on them: the Archive's own OCR of every leaf
against the page's text.  Written to data/scan_pages.json, which the site's
page maps read (tools/page_maps.py).

    uv run python tools/match_scans.py          # about two minutes; the OCR is fetched once

A volume is a run of pages in step with its leaves (`leaf = page + offset`),
broken where one copy has a blank, a plate or a wrapper the other lacks.  Each
page with text votes by its words; a page with none takes its neighbours' step
when both sides agree.  What does not agree is printed, never guessed.
"""
from __future__ import annotations

import concurrent.futures as cf
import gzip
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import requests

from wikikit.source_pages import volume_dir

COPIES = json.loads(Path("data/scan_copies.json").read_text(encoding="utf-8"))["copies"]
TEXT = Path("data/scans/archive/text")
OUT = Path("data/scan_pages.json")
AGENT = {"User-Agent": "wikikit/0.2 (DNB scans)"}
WORD = re.compile(r"[a-z]{6,}")
ENOUGH = 25                      # words a page needs before it may vote
SURE = 0.45                      # of its words, found on one leaf


def ocr(volume: int) -> list[str]:
    """The Archive's text of each leaf, in the order of its page images."""
    item, got = COPIES[str(volume)], []
    TEXT.mkdir(parents=True, exist_ok=True)
    for kind in ("hocr_searchtext.txt.gz", "hocr_pageindex.json.gz"):
        path = TEXT / f"vol{volume:02d}_{kind}"
        if not path.exists():
            files = requests.get(f"https://archive.org/metadata/{item}", headers=AGENT, timeout=120).json()["files"]
            name = next(f["name"] for f in files if f["name"].endswith("_" + kind))
            for attempt in range(5):
                r = requests.get(f"https://archive.org/download/{item}/{name}", headers=AGENT, timeout=120)
                if r.ok:
                    break
                time.sleep(5 * (attempt + 1))
            r.raise_for_status()
            path.write_bytes(r.content)
        got.append(gzip.decompress(path.read_bytes()))
    text = got[0].decode("utf-8")
    return [text[a:b] for a, b, *_ in json.loads(got[1])]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def pages(volume: int) -> dict[int, str]:
    out = {}
    for path in sorted(volume_dir(volume).glob("vol*-page*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        out[int(path.stem[-4:])] = d.get("raw_text") or d.get("wikitext") or ""
    return out


def match(volume: int) -> tuple[int, dict[int, int], list[str]]:
    """(volume, page -> leaf, what to look at)."""
    leaves, ours = [words(t) for t in ocr(volume)], pages(volume)
    on = defaultdict(list)
    for n, ws in enumerate(leaves):
        for w in ws:
            on[w].append(n)
    sure, notes = {}, []
    for p, text in ours.items():
        mine = {w for w in words(text) if w in on and len(on[w]) < 60}
        if len(mine) < ENOUGH:
            continue
        votes = Counter(n for w in mine for n in on[w])
        (leaf, best), *rest = votes.most_common(2)
        twice = [n for n, k in votes.items() if k > .8 * best]      # a leaf photographed twice: its first
        rest = [k for n, k in votes.most_common(6) if n not in twice]
        leaf = min(twice)
        if best / len(mine) >= SURE and len(twice) <= 2 and (not rest or best > 2 * rest[0]):
            sure[p] = leaf
        else:
            notes.append(f"p{p}: no clear leaf ({best}/{len(mine)} at {leaf})")
    # In order, or it is not a match: a leaf before its predecessor's is a stray.
    step = {p: leaf - p for p, leaf in sure.items()}
    order = sorted(step)
    for i, p in enumerate(order):
        near = [step[q] for q in order[max(0, i - 3):i + 4] if q != p]
        if near and step[p] not in near:
            notes.append(f"p{p}: leaf {sure[p]} is out of step ({step[p]:+d} among {sorted(set(near))})")
            del sure[p]
    out, order = {}, sorted(sure)
    for p in ours:
        if p in sure:
            out[p] = sure[p]
            continue
        before = next((q for q in reversed(order) if q < p), None)
        after = next((q for q in order if q > p), None)
        a = step[before] if before is not None else None
        b = step[after] if after is not None else None
        s = a if a == b or b is None else b if a is None else None
        if s is None:
            notes.append(f"p{p}: between steps {a:+d} and {b:+d}")
        elif 0 <= p + s < len(leaves):
            out[p] = p + s
    return volume, out, notes


def runs(leaf_of: dict[int, int]) -> list[list[int]]:
    """[first page, last page, step] for each run in step."""
    out: list[list[int]] = []
    for p in sorted(leaf_of):
        s = leaf_of[p] - p
        if out and out[-1][2] == s and out[-1][1] == p - 1:
            out[-1][1] = p
        else:
            out.append([p, p, s])
    return out


def main() -> None:
    want = [int(a) for a in sys.argv[1:]] or list(range(1, 71))
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(ocr, want))
    done = json.loads(OUT.read_text(encoding="utf-8"))["volumes"] if OUT.exists() else {}
    with cf.ProcessPoolExecutor(4) as pool:
        for volume, leaf_of, notes in pool.map(match, want):
            done[str(volume)] = runs(leaf_of)
            print(f"vol {volume}: {len(leaf_of)} pages, runs {done[str(volume)]}"
                  + "".join(f"\n    {n}" for n in notes), flush=True)
    rows = ",\n".join(f'  "{v}": {json.dumps(done[v])}' for v in sorted(done, key=int))
    OUT.write_text('{\n "_about": "Our page -> the leaf (0 = the first page image) of its volume\'s scan copy, as runs'
                   ' [first page, last page, step]: leaf = page + step. Written by tools/match_scans.py.",\n'
                   f' "volumes": {{\n{rows}\n }}\n}}\n', encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
