"""Where DNB entries start.  Every case is a shape the 2026-09-30 census found
in the real stream (docs/dnb_project.md, "Phase 2 census")."""
import pytest

from dnb.boundaries import article_starts


def starts(stream, section_keys=()):
    return [stream[o:o + 12] for o in article_starts(stream, [], list(section_keys))]


@pytest.mark.parametrize("line", [
    "«B»JOHNSON«/B», SAMUEL (1709–1784), lexicographer",
    "«B»EDWARD«/B» or «B»EADWARD«/B», called the {{sc|Confessor}}",
    "«B»KER,«/B» JOHN («I»d«/I». 1741), Latin poet",
    "«B»ST. HELENS«/B», {{sc|Baron}}. [See {{sc|Fitzherbert, Alleyne}}.]",
    "«B»LOUTHERBOURGH (LOUTHERBOURG)«/B», PHILIP JAMES",
    "«B»ABBADIE«/B», JACQUES (or JAMES), D.D.(1654?–1727), dean",
    "[[Author:Robert Abbot|«B»ABBOT«/B», ROBERT]] (1588?–1662?), divine",
    "«B»[[Author:Francis Godolphin|GODOLPHIN]]«/B», FRANCIS",
    "«B»ABOYNE«/B»,{{sc|Viscount}} and {{sc|Earl of.}} [See {{sc|Gordon}}.]",
    "«B»ÆLFRIC«/B» («I»fl«/I». 1006), abbot",
    # lower case AFTER a capitals first word
    "«B»EDWIN or EADWINE«/B», Lat. {{sc|Æduines}} (585?–633), king",
    "«B»POCKRICH, POKERIDGE, or PUCKERIDGE«/B», RICHARD (1690?–1759)",
    "«B»AYLESFORD, Earl of«/B». [See «B»{{sc|Finch}}.«/B»]",
    # a Mc name printed with a small c
    "«B»McARTHUR«/B», JOHN (1755–1840), author",
    "[[Author:Thomas M'Crie (1772-1835)|«B»McCRIE«/B», THOMAS]]. D.D.",
    "«B»M'CRIE«/B», THOMAS (1772–1835)",
    "«B»MacCUNN, HAMISH (JAMES)«/B» (1868–1916), musical composer",
])
def test_a_headword_starts_an_entry(line):
    stream = "the end of the last entry.\n\n" + line + " and so on.\n"
    assert starts(stream) == [line[:12]]


@pytest.mark.parametrize("line", [
    # a relative treated inside another entry: bold SMALL capitals
    "«B»{{sc|Hugford, Ferdinando Enrico}}«/B» (1696-1771), elder brother",
    # in-entry emphasis
    "«B»{{sc|Bacon's Works}}«/B» may be divided into three classes",
    # title page
    "«B»New York«/B»",
    # the List of Writers heading
    "«B»{{sc|TO}}«/B»",
    # unbolded capitals — the same shape opens continuations
    "MSS. British Museum, and printed letters by him",
    # a lone bold initial
    "«B»A«/B» second edition appeared",
])
def test_a_lookalike_does_not(line):
    assert starts("text.\n\n" + line + " more.\n") == []


def test_a_headword_wrapped_after_or_is_one_entry():
    stream = ("the last entry ends.\n\n"
              "«B»BRICMORE«/B», «B»BRICHEMORE«/B», or\n"
              "«B»BRYGEMOORE«/B», H—— (14th cent.), surnamed {{sc|Sophista}}")
    assert article_starts(stream, [], []) == [stream.index("«B»BRICMORE")]


def test_a_headword_mid_line_is_not_a_start():
    assert starts("as noted by «B»JOHNSON«/B», SAMUEL, above.\n") == []


def test_a_headword_right_after_a_section_begin_is_a_start():
    """Some follow their <section begin> without a line break; the tag is a
    KEY now, so its offset is where the headword sits."""
    stream = "the last entry ends.«B»BRADY«/B», NICHOLAS (1659–1726), divine"
    at = stream.index("«B»")
    assert article_starts(stream, [], [(at, "Brady, Nicholas")]) == [at]


def test_cross_references_are_entries_of_their_own():
    """2,105 of them share a neighbour's section; each is still an entry
    (decided 2026-09-30: faithful to the book)."""
    stream = ("{{DNB AHG}}\n"
              "«B»ABOYNE«/B»,{{sc|Viscount}} and {{sc|Earl of.}} [See {{sc|Gordon}}.]\n\n"
              "«B»ABRAHAM«/B», ROBERT (1773–1850), a London architect")
    assert article_starts(stream, [], []) == [
        stream.index("«B»ABOYNE"), stream.index("«B»ABRAHAM")]


def test_section_names_play_no_part():
    """The same section name over two entries (`Gunthorpe, John` heading
    GUNTON, SIMON) and two names over one entry change nothing."""
    stream = ("«B»GUNTHORPE«/B», JOHN (d. 1498), dean\n"
              "«B»GUNTON«/B», SIMON (1609–1676), divine\n"
              "continued on the next page.")
    keys = [(0, "Gunthorpe, John"), (stream.index("«B»GUNTON"), "Gunthorpe, John"),
            (stream.index("continued"), "Gunton, Simon/")]
    assert article_starts(stream, [], keys) == [0, stream.index("«B»GUNTON")]
