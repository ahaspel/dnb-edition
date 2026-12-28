"""The page maps the export and the site read (wikikit.export.pages): our page
-> the number it prints, and -> the scan that shows it, as tools/build_scans.py
names it; and that scan -> the number it prints.  A leaf without
text (an endpaper, a cover, an image to spare) has no number.

    uv run python tools/page_maps.py        # part of tools/build_all.sh
"""
import json
import re

from dnb import DNB
from dnb.pages import printed_page, scan_number
from wikikit.source_pages import volume_dir


def has_text(path) -> bool:
    text = json.loads(path.read_text(encoding="utf-8"))["raw_text"]
    return bool(re.sub(r"<noinclude>.*?</noinclude>", "", text or "", flags=re.S).strip())


printed, scans = {}, {}
for volume in range(1, 71):
    files = {int(p.stem[-4:]): p for p in sorted(volume_dir(volume).glob("vol*-page*.json"))}
    pages = sorted(files)
    printed[str(volume)] = {str(p): n for p in pages
                            if (n := printed_page(volume, p)) and has_text(files[p])}
    scans[str(volume)] = {str(p): str(n) for p in pages if (n := scan_number(volume, p))}
by_scan = {v: {scans[v][p]: n for p, n in table.items()} for v, table in printed.items()}
for name, table in (("printed_pages.json", printed), ("printed_pages_leaf.json", by_scan),
                    ("scan_map.json", scans)):
    out = DNB.derived(name)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(table), encoding="utf-8")
print(f"page maps: {sum(map(len, printed.values()))} numbered pages")
