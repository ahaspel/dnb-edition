"""The lists of writers: every shape the book's pages come in reads as
(initials, name), and the initials are checked against the name they come from."""
import pytest

from dnb.writers import agrees, parse_line, rows_of


@pytest.mark.parametrize("line, rows", [
    # a transcribed line: initials, leaders, name
    ("G. A. A. . . . G. A. Aitken.", [("G. A. A.", "G. A. Aitken")]),
    # the leaders swallowed an initial's own stop
    ("R. E. A . . R. E. Anderson.", [("R. E. A.", "R. E. Anderson")]),
    ("R. B-l. . . . Richard Bagwell.", [("R. B-l.", "Richard Bagwell")]),
    # OCR lost the leaders; the name itself begins with initials
    ("G. F. R. B. G. F. Russell Barker.", [("G. F. R. B.", "G. F. Russell Barker")]),
    ("W. B The Rev. William Benham.", [("W. B.", "The Rev. William Benham")]),
    # OCR ran the page's two columns into one line
    ("G. A. A. . . G. A. Aitken. L. D. . . Major Leonard Darwin, R.E.",
     [("G. A. A.", "G. A. Aitken"), ("L. D.", "Major Leonard Darwin, R.E")]),
    # a name's particle is printed among the initials, without a stop
    ("G. Le G. N. . . . G. Le Grys Norgate.", [("G. Le G. N.", "G. Le Grys Norgate")]),
    ("J. E. G. de M. . . . J. E. G. de Montmorency.", [("J. E. G. de M.", "J. E. G. de Montmorency")]),
    ("E. im T. . . . E. im Thurn.", [("E. im T.", "E. im Thurn")]),
    # a ligature capital is an initial
    ("Æ. M. . . Æneas Mackay, LL.D.", [("Æ. M.", "Æneas Mackay, LL.D")]),
    # a Mac printed with a turned comma
    ("M. M‘A. . . . Miss Margaret MacArthur.", [("M. M'A.", "Miss Margaret MacArthur")]),
    ("H. M‘L. I. . . . H. M‘Leod Innes.", [("H. M'L. I.", "H. M‘Leod Innes")]),
])
def test_a_line_reads_as_its_entries(line, rows):
    assert parse_line(line) == rows


def test_a_table_and_a_page_read_by_columns_read_the_same():
    table = "{|\n|-\n|R. B.\n|The Rev. [[Author:Ronald Bayne|Ronald Bayne]].\n|-\n|T. B.\n|Thomas Bayne.\n|}"
    assert rows_of(table) == [("R. B.", "The Rev. Ronald Bayne"), ("T. B.", "Thomas Bayne")]
    # OCR read the column of initials, then the column of names
    columns = "J. G. A. .\nJ. A-N\nW. A. J, A.\nJ. G. ALGER.\nTHE REV. JOHN ANDERSON.\nW. A. J. ARCHBOLD."
    assert rows_of(columns) == [("J. G. A.", "J. G. ALGER"), ("J. A-N.", "THE REV. JOHN ANDERSON"),
                                ("W. A. J. A.", "W. A. J. ARCHBOLD")]
    # small type is set inside its line, and a cell's style is not its text
    assert rows_of("{|\n|-\n|F. W-<small>T.</small>\n|{{ts|it}}|Francis Watt\n|}") == [("F. W-T.", "Francis Watt")]
    # a table opened in the page's header leaves its first cell there
    assert rows_of("<noinclude>{|\n|</noinclude>A. A.\n|The Rev. Canon Ainger.\n|}") == [("A. A.", "The Rev. Canon Ainger")]
    # a bishop signs his see
    assert rows_of("John Ossory . . The Rt. Rev. John Henry Bernard, D.D., Bishop of Ossory.") == \
        [("John Ossory", "The Rt. Rev. John Henry Bernard, D.D., Bishop of Ossory")]
    # a hard space written as an entity is a space
    assert rows_of("W.&nbsp;B.&nbsp;O. . . W. B. Owen.") == [("W. B. O.", "W. B. Owen")]


@pytest.mark.parametrize("initials, name, verdict", [
    ("G. A. A.", "G. A. Aitken", "full"),
    ("R. B.", "The Rev. Ronald Bayne", "full"),
    ("E. H.-A.", "E. Heron-Allen", "full"),                    # a hyphened surname
    ("M. M'A.", "Miss Margaret MacArthur", "full"),            # Mac surnames
    ("N. McC.", "Norman Maccoll", "full"),
    ("R. B-l.", "Richard Bagwell", "full"),                    # the book's distinguishing tail
    ("S. L.", "Sidney Lee. F.R.S", "full"),                    # credentials after a stop
    ("G. G. P.", "The Rev. Canon Perry", "surname"),           # no forenames printed
    ("B. K. D.", "R. K. Douglas", "no"),                       # an OCR fault the book exposes
    ("T. F.", "The Rev. the President of Corpus Christi College, Oxford", "no"),   # printed so
    ("G. Le G. N.", "G. Le Grys Norgate", "full"),             # a particle is a letter
    ("J. E. G. de M.", "J. E. G. de Montmorency", "full"),
    ("Æ. M.", "Æneas Mackay, LL.D", "full"),                   # a ligature capital
])
def test_the_initials_are_made_from_the_name(initials, name, verdict):
    assert agrees(initials, name) == verdict
