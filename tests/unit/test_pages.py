"""The number a page prints, and the scan that shows it."""
import json
from pathlib import Path

import pytest

from dnb.pages import printed_page, scan_number


@pytest.mark.parametrize("volume, page, number", [
    (1, 15, 1), (1, 16, 2), (69, 418, 408), (70, 351, 325),
    (46, 407, 401), (46, 414, 402),          # six images to spare between them
    (52, 225, 215), (52, 227, 216),          # one page photographed twice
    (1, 14, None),                           # the lives have not begun
])
def test_a_page_has_the_number_it_prints(volume, page, number):
    assert printed_page(volume, page) == number


def test_every_volume_has_a_copy_and_its_pages_a_leaf():
    copies = json.loads(Path("data/scan_copies.json").read_text(encoding="utf-8"))["copies"]
    runs = json.loads(Path("data/scan_pages.json").read_text(encoding="utf-8"))["volumes"]
    assert set(copies) == set(runs) == {str(v) for v in range(1, 71)}
    assert len(set(copies.values())) == 70
    for v, rows in runs.items():
        for (_, end, _), (start, _, _) in zip(rows, rows[1:]):
            assert end < start, v
        leaves = [p + s for a, b, s in rows for p in range(a, b + 1)]
        assert len(leaves) == len(set(leaves)) and min(leaves) >= 0, v


def test_the_scans_run_on_past_the_images_to_spare():
    assert [scan_number(46, p) for p in (407, 408, 413, 414)] == [407, None, None, 408]
    assert [scan_number(52, p) for p in (225, 226, 227)] == [225, None, 226]
    assert scan_number(1, 15) == 15
