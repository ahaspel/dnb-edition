"""The number a page prints.  Our pages are numbered as the volume's file on
Wikisource counts its images; the book numbers the lives from 1.  Within a
volume the two keep step, but for the two whose file has images to spare.
Measured on the running heads of both the transcription and the page scans
(2026-12-28)."""
from __future__ import annotations

#: volume -> [(from our page, step)]: printed page = our page - step.
_STEPS: dict[int, list[tuple[int, int]]] = {
    v: [(1, 6)] for v in range(1, 71)
} | {1: [(1, 14)], 2: [(1, 12)], 4: [(1, 4)], 5: [(1, 8)], 6: [(1, 12)], 8: [(1, 4)],
     10: [(1, 8)], 16: [(1, 7)], 23: [(1, 8)], 24: [(1, 14)], 37: [(1, 14)], 44: [(1, 12)],
     45: [(1, 8)], 46: [(1, 6), (414, 12)], 50: [(1, 12)], 51: [(1, 8)],
     52: [(1, 10), (227, 11)], 54: [(1, 7)], 58: [(1, 8)], 63: [(1, 24)], 64: [(1, 62)],
     65: [(1, 12)], 66: [(1, 14)], 67: [(1, 20)], 68: [(1, 20)], 69: [(1, 10)], 70: [(1, 26)]}


def printed_page(volume: int, page: int) -> int | None:
    """The number our page prints, or None before the lives begin."""
    step = [s for start, s in _STEPS[volume] if page >= start][-1]
    return page - step if page > step else None


def scan_number(volume: int, page: int) -> int | None:
    """The number of our page's scan: our own, less the images to spare before
    it, so that a reader turning the scans meets no gap.  None for those images."""
    steps = _STEPS[volume]
    for (_, before), (start, after) in zip(steps, steps[1:]):
        if start - (after - before) <= page < start:
            return None
    return page - ([s for start, s in steps if page >= start][-1] - steps[0][1])
