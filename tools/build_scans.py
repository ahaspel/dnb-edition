"""The scans a reader sees beside the text: each of our pages, from its
volume's copy at the Internet Archive (tools/fetch_scans.py), as a JPEG 1200
pixels wide -> data/derived/scans/volVV_leafNNNN.jpg, NNNN being
`dnb.pages.scan_number`: our page, but for the ends of vols 46 and 52.  A page
the copy lacks comes from the volume's file on Wikisource.  A page already made
is left; the scans do not change.  A copy photographed dim is lightened, all
its pages alike: `paper` in data/scan_copies.json is how light its paper came out
(vol 26's file has 128 for white).

    uv run python tools/build_scans.py [VOL ...]
"""
from __future__ import annotations

import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from dnb import DNB
from dnb.pages import scan_number
from dnb.scans import AGENT, SCANS
from wikikit.scan import wikisource
from wikikit.source_pages import volume_dir

CHOSEN = json.loads(Path("data/scan_copies.json").read_text(encoding="utf-8"))
COPIES = CHOSEN["copies"]
RUNS = json.loads(Path("data/scan_pages.json").read_text(encoding="utf-8"))["volumes"]
OUT = DNB.derived("scans")
WIDTH = 1200
PAPER = 235


def scan_path(volume: int, page: int) -> Path:
    return OUT / f"vol{volume:02d}_leaf{scan_number(volume, page):04d}.jpg"


def save(im: Image.Image, path: Path, paper: int = PAPER) -> None:
    im = im.convert("L" if im.mode in ("1", "L") else "RGB")
    if paper < PAPER:
        im = im.point(lambda x: min(255, round(x * PAPER / paper)))
    im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    part = path.with_suffix(".part")
    im.save(part, "JPEG", quality=60, optimize=True, progressive=True)
    part.replace(path)


def lacking(volume: int) -> list[int]:
    """Our pages with text that the copy does not show."""
    shown = {p for a, b, _ in RUNS[str(volume)] for p in range(a, b + 1)}
    out = []
    for f in volume_dir(volume).glob("vol*-page*.json"):
        text = json.loads(f.read_text(encoding="utf-8"))["raw_text"]
        if int(f.stem[-4:]) not in shown and text and 'level="0"' not in text:
            out.append(int(f.stem[-4:]))
    return sorted(out)


def build(volume: int) -> tuple[int, int, list[int]]:
    """(volume, pages made, pages taken from Wikisource)."""
    made = 0
    with zipfile.ZipFile(Path("data/scans/archive") / f"vol{volume:02d}_{COPIES[str(volume)]}.zip") as z:
        leaves = sorted(n for n in z.namelist() if n.endswith(".jp2"))
        for first, last, step in RUNS[str(volume)]:
            for page in range(first, last + 1):
                path = scan_path(volume, page)
                if path.exists():
                    continue
                with z.open(leaves[page + step]) as f:
                    im = Image.open(f)
                    if im.width >= 4 * WIDTH:
                        im.reduce = 2
                    elif im.width >= 2 * WIDTH:
                        im.reduce = 1               # JPEG 2000 holds the half size within it
                    im.load()
                save(im, path, CHOSEN["paper"].get(str(volume), PAPER))
                made += 1
    return volume, made, [p for p in lacking(volume)
                          if not scan_path(volume, p).exists()]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    want = [int(a) for a in sys.argv[1:]] or list(range(1, 71))
    with ProcessPoolExecutor(5) as pool:
        for volume, made, absent in pool.map(build, want):
            for page in absent:                     # one at a time: the Commons is shared
                save(wikisource.page_image(volume, page, AGENT, SCANS),
                     scan_path(volume, page))
            print(f"vol {volume}: {made} made" + (f"; from Wikisource {absent}" if absent else ""), flush=True)
    print(f"scans: {len(list(OUT.glob('*.jpg')))} in all")


if __name__ == "__main__":
    main()
