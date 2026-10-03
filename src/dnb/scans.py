"""The DNB's page scans, for the pages the book transcribes itself
(`wikikit.scan`): fetched once and cached in data/scans/ (never committed).

Most come from the volume's DjVu on Wikisource, rendered at the file's own
width (never upscaled).  Where that file is poor — some volumes' Commons
files render under 1000 px wide — a page comes instead from the Internet
Archive leaf that prints it (data/scan_sources.json): the book takes the best
scan it can find, whoever holds it."""
from __future__ import annotations

import io
import json
import time
from pathlib import Path

import requests
from PIL import Image

from dnb import DNB

SCANS = Path("data/scans")
SOURCES = Path("data/scan_sources.json")
API = "https://en.wikisource.org/w/api.php"
ARCHIVE = "https://archive.org"
AGENT = {"User-Agent": "dnb-edition/0.1 (ahaspel@gmail.com)"}


def archive_leaf(volume: int, page: int) -> tuple[str, int] | None:
    """(Archive item, leaf) for a page the book takes from the Internet
    Archive, or None (it comes from the Wikisource DjVu)."""
    if not SOURCES.exists():
        return None
    src = json.loads(SOURCES.read_text(encoding="utf-8")).get(str(volume))
    if not src or str(page) not in src["pages"]:
        return None
    return src["item"], src["pages"][str(page)]


def scan_title(volume: int) -> str:
    """The volume's DjVu file on Commons/Wikisource."""
    return "File:" + DNB.page_title(volume, 1).split(":", 1)[1].rsplit("/", 1)[0]


def scan_url(volume: int, page: int) -> str:
    """The scan a supplied page names as its source: the Archive leaf, or the
    Wikisource page."""
    leaf = archive_leaf(volume, page)
    if leaf:
        return f"{ARCHIVE}/details/{leaf[0]}/page/n{leaf[1]}"
    return f"https://en.wikisource.org/wiki/{DNB.page_title(volume, page).replace(' ', '_')}"


def scan(volume: int, page: int) -> Image.Image:
    leaf = archive_leaf(volume, page)
    if leaf:
        path = SCANS / f"vol_{volume:02d}" / f"page{page:04d}-archive.jpg"
        if not path.exists():
            r = requests.get(f"{ARCHIVE}/download/{leaf[0]}/page/n{leaf[1]}.jpg", headers=AGENT, timeout=180)
            r.raise_for_status()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(r.content)
            time.sleep(1)
        return Image.open(path)
    path = SCANS / f"vol_{volume:02d}" / f"page{page:04d}.png"
    if not path.exists():
        info = requests.get(API, params={
            "action": "query", "titles": scan_title(volume), "prop": "imageinfo",
            "iiprop": "url|size", "format": "json", "formatversion": 2},
            headers=AGENT, timeout=60).json()["query"]["pages"][0]["imageinfo"][0]
        width = info["width"]
        thumb = requests.get(API, params={
            "action": "query", "titles": scan_title(volume), "prop": "imageinfo", "iiprop": "url",
            "iiurlwidth": width, "iiurlparam": f"page{page}-{width}px", "format": "json",
            "formatversion": 2}, headers=AGENT, timeout=60).json()["query"]["pages"][0]["imageinfo"][0]
        r = requests.get(thumb["thumburl"], headers=AGENT, timeout=180)
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.open(io.BytesIO(r.content)).save(path)
        time.sleep(1)
    return Image.open(path)
