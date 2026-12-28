"""Fetch the page scans the site shows: one Internet Archive copy a volume
(data/scan_copies.json), its page-image file whole, into data/scans/archive/
(never committed).  Run again after an interruption: a finished file is kept,
a part-file is resumed, and each is checked against the Archive's own md5.

    uv run python tools/fetch_scans.py [VOL ...]
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

COPIES = Path("data/scan_copies.json")
OUT = Path("data/scans/archive")
AGENT = {"User-Agent": "wikikit/0.2 (DNB scans)"}
WORKERS = 3                      # the Archive is a commons


def page_file(item: str) -> dict:
    files = requests.get(f"https://archive.org/metadata/{item}", headers=AGENT, timeout=120).json()["files"]
    return next(f for f in files if f["name"].endswith("_jp2.zip") and not f["name"].endswith("_raw_jp2.zip"))


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while block := f.read(1 << 22):
            h.update(block)
    return h.hexdigest()


def fetch(volume: int, item: str) -> str:
    done = OUT / f"vol{volume:02d}_{item}.zip"
    if done.exists():
        return f"vol {volume}: have it"
    part = done.with_suffix(".part")
    for attempt in range(8):
        try:
            f = page_file(item)
            size = int(f["size"])
            have = part.stat().st_size if part.exists() else 0
            if have < size:
                head = AGENT | ({"Range": f"bytes={have}-"} if have else {})
                with requests.get(f"https://archive.org/download/{item}/{f['name']}", headers=head,
                                  stream=True, timeout=120) as r:
                    r.raise_for_status()
                    with part.open("ab" if r.status_code == 206 else "wb") as out:
                        for block in r.iter_content(1 << 20):
                            out.write(block)
            if part.stat().st_size == size:
                if md5(part) == f["md5"]:
                    part.replace(done)
                    return f"vol {volume}: {size / 1e6:.0f} MB, md5 agrees"
                part.unlink()
        except (requests.RequestException, OSError, ValueError, KeyError, StopIteration) as e:
            print(f"vol {volume}: {type(e).__name__}, trying again", flush=True)
        time.sleep(15 * (attempt + 1))
    return f"vol {volume}: FAILED ({item})"


def main() -> None:
    copies = json.loads(COPIES.read_text(encoding="utf-8"))["copies"]
    want = [int(a) for a in sys.argv[1:]] or sorted(map(int, copies))
    OUT.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(WORKERS) as pool:
        results = []
        for line in pool.map(lambda v: fetch(v, copies[str(v)]), want):
            print(line, flush=True)
            results.append(line)
    failed = [r for r in results if "FAILED" in r]
    print(f"{len(results) - len(failed)} of {len(results)} volumes here")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
