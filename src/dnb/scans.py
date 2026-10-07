"""The DNB's page scans, for the pages the book transcribes itself
(`wikikit.scan`): fetched once and cached in data/scans/ (never committed).

Most come from the volume's DjVu on Wikisource (`wikikit.scan.wikisource`).
Where that file is poor — some volumes' Commons files render under 1000 px
wide — a page comes instead from the Internet Archive leaf that prints it
(data/scan_sources.json): the book takes the best scan it can find, whoever
holds it."""
from __future__ import annotations

import json
import time
from functools import lru_cache
from pathlib import Path

import requests
from PIL import Image

from wikikit.scan import wikisource

SCANS = Path("data/scans")
SOURCES = Path("data/scan_sources.json")
ARCHIVE = "https://archive.org"
AGENT = "dnb-edition/0.1 (ahaspel@gmail.com)"


def archive_leaf(volume: int, page: int) -> tuple[str, int] | None:
    """(Archive item, leaf) for a page the book takes from the Internet
    Archive, or None (it comes from the Wikisource DjVu)."""
    if not SOURCES.exists():
        return None
    src = json.loads(SOURCES.read_text(encoding="utf-8")).get(str(volume))
    if not src or str(page) not in src["pages"]:
        return None
    return src["item"], src["pages"][str(page)]


def scan_url(volume: int, page: int) -> str:
    """The scan a supplied page names as its source: the Archive leaf, or the
    Wikisource page."""
    leaf = archive_leaf(volume, page)
    if leaf:
        return f"{ARCHIVE}/details/{leaf[0]}/page/n{leaf[1]}"
    return wikisource.page_url(volume, page)


@lru_cache(maxsize=None)
def _list_pages(volume: int) -> frozenset[int]:
    from dnb.writers import list_pages
    return frozenset(n for n, _ in list_pages(volume))


def page_layout(volume: int, page: int):
    """A volume's LIST OF WRITERS prints two columns, whose leader dots
    mislead the gutter finder; every other page the ink decides."""
    from wikikit.scan.layout import PageLayout
    return PageLayout(columns=2 if page in _list_pages(volume) else None)


def scan(volume: int, page: int) -> Image.Image:
    leaf = archive_leaf(volume, page)
    if not leaf:
        return wikisource.page_image(volume, page, AGENT, SCANS)
    path = SCANS / f"vol_{volume:02d}" / f"page{page:04d}-archive.jpg"
    if not path.exists():
        r = requests.get(f"{ARCHIVE}/download/{leaf[0]}/page/n{leaf[1]}.jpg",
                         headers={"User-Agent": AGENT}, timeout=180)
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)
        time.sleep(1)
    return Image.open(path)
