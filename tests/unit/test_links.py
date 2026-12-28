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
    assert settle("Shaw-Lefevre, Charles (DNB00)", "c.json") == "c.json"       # a "See" we cannot follow
    assert settle("King, Edward (DNB12)", "c.json") == "d.json"
    assert settle("Todd, John (DNB00)", "f.json") == "f.json"                  # two so titled: as picked
    assert settle("Hastings, Selina", "b.json") == "b.json"
    assert settle("w:Selina, Alabama", "a.json") is None
