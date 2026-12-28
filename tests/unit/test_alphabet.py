"""One alphabet out of the main work's and the supplements'."""
from dnb.alphabet import letters, one_alphabet


def _rows(*lives):
    return [{"stable_id": str(n), "filename": f"{n}.json", "title": t, "volume": v, "body_start": s,
             "ws_page_start": n}
            for n, (v, t, s) in enumerate(lives)]


def _titles(rows):
    return [r["title"] for r in one_alphabet(rows)]


def test_a_life_of_the_supplement_stands_among_its_namesakes():
    rows = _rows((54, "STEPHEN, SIR JAMES FITZJAMES", "(1829–1894), judge"), (54, "STEPHENS, ALEXANDER", "(1757–1821)"),
                 (69, "STEPHEN, SIR ALEXANDER CONDIE", "(1850–1908)"), (69, "STEPHEN, SIR LESLIE", "(1832–1904)"))
    assert _titles(rows) == ["STEPHEN, SIR ALEXANDER CONDIE", "STEPHEN, SIR JAMES FITZJAMES",
                             "STEPHEN, SIR LESLIE", "STEPHENS, ALEXANDER"]


def test_the_printed_order_is_kept_where_it_is_not_a_plain_sort():
    printed = [(35, "MACE, THOMAS", "(1619)"), (35, "MACKAY, ALEXANDER", "(1815–1852)"), (35, "McKAY, ARCHIBALD", "(1801–1883)"),
               (35, "MACKAY, CHARLES", "(1814–1889)"), (35, "MADAN, MARTIN", "(1726)")]
    rows = _rows(*printed, (68, "McKAY, BRUCE", "(1850–1905)"))
    assert _titles(rows) == ["MACE, THOMAS", "MACKAY, ALEXANDER", "McKAY, ARCHIBALD", "McKAY, BRUCE",
                             "MACKAY, CHARLES", "MADAN, MARTIN"]


def test_the_lives_that_begin_on_one_page_are_put_in_order():
    rows = _rows((41, "OCCAM, WILLIAM", "(1349)"), (41, "OCHILTREE", "(1500)"), (41, "O’CEARNAIDH, BRIAN", "(1567)"))
    for r in rows:
        r["ws_page_start"] = 356
    assert _titles(rows) == ["OCCAM, WILLIAM", "O’CEARNAIDH, BRIAN", "OCHILTREE"]


def test_kings_go_by_number_and_namesakes_by_date():
    rows = _rows((17, "EDWARD V", "king"), (17, "EDWARD VI", "king"), (17, "EDWARD, THOMAS", "(1810)"), (67, "EDWARD VII", "king"))
    assert _titles(rows) == ["EDWARD V", "EDWARD VI", "EDWARD VII", "EDWARD, THOMAS"]
    rows = _rows((9, "CHALMERS, JAMES", "(1782–1853)"), (9, "CHALMERS, SIR JOHN", "(1756)"),
                 (67, "CHALMERS, JAMES", "(1841–1901)"))
    assert [r["volume"] for r in one_alphabet(rows)] == [9, 67, 9]


def test_a_letter_starts_at_its_first_article_and_a_stray_starts_none():
    rows = _rows((1, "ÆLFRIC", ""), (1, "ABBOT, JOHN", ""), (3, "BAKER, ANNE", ""), (3, "ALSO, STRAY", ""), (8, "CAVE, JOHN", ""))
    assert letters(rows) == [{"label": "A", "first": "0.json"}, {"label": "B", "first": "2.json"}, {"label": "C", "first": "4.json"}]
