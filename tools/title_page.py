"""The book's title page, volume i's (scan page 11), for its home page: its
paper made one tone and its ink kept -> site/title_page.jpg.

    uv run python tools/title_page.py

The paper's own tone, estimated with the ink filled in and blurred, is divided
out, so the page is evenly lit; then anything lighter than ink is paper, with a
smooth ramp between that keeps the type's edges soft."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from dnb.scans import scan

OUT = Path(__file__).resolve().parent.parent / "site" / "title_page.jpg"
PAPER = np.array([240, 235, 224], dtype=float)       # a light cream
INK = np.array([28, 26, 24], dtype=float)            # printing ink, near black
#: lightness (0-1, of the evened page) at which ink starts and is full
PAPER_FROM, INK_FROM = 0.80, 0.45
#: specks in blank paper, (x0, y0, x1, y1), and the page about its type
SPECKS = ((322, 547, 336, 561), (898, 670, 912, 686), (234, 890, 252, 908), (608, 1306, 622, 1322))
CROP = (0, 90, 1280, 1846)

gray = scan(1, 11).convert("L")
a = np.asarray(gray).astype(float)
filled = np.where(a < np.percentile(a, 60) - 40, np.median(a), a)
tone = Image.fromarray(filled.astype(np.uint8)).resize((gray.width // 16, gray.height // 16))
tone = np.asarray(tone.filter(ImageFilter.GaussianBlur(6)).resize(gray.size, Image.BICUBIC), dtype=float)
ink = np.clip((PAPER_FROM - a / np.maximum(tone, 1)) / (PAPER_FROM - INK_FROM), 0, 1)[..., None]
for x0, y0, x1, y1 in SPECKS:
    ink[y0:y1, x0:x1] = 0
page = Image.fromarray((PAPER * (1 - ink) + INK * ink).astype(np.uint8))
page = page.crop(CROP)
page.save(OUT, quality=90)
print(f"{OUT.name}: {page.size[0]} x {page.size[1]}")
