"""What a transcriber's link means (`dnb.links`)."""
import json

import pytest

from dnb import links


@pytest.mark.parametrize("name, title, same", [
    ("Arthur Wellesley, 1st Duke of Wellington", "WELLESLEY, ARTHUR", True),
    ("William Pitt the Younger", "PITT, WILLIAM", True),
    ("Vicary Gibbs", "GIBBS, SIR VICARY", True),
    ("Peircy Brett", "BRETT, SIR PEIRCY", True),
    ("William of Conches", "WILLIAM OF CONCHES", True),
    ("Philip II of Spain", "PHILIP II OF SPAIN", True),
    ("George III of the United Kingdom", "GEORGE III", True),
    ("Alice Perrers", "PERRERS or DE WINDSOR, ALICE", True),
    ("Henry II of Castile", "HENRY II", False),
    ("John Dunning, 1st Baron Ashburton", "BARON, JOHN, M.D.", False),
    ("Henry Hoare", "HOARE, WILLIAM HENRY", False),
    ("Padua", "PADUA, JOHN OF", False),
    ("Oxford", "OXFORD", False),
    ("Saint Lucia", "MATHEWS, LUCIA ELIZABETH", False),
    ("Ware, Hertfordshire", "HIBBERT-WARE, SAMUEL", False),
])
def test_wikipedia_article_is_a_life_only_by_its_whole_name(name, title, same):
    assert links.names_this_life(name, title) is same


@pytest.fixture
def settle(tmp_path, monkeypatch):
    bodies = {("a", 25, "HASTINGS, SELINA"): "x" * 900,
              ("b", 28, "HUNTINGDON, COUNTESS OF"): "[See «SC»«LN:Hastings, Selina (DNB00)|Hastings, Selina«/LN»«/SC».]",
              ("g", 51, "SHAW-LEFEVRE, CHARLES"): "[See «SC»Lefevre«/SC».]",
              ("c", 31, "KING, EDWARD"): "x" * 900, ("d", 68, "KING, EDWARD"): "x" * 900,
              ("e", 57, "TODD, JOHN"): "x" * 900, ("f", 57, "TODD, JOHN"): "x" * 900}
    rows = []
    for (stem, volume, title), body in bodies.items():
        (tmp_path / f"{stem}.json").write_text(json.dumps({"body": body}), encoding="utf-8")
        rows.append({"filename": f"{stem}.json", "volume": volume, "title": title})
    monkeypatch.setattr(links, "current_corpus", lambda: type("C", (), {"derived": staticmethod(lambda _: tmp_path)}))
    return links.settle_link(rows)


def test_a_page_named_is_the_life_meant(settle):
    assert settle("Hastings, Selina (DNB00)", "b.json") == "a.json"
    assert settle("Huntingdon, Countess of (DNB00)", None) == "a.json"        # past the "See"
    assert settle("Shaw-Lefevre, Charles (DNB00)", "c.json") == "g.json"       # a "See" we cannot follow: itself
    assert settle("King, Edward (DNB12)", "c.json") == "d.json"
    assert settle("Todd, John (DNB00)", "f.json") == "f.json"                  # two so titled: as picked
    assert settle("Hastings, Selina", "b.json") == "b.json"
    assert settle("w:Selina, Alabama", "a.json") is None


@pytest.mark.parametrize("raw, page", [
    ("{{DNB lkpl|Mill, William Hodge|William Henry Mill}}", "Mill, William Hodge (DNB00)"),
    ("{{DNB lkpl|year=12|Lister, Samuel Cunliffe|{{sc|Lister}}}}", "Lister, Samuel Cunliffe (DNB12)"),
    ("{{DNB_lkpl|Dudley, Robert (1573-1649)|anchor=Alice Dudley|Dudley, Sir Robert}}", "Dudley, Robert (1573-1649) (DNB00)"),
    ("{{DAB lkpl|M'Culloch, James|Dict. of Austr. Biog.}}", None),
])
def test_the_dnb_s_own_link_template_names_its_page(raw, page):
    assert links.own_link(raw) == page


def test_a_namesake_is_told_by_the_page_name_then_by_the_years(tmp_path, monkeypatch):
    def life(page, volume, title, start):
        return {"filename": f"{volume}-0001-{links._address(page)}.json", "volume": volume, "title": title,
                "body_start": start, "body_length": 9000}
    protector = life("Cromwell, Oliver (1599-1658)", 13, "CROMWELL, OLIVER", "(1599–1658), the Protector")
    later = life("Cromwell, Oliver (1742?-1821)", 13, "CROMWELL, OLIVER", "(1742?–1821), biographer")
    rows = [protector, later]
    for row in rows:
        (tmp_path / row["filename"]).write_text(json.dumps({"body": row["body_start"] + "x" * 900}), encoding="utf-8")
    monkeypatch.setattr(links, "current_corpus", lambda: type("C", (), {"derived": staticmethod(lambda _: tmp_path)}))
    settle = links.settle_link(rows)

    assert settle("Cromwell, Oliver (1599-1658) (DNB00)", later["filename"]) == protector["filename"]
    assert not links._alike("Stawell, William Foster", "SHARP, THOMAS, D.D.")
    assert links._alike("Kirkcaldy, James", "KIRKALDY, SIR WILLIAM")
    # the supplement's, says the link, and no such page is there: whom the words name
    assert settle("Cromwell, Oliver (1599-1658) (DNB01)", None, lambda clue=None: later["filename"] if clue is None else None) == protector["filename"]
    assert settle("Cromwell, Oliver (1742?-1821) (DNB01)", None) == later["filename"]
    assert settle("Cromwell, Oliver (d. 1658) (DNB00)", later["filename"]) == protector["filename"]
    assert settle("Cromwell, Oliver (fl.1890) (DNB00)", later["filename"]) is None         # neither of them
    assert settle("Cromwell, Oliver (DNB00)", later["filename"]) == later["filename"]      # not said which


def test_a_link_with_no_such_page_goes_to_whom_the_words_name(settle):
    """"Mackonochie, A. H." is no page's name; the text about it says who."""
    who = lambda clue=None: {None: "c.json", "A. H. Todd ": "e.json"}.get(clue)
    assert settle("Kinge, E. (DNB00)", "f.json", who) == "c.json"
    assert settle("Todd, John (DNB00)", None, lambda clue=None: "f.json") == "f.json"
    assert links._as_spoken("Hall, Spencer T. (1812-1885)") == "Spencer T. Hall (1812-1885)"
