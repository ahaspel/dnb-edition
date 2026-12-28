"""A DNB heading is the subject's full name, past the bold surname
(dnb/headings.py) — through the engine's own title producer, with this
repository's book, the DNB, selected."""
import pytest

from dnb import DNB
from dnb.headings import heading_end
from wikikit.pipeline.stages.elements._title import produce_title


def title(opening):
    body, span = produce_title(opening)
    return span, body


def test_the_dnb_names_its_heading_hook():
    assert DNB.heading_end is heading_end


@pytest.mark.parametrize("opening, span, body_starts", [
    ("«B»JOHNSON«/B», SAMUEL (1709–1784), lexicographer",
     "«B»JOHNSON«/B», SAMUEL", "(1709–1784)"),
    ("«B»ROTHSCHILD«/B», LIONEL NATHAN {{sc|de}} (1808–1879), banker",
     "«B»ROTHSCHILD«/B», LIONEL NATHAN {{sc|de}}", "(1808–1879)"),
    ("«B»KER,«/B» JOHN («I»d«/I». 1741), Latin poet",
     "«B»KER,«/B» JOHN", "(«I»d«/I»"),
    ("«B»GORDON«/B», {{sc|Sir}} ROBERT (1647–1704), man of science",
     "«B»GORDON«/B», {{sc|Sir}} ROBERT", "(1647–1704)"),
    ("«B»DAMPIER«/B», THOMAS, D.D. (1748–1812), bishop of Ely",
     "«B»DAMPIER«/B», THOMAS, D.D.", "(1748–1812)"),
    ("[[Author:Robert Abbot|«B»ABBOT«/B», ROBERT]] (1588?–1662?), divine",
     "«B»ABBOT«/B», ROBERT", "(1588?–1662?)"),
    ("«B»McDONNELL,«/B» {{sc|Sir}} ALEXANDER\n(1794–1875), commissioner",
     "«B»McDONNELL,«/B» {{sc|Sir}} ALEXANDER", "(1794–1875)"),
    ("«B»BRERELEY«/B» or «B»BRIERLEY«/B», ROGER (1586–1637), divine",
     "«B»BRERELEY«/B» or «B»BRIERLEY«/B», ROGER", "(1586–1637)"),
])
def test_the_heading_is_the_full_name(opening, span, body_starts):
    got_span, body = title(opening)
    assert got_span == span
    assert body.lstrip().startswith(body_starts)


@pytest.mark.parametrize("opening, span", [
    # a trailing rank in small capitals stays in the body
    ("«B»ABOYNE«/B»,{{sc|Viscount}} and {{sc|Earl of.}} [See {{sc|Gordon}}.]",
     "«B»ABOYNE«/B»"),
    # a peerage in lower case ends the name
    ("«B»BRYDGES«/B», JAMES, first {{sc|Duke of Chandos}} (1673–1744)",
     "«B»BRYDGES«/B», JAMES"),
    ("«B»TUFTON«/B», SACKVILLE, ninth {{sc|Earl of Thanet}} (1767–1825)",
     "«B»TUFTON«/B», SACKVILLE"),
    # a cross-reference with no forenames
    ("«B»STRANGE«/B». [See also {{sc|L'Estrange}}.]", "«B»STRANGE«/B»"),
    # capitals running on into prose are not a name
    ("«B»SMITH«/B», HCNO or something else entirely", "«B»SMITH«/B»"),
    # a lone capital is no forename
    ("«B»ALF-«/B» [See {{sc|Ælf-}}]", "«B»ALF-«/B»"),
])
def test_it_stops_where_the_name_does(opening, span):
    assert title(opening)[0] == span


def test_a_rank_after_a_comma_stays_in_the_body():
    """A particle joins the name (`NATHAN {{sc|de}}`); a rank after a comma does
    not — as EB1911's BARON does not."""
    span, body = title("«B»SCOTT«/B», WALTER, {{sc|Earl of Tarras}} (1644–1693), born")
    assert span == "«B»SCOTT«/B», WALTER"
    assert body.startswith("{{sc|Earl of Tarras}}")


@pytest.mark.parametrize("opening, span", [
    # small capitals joined WITHOUT a comma are the name (the comma line)
    ("«B»ANNE«/B» {{sc|of Bohemia}} (1366–1394), first queen of Richard II",
     "«B»ANNE«/B» {{sc|of Bohemia}}"),
    ("«B»ADAM«/B» {{sc|the Carthusian}} («I»fl.«/I» 1340) is described",
     "«B»ADAM«/B» {{sc|the Carthusian}}"),
    ("«B»ADOLPHUS FREDERICK«/B» {{sc|Duke of Cambridge}} (1774–1850), the tenth",
     "«B»ADOLPHUS FREDERICK«/B» {{sc|Duke of Cambridge}}"),
    # `or` before an alternative continues it
    ("«B»ABBOT«/B» {{sc|Sir}} MAURICE or MORRIS (1565–1642), an eminent merchant",
     "«B»ABBOT«/B» {{sc|Sir}} MAURICE or MORRIS"),
    ("«B»AGAS«/B» RADULPH or RALPH (1540?–1621), a land-surveyor",
     "«B»AGAS«/B» RADULPH or RALPH"),
    ("«B»ADALBERT«/B» {{sc|Levita}} or {{sc|Diaconus}} («I»fl.«/I» 700), an early",
     "«B»ADALBERT«/B» {{sc|Levita}} or {{sc|Diaconus}}"),
    # a lower-case description is body
    ("«B»ADAM«/B» {{sc|Scotus}}, or {{sc|Anglicus}} («I»fl«/I». 1180), was",
     "«B»ADAM«/B» {{sc|Scotus}}, or {{sc|Anglicus}}"),
    ("«B»ÆLFRIC«/B» called {{sc|Bata}} (or the bat) («I»fl«/I». 1005), was",
     "«B»ÆLFRIC«/B»"),
    ("«B»ÆLFTHRYTH«/B» or in Latin ELFRIDA (945?–1000), was the daughter",
     "«B»ÆLFTHRYTH«/B»"),
])
def test_the_comma_line(opening, span):
    assert title(opening)[0] == span


def test_a_heading_never_ends_inside_an_author_link():
    """HALLIWELL-PHILLIPPS: the link opens in the middle of the heading."""
    opening = ("«B»HALLIWELL«/B», afterwards [[Author:James Orchard Halliwell-Phillipps|"
               "«B»HALLIWELL-PHILLIPPS«/B», JAMES ORCHARD]] (1820–1889), biographer")
    end = heading_end(opening, opening.rindex("«/B»") + len("«/B»"))
    assert opening[end:] == " (1820–1889), biographer"
