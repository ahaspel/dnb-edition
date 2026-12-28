"""What becomes of a word broken over the foot of a page -> data/hyphen_map.json.

1,792 of the DNB's pages end inside a word, set with a plain hyphen ("Edin-" /
"burgh"); a few more are broken inside a page, where a transcriber kept the
printed line's end.  The book's own text decides: the compound keeps its hyphen
where it is printed with one more often than as one word ("vice-chancellor"),
and closes up otherwise.  A word found neither way closes up at a page's foot,
unless both halves are words the book uses often; inside a page it is left as
it stands ("fifteenth- and sixteenth-century").  The engine's body producer
reads the map (`elements._dehyphenate`).

    uv run python tools/build_hyphen_map.py        # part of tools/build_all.sh
"""
import json
import re
from collections import Counter

from dnb import DNB
from wikikit.corrections import apply_corrections
from wikikit.source_pages import load_payloads
from wikikit.util.strings import LETTER as _L
from wikikit.volumes import article_ws_range

_NOINCLUDE = re.compile(r"<noinclude>.*?</noinclude>", re.S)
_SECTION = re.compile(r"<section[^>]*>")
_FOOT = re.compile(rf"({_L}{{2,}})-\Z")
_HEAD = re.compile(rf"{_L}{{2,}}")
_INSIDE = re.compile(rf"(?<!{_L})({_L}{{2,}})-\s+({_L}{{2,}})")
#: a suspended hyphen's next word ("land- and sea-forces")
_SUSPENDED = {"and", "or", "to", "nor", "but", "as", "in", "the", "et", "und", "of"}
#: seen this often, a half is a word of its own
_COMMON = 60


def volume_pages(volume: int) -> list[str]:
    first, last = article_ws_range(volume)
    pages = [(q["page_number"], q["raw_text"]) for _, q in load_payloads(volume, strict=False)[0]]
    # corrections apply over the volume as a whole: a mark no page holds keeps the pages apart
    text = apply_corrections("\x02".join(t for n, t in pages if first <= n <= last), volume)
    return [_SECTION.sub("", _NOINCLUDE.sub("", t)).strip() for t in text.split("\x02")]


def build() -> tuple[dict[str, str], list[str]]:
    solid, hyphened, feet, inside = Counter(), Counter(), set(), set()
    for volume in range(1, 71):
        pages = volume_pages(volume)
        for t in pages:
            low = t.lower()
            solid.update(re.findall(rf"{_L}{{2,}}", low))
            hyphened.update(re.findall(rf"(?<!{_L})({_L}{{2,}}-{_L}{{2,}})", low))
            inside.update((a, b) for a, b in _INSIDE.findall(low) if b not in _SUSPENDED)
        for before, after in zip(pages, pages[1:]):
            x, y = _FOOT.search(before), _HEAD.match(after)
            if x and y:
                a, b = x[1].lower(), y[0].lower()
                feet.add((a, b))
                if y[0][0].isupper():         # no word is broken before a capital ("Ave-" / "Mary Lane")
                    hyphened[f"{a}-{b}"] += solid[a + b] + 1
    out, coined = {}, []
    for a, b in sorted(feet | inside):
        word = f"{a}-{b}"
        if hyphened[word] or solid[a + b]:
            out[word] = "keep" if hyphened[word] > solid[a + b] else "drop"
        elif (a, b) in feet and b not in _SUSPENDED:
            out[word] = "keep" if min(solid[a], solid[b]) >= _COMMON else "drop"
            coined.append(f"{word}:{out[word]}")
    return out, coined


if __name__ == "__main__":
    mp, coined = build()
    out = DNB.data_path("hyphen_map.json")
    out.write_text(json.dumps(mp, indent=0, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out}: {dict(Counter(mp.values()))}; found nowhere else in the book: {len(coined)}")
    print("kept:", " ".join(k for k, v in mp.items() if v == "keep"))
    print("found nowhere else:", " ".join(coined))
