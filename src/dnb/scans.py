"""The DNB's page scans: rendered from the volume's DjVu on Wikisource at the
file's own width (never upscaled), fetched once and cached in data/scans/
(never committed).  For the pages Wikisource has only as raw OCR, or not at
all, that the book transcribes itself (`wikikit.scan`)."""
from __future__ import annotations

import io
import time
from pathlib import Path

import requests
from PIL import Image

from dnb import DNB

SCANS = Path("data/scans")
API = "https://en.wikisource.org/w/api.php"
AGENT = {"User-Agent": "dnb-edition/0.1 (ahaspel@gmail.com)"}


def scan_title(volume: int) -> str:
    """The volume's DjVu file on Commons/Wikisource."""
    return "File:" + DNB.page_title(volume, 1).split(":", 1)[1].rsplit("/", 1)[0]


def scan_url(volume: int, page: int) -> str:
    """The scan a supplied page names as its source: the Wikisource page."""
    return f"https://en.wikisource.org/wiki/{DNB.page_title(volume, page).replace(' ', '_')}"


def scan(volume: int, page: int) -> Image.Image:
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
