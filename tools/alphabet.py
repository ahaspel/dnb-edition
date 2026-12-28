"""How a reader browses the Dictionary: one alphabet, the supplements merged in
(dnb.alphabet).  Each article's place in it goes into the index as `order`, and
the article each letter starts at into <derived>/volumes.json; the list page
reads both.

    uv run python tools/alphabet.py         # part of tools/build_all.sh
"""
import json

from dnb import DNB
from dnb.alphabet import letters, one_alphabet

path = DNB.derived("articles/index.json")
rows = json.loads(path.read_text(encoding="utf-8"))
merged = one_alphabet(rows)
for n, row in enumerate(merged):
    row["order"] = n                            # the rows themselves stay in the book's order
path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
found = letters(merged)
DNB.derived("volumes.json").write_text(json.dumps([{"volume": 1, "divisions": found}], ensure_ascii=False), encoding="utf-8")
print(f"one alphabet: {len(merged)} articles under", " ".join(d["label"] for d in found))
