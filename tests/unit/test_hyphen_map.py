"""A word broken over a page's foot is one word again, by the book's own usage."""
import json

import pytest

from dnb import DNB
from wikikit.pipeline.stages.elements import _dehyphenate


@pytest.mark.parametrize("broken, whole", [
    ("Edin- burgh", "Edinburgh"),
    ("ambassa- dor", "ambassador"),
    ("vice- chancellor", "vice-chancellor"),
    ("Campbell- Bannerman", "Campbell-Bannerman"),
    ("land- and sea-forces", "land- and sea-forces"),
])
def test_broken_word(broken, whole):
    assert _dehyphenate(broken) == whole


def test_no_small_word_is_joined_on():
    words = json.loads(DNB.data("hyphen_map.json").read_text(encoding="utf-8"))
    assert not {k for k in words if k.endswith(("-and", "-or", "-the"))}
