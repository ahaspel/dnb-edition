"""Fetch what every DNB signature template renders as: data/signatures.json.

An entry ends with its contributor's signature, a template per contributor:
`{{DNB LC}}` renders `[[Author:Lionel Henry Cust|L. C.]]`.  The template's
NAME says which person (two contributors with the same initials get `AC Cates`
and `AC Clark`); its RENDERING says what the book prints ("A. C.") and whose
author page that is.  Wikisource's renderer is the oracle for the template, so
each name is expanded there once (`action=expandtemplates`, batched) rather
than guessed from its spelling.

    uv run python tools/fetch_signatures.py        # from the repository root

Every bare `{{DNB <name>}}` in the source pages is collected (MediaWiki ignores
the spaces around a template name, so `{{DNB  EIC}}` is `EIC`).  The output maps
each FULL template name ("DNB LC" — the engine's key, `wikikit.contributors.
signatures`, which renders each signature as `printed`) to:

    printed  the signature as the book prints it ("L. C.")
    author   the Author: page it links to ("Lionel Henry Cust"), or null
    raw      the full expansion, for the record

A name whose expansion is not a single linked signature is written with
`author` null and listed at the end, never dropped.

Entries with `raw` null are ours: signatures `corrections.json` writes that
Wikisource has no template for ({{DNB PAB}}, "P. A. B.").  They are kept.
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import requests
from sqlalchemy import select

from wikikit.db.models import SourcePage
from wikikit.db.session import SessionLocal

sys.stdout.reconfigure(encoding="utf-8")

API = "https://en.wikisource.org/w/api.php"
AGENT = "wikikit/0.2 (DNB signatures)"
OUT = Path("data/signatures.json")
BATCH = 250
# The page the expansions are rendered on: any DNB page — the templates do not
# vary by page, and a real title keeps {{PAGENAME}}-style magic words honest.
CONTEXT = "Page:Dictionary of National Biography volume 01.djvu/5"

_SIG = re.compile(r"\{\{\s*DNB[ _]+([^{}|]+?)\s*\}\}")
_LINKED = re.compile(r"\[\[\s*Author:([^|\]]+)\|([^\]]+)\]\]")
_TAGS = re.compile(r"<[^>]+>")
_SEP = "⟦{}⟧"                     # ⟦i⟧ — cannot occur in a rendering


def source_names() -> Counter:
    names = Counter()
    with SessionLocal() as s:
        for text in s.scalars(select(SourcePage.wikitext)):
            names.update(_SIG.findall(text or ""))
    return names


def expand(names: list[str]) -> dict[str, str]:
    out = {}
    for start in range(0, len(names), BATCH):
        chunk = names[start:start + BATCH]
        text = "".join(_SEP.format(i) + "{{DNB " + n + "}}" for i, n in enumerate(chunk))
        text += _SEP.format(len(chunk))
        r = requests.post(API, data={
            "action": "expandtemplates", "text": text, "prop": "wikitext",
            "format": "json", "formatversion": 2, "title": CONTEXT},
            headers={"User-Agent": AGENT}, timeout=120)
        r.raise_for_status()
        parts = re.split(r"⟦\d+⟧", r.json()["expandtemplates"]["wikitext"])
        if len(parts) != len(chunk) + 2:
            raise RuntimeError(f"batch at {start}: {len(parts) - 2} renderings for {len(chunk)} names")
        out.update(zip(chunk, parts[1:-1]))
        print(f"  expanded {start + len(chunk)}/{len(names)}", flush=True)
        time.sleep(1)
    return out


def main() -> int:
    counts = source_names()
    print(f"{sum(counts.values())} signatures in the source, {len(counts)} distinct names")
    rendered = expand(sorted(counts))
    table = {k: v for k, v in json.loads(OUT.read_text(encoding="utf-8")).items() if v["raw"] is None}
    odd = []
    for name in sorted(rendered):
        raw = rendered[name]
        if f"DNB {name}" in table:
            continue
        links = _LINKED.findall(raw)
        if len(links) == 1:
            author, printed = links[0]
            table[f"DNB {name}"] = {"printed": _TAGS.sub("", printed).strip(), "author": author.strip(),
                                    "raw": raw}
        else:
            text = _TAGS.sub("", raw).strip()
            table[f"DNB {name}"] = {"printed": text, "author": None, "raw": raw}
            odd.append(name)
    OUT.write_text(json.dumps(table, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(table)} names to {OUT}")
    print(f"{len(odd)} without a single author link:")
    for name in odd:
        print(f"  {name!r} ({counts[name]}): {rendered[name][:160]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
