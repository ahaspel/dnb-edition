"""The lives print two columns, whatever the ink suggests (vol. 67, scan page 622)."""
from dnb import scans


def test_the_lives_are_two_columns_and_a_title_page_is_left_to_the_ink(monkeypatch):
    monkeypatch.setattr(scans, "_list_pages", lambda volume: frozenset({13}))
    monkeypatch.setattr("wikikit.volumes.article_ws_range", lambda volume: (21, 664))
    assert [scans.page_layout(67, n).columns for n in (3, 13, 21, 622, 664, 665)] == [None, 2, 2, 2, 2, None]
