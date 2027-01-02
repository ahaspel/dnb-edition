"""The facts a life opens with: its dates, and what the person was.

"ABBOT, GEORGE (1562–1633), archbishop of Canterbury, was ..." gives both in
its first line.  They feed the finder of lives by date and occupation; the
articles themselves are not touched.  Dates the 1904 Errata correct are read as
corrected.  The occupations are grouped by data/occupations.txt.
"""
from __future__ import annotations

import re
from typing import NamedTuple

DASH = r"\s*[–—−~-]+\s*"
Y = r"(\d{1,4})\s*(\?)?"
CENT = re.compile(r"\(\s*(?:fl\.?\s*)?(\d{1,2})(?:st|nd|rd|th) cent(?:\.|ury)[^)]*\)")


def _opening(b):
    """(the text, [(where, note)]): the life's words without markup, and the
    footnotes that stood in them."""
    notes = []
    def keep(m):
        notes.append(re.sub(r"«[^»]*»", "", m[1])); return "\x01"
    b = re.sub(r"«FN[^:»]*[:»](.*?)«/FN[^»]*»", keep, b, flags=re.S)
    t = _plain(b); at = []
    while (i := t.find("\x01")) >= 0:
        at.append((i, notes[len(at)])); t = t[:i] + t[i + 1:]
    return t, at


def _corrected(printed, notes):
    """The dates as the book's own Errata give them ("for 1809 read 1806")."""
    norm = lambda s: re.sub(r"\s", "", re.sub(DASH, "–", s))
    inside = lambda s: (re.search(r"\(([^()]*\d{3}[^()]*)\)?", s) or [0, s])[1].strip(" ()") 
    out = norm(printed)
    for n in notes:
        m = re.search(r"\bfor (.+?) read (.+)", n, re.S)
        if not m: continue
        old, new = norm(inside(m[1])), norm(inside(m[2]))
        if re.search(r"\d{3}", old) and re.match(r"[^\d]{0,4}\d{3,4}\??(?:–\d{1,4}\??)?$", new) and old in out: out = out.replace(old, new, 1)
    return out if out != norm(printed) else printed


def _plain(b):
    b = re.sub(r"«TITLE:.*?«/TITLE»", "", b, count=1, flags=re.S)
    b = re.sub(r"«LN:[^|»]*\|[^|«»]*\|", "", b)
    b = re.sub(r"«P»|«OL».*", " ¶ ", b, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"«[^»]*»", "", b)).strip()


def end_of(a, b):
    """1604–5, 1799–1805: a short second year takes its century from the first."""
    return int(b) if len(b) >= 3 else int(a[:len(a) - len(b)] + b)


def dates(s):
    """(kind, from, from_doubtful, to, to_doubtful); kind life | fl | died | born."""
    s = s.strip()
    if "B.C" in s: return None
    s = re.sub(r"^(\d{4})(\??)(\d{4}\??)$", r"\1\2–\3", s)      # the dash dropped by the press or the typist
    s = re.sub(r"(\d{4})[–-]\d{1,2}(?=\s*[–—-]\s*\d)", r"\1", s)      # 1546–7, the old and the new style of one year
    fl = bool(re.search(r"\bfl\b|reigned|written", s))
    if fl and (m := re.match(r"b\.?\s*(\d{3,4})\s*(\?)?", s)): return ("born", int(m[1]), bool(m[2]), None, False)
    if m := re.search(r"(\d{3,4})\s*(\?)?" + DASH + r"(?:fl\.?\s*)?(\?)?" + Y, s):
        if len(m[4]) >= 3 or len(m[1]) == 4 or len(m[4]) < len(m[1]):
            died = re.match(r"\s*(?:d\b|executed)", s)
            if died: return ("died", None, False, end_of(m[1], m[4]), bool(m[5]))
            return ("fl" if fl else "life", int(m[1]), bool(m[2]), end_of(m[1], m[4]), bool(m[3] or m[5]))
    if m := re.search(r"(?<!\d)(\d{2,4})\s*(\?)?", s):
        if len(m[1]) < 3 and not re.match(r"(?:fl|d)\b", s): return None
        doubt = bool(m[2]) or bool(re.search(r"\b(?:or|before|after|about|c\.)", s))
        if fl: return ("fl", int(m[1]), doubt, int(m[1]), doubt)
        if re.match(r"b\b", s): return ("born", int(m[1]), doubt, None, False)
        if re.search(r"\bd\b|died|executed", s): return ("died", None, False, int(m[1]), doubt)
    return None
ORD = r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|\w+teenth|twentieth|\w+-first)"
PEER = r"(?:duke|duchess|earl|countess|marquis|marquess|marchioness|viscount|viscountess|baron|baroness|lord|lady|baronet|bart|knight)"
RANK = re.compile(rf"^(?:(?:and|or|afterwards|called|created|commonly called|titular|de jure|and|styled|self-styled) )*(?:the )?(?:{ORD} )*(?:and {ORD} )?(?:and only |and last |or )*(?:titular )?(?:{PEER})\b", re.I)
STOP = re.compile(rf"^(?:(?:and|who|whose|which|was|is|were|are|has|had|have|born|son|sons|daughter|brother|sister|wife|widow|mother|father|nephew|niece|cousin|grandson|granddaughter|eldest|elder|younger|youngest|only|natural|illegitimate|posthumous|surviving|generally|commonly|sometimes|usually|otherwise|one of (?:his|her|their|a|an|two|three|four|the (?:\w+ )?(?:sons|children|daughters|family|twelve|ten))|descended|descendant|a native|native|a member of|of a|of an|of the family|came|belonged|belongs|appears|entered|succeeded|married|went|began|commenced|claimed|educated|in|at|by|on|when|whom|according|fl\.|(?!(?:ejected|reputed|learned|celebrated|distinguished|noted|talented|retired|alleged|pretended|converted|skilled|self-educated|uneducated|gifted|renowned|titled|sacred)\b)[a-z]+ed|said|probably|perhaps|possibly|apparently|supposed|his|her|he|she|they|from|for|as|with|after|to|twin|(?:the )?(?:{ORD}|fourth|last)(?: and| but|,)?(?: \w+){{0,3}} (?:son|daughter|child|brother|sister|wife)|(?:the )?(?:{ORD}|last|eldest|only|younger|youngest|elder|natural|surviving)(?: \w+){{0,3}} (?:son|daughter|child|brother|sister|wife)))\b", re.I)
VERB = re.compile(r"\s(?:was|is|were|has|had|born|came|belonged|appears|entered|succeeded|married|began|claimed|received|flourished|became|studied|served|matriculated|practised|lived|wrote|who|whose|son of|eldest son|second son|third son|younger son|only son|daughter of|brother of)\b")
WASA = re.compile(r"^(?:was|is|is said to have been|is described as|appears to have been) (?:an?\b|the\b|one of the(?: most| best| earliest| first)?|(?=(?:author|editor|abbot|bishop|prior|canon|master|rector|vicar|dean|king|archdeacon|compiler|translator|professor)\b)) ?([^,.;¶\[(]{3,90})")
#: What is left of "the second son of" once the kinship is cut away.
LEFT = re.compile(rf"(?:(?:the|an?|eldest|elder|youngest|younger|only|natural|surviving|last|{ORD})\b ?)+$", re.I)


def split_opening(t):
    """(dates, words before the dates, words after) of the opening."""
    for m in re.finditer(r"\(([^()]*\d[^()]*)\)", t[:260]):
        if "¶" in t[:m.start()]: break
        c = CENT.match(m[0])
        if c:
            n = int(c[1]); return ("fl", (n - 1) * 100 + 1, True, n * 100, True), t[:m.start()], t[m.end():], m[1]
        d = dates(m[1])
        if d: return d, t[:m.start()], t[m.end():], m[1]
    return None, "", t, ""


def describe(after):
    """The phrase that says what the person was, or ''."""
    s = re.sub(r"^\s*(?:\([^)]*\))?\s*[,.;:]*\s*", "", after); s = re.split(r"¶|\[|(?<=[a-z]{3})\. |; ", s)[0]
    got = []
    for c in re.split(r",\s*", re.sub(r"\([^)]*\)", "", s)[:400]):
        c = c.strip(" .,")
        if not c: continue
        if STOP.match(c):
            if not got and (m := WASA.match(c)): return VERB.split(m[1])[0].strip(), True
            if c.startswith("and ") and got and not STOP.match(c[4:]): c = c[4:]
            else: break
        v = VERB.search(" " + c); k = (" " + c)[:v.start()].strip() if v else c
        if LEFT.match(k): break
        if k and len(k) < 110: got.append(k)
        if v or len(got) >= 6: break
    return ", ".join(got), False
PREP = re.compile(r"\s(?:of|to|on|for|in|at|under|from|by|with|upon|during|against|who|whom|whose|near|called|known|commonly|about|between|as|that|which)\b.*")
TAIL = re.compile(r"-(painter|engraver|writer|maker|builder|minister|publisher|composer|player|collector|founder|merchant|singer|poet|surgeon|monk|priest|architect|artist)$")


def load_groups(p):
    fam, out = "", []
    for l in open(p, encoding="utf-8"):
        l = l.rstrip("\n")
        if l.startswith(("##", "- ")): continue      # a remark; a kind (dnb.topics)
        if l.startswith("# "): fam = l[2:]
        elif l.strip():
            n, w, x = [q.strip() for q in l.split(" | ", 2)]; out.append((fam, n, set(w.split()), re.compile(x[1:]) if x.startswith("~") else re.compile(x)))
    return out


def clauses(desc):
    for c in re.split(r", | and | or |; | & ", desc):
        c = re.sub(r"^(?:an?|the) ", "", c.strip().lower()).strip("‘’'.")
        if c: yield c


def heads(c):
    h = PREP.sub("", c).split(" ")[-1].strip("‘’'.,"); out = {h}
    if m := TAIL.search(h): out.add(m[1])
    return out
NOT = re.compile(r"^(?:(?:\w+ )?(?:friend|wife|widow|mistress|son|daughter|servant|secretary|disciple|patron|murderer|father|mother|companion|pupil|brother|sister|assistant|biographer|physician|chaplain|tutor|descendant|favourite|protégé|enemy|opponent|claimant|executioner|agent|kinsman|associate) (?:of|to)) ")
PEERS = re.compile(r"\b(?:duke|duchess|earl|countess|marquis|marquess|marchioness|viscount|viscountess|(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|\w+teenth|twentieth) (?:\w+ )?(?:baron|lord|baroness)|baroness|^(?:baron|lord) (?!of |chief|chancell|just|mayor|provost|high|pres|keep|privy|adv|lieut|chamb|treas|great|cler|steward|deputy|admiral|just))\b", re.I)


#: A minister of the crown, who is no minister of religion.
CROWN = re.compile(r"(?:prime|chief|finance|colonial|native|foreign) minister|minister (?:at buenos|of (?:state|richard|william|lands|public|education|war|justice)\b|pleni|resident)", re.I)


def groups(desc, G, pre=""):
    got = ["Peers and peeresses"] if PEERS.search(pre) or any(RANK.match(c) and PEERS.search(c) for c in desc.split(", ")) else []
    for c in clauses(desc):
        hs = heads(c); near = PREP.sub("", c) if NOT.match(c) else c
        for f, n, w, x in G:
            if n not in got and (hs & w or x.search(near)): got.append(n)
    if CROWN.search(desc):
        got = [n for n in got if n != "Clergy and divines"]
        if "Statesmen and politicians" not in got: got.append("Statesmen and politicians")
    if "Writers, other" in got and len(got) > 1: got.remove("Writers, other")
    return got


class Life(NamedTuple):
    printed: str        # the dates as the book prints them, or "" for none
    dates: tuple | None # (kind, from, from in doubt, to, to in doubt)
    amended: bool       # the dates are the Errata's, not the page's
    rank: str           # what stands between the name and the dates
    description: str    # what the person was, in the book's words


def is_pointer(text):
    """An entry that only sends the reader to another: "See Hugh."  One that
    says "See under" is a life told inside another's, and stays."""
    see = re.search(r"[\[(]?\b[Ss]ee (under )?", text[:300])
    if re.match(r"(?:(?:Earls?|Dukes?|Marquis\w*|Viscounts?|Barons?|Lords)(?:,| and|\b))+[^.]{0,40}\.?\s*[\[(]?See ", text): return True
    return bool(re.search(r"[\[(][Ss]ee (?!under)", text[:300]) and len(text) < 450 and not (see and see[1])) or text.startswith("[Pseudonym")


def read(body):
    """The facts of a life, off its opening; None for a pointer."""
    text, notes = _opening(body)
    if is_pointer(text): return None
    when, before, after, printed = split_opening(text)
    a = text.find("(" + printed + ")") if printed else -1
    near = [n for at, n in notes if a >= 0 and a <= at <= a + len(printed) + 3]
    amended = _corrected(printed, near) if near else printed
    if amended != printed and (new := dates(amended)): when = new
    return Life(printed, when, amended != printed, before.strip(" ,"), describe(after if when else text)[0])
