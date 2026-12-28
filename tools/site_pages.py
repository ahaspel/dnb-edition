"""The site's own pages: home, ancillary, and the book's prefatory pieces -> site/*.html.
The printed text comes from the transcription through the engine's one
pipeline, corrections and all, so a page corrected there is corrected here.

    uv run python tools/site_pages.py       # part of tools/build_all.sh

The home page's words are HOME, below, and each piece's in PIECES: edit them
THERE, never in the pages this writes.
"""
import json
import re
from pathlib import Path
from typing import NamedTuple

from dnb import DNB
from wikikit.render.ancillary import footnotes_html, render_pages
from wikikit.source_pages import load_pages


class Piece(NamedTuple):
    file: str
    title: str
    volume: int
    pages: range            # of the scan
    printed: str            # the page numbers the book prints
    says: str


PIECES = (
    Piece("statistical-account", "A Statistical Account", 63, range(5, 23), "volume lxiii, pages v&ndash;xxii",
          "How the Dictionary was made, by its editor, Sidney Lee, on finishing it in 1900: its beginnings, its "
          "workings, its contributors, and its lives counted by letter and by century."),
    Piece("supplement-preface", "Prefatory Note to the Supplement", 64, range(13, 17), "Supplement, volume i, pages v&ndash;viii",
          "Of 1901: how the first Supplement was chosen, and why it ends with the death of Queen Victoria."),
    Piece("george-smith", "Memoir of George Smith", 64, range(19, 58), "Supplement, volume i, pages xi&ndash;xlix",
          "The publisher who founded the Dictionary and paid for it, by Sidney Lee: Ruskin, Thackeray, Charlotte "
          "Bront&euml;, the <i>Cornhill Magazine</i> and the <i>Pall Mall Gazette</i>."),
    Piece("second-supplement-preface", "Prefatory Note to the Second Supplement", 67, range(9, 13),
          "Second Supplement, volume i, pages v&ndash;viii",
          "Of 1912: the lives of those who died between 1901 and 1911."),
    Piece("third-supplement-preface", "Prefatory Note, 1912&ndash;1921", 70, range(5, 8), "Third Supplement",
          "Of 1927, the first volume to come from the Oxford University Press."),
    Piece("sidney-lee", "Memoir of Sir Sidney Lee", 70, range(13, 27), "Third Supplement",
          "The Dictionary&rsquo;s second editor, and the working of the office he ran."),
)

STYLE = """
    :root { --bg: #f5f1eb; --panel: #fdfcf9; --text: #2c2416; --muted: #6b5e4f;
            --border: #d4cab8; --link: #7b3f00; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: """ + DNB.text_face + """, "Times New Roman", serif; background: var(--bg);
           color: var(--text); line-height: 1.6; }
    a { color: var(--link); text-decoration: none; }
    a:hover { text-decoration: underline; }
    table { display: block; max-width: 100%; overflow-x: auto; }
"""
PAGE = """<!DOCTYPE html>
<html lang="en">
<!-- Written by tools/site_pages.py: edit that, not this. -->
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>[[title]] &middot; Dictionary of National Biography</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <link rel="stylesheet" href="/face.css">
  <style>[[style]]
    .page { max-width: 760px; margin: 0 auto; padding: 24px 16px; }
    .card { background: var(--panel); border: 1px solid var(--border); border-radius: 2px;
            padding: 20px 32px; margin-bottom: 20px; }
    .top { display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: baseline; padding: 14px 32px; }
    .top .name { flex: 1; font-style: italic; font-size: 1.15rem; }
    .meta { color: var(--muted); font-size: 0.9rem; font-style: italic; }
    h1 { margin: 0 0 4px; font-size: 1.7rem; font-variant: small-caps; letter-spacing: 0.05em; }
    .print { overflow-wrap: break-word; }
    .print p { margin: 0; text-indent: 1.5em; }
    .print .centered, .print .centered p { text-align: center; text-indent: 0; margin: 0.7em 0; }
    .print .small-caps { font-variant: small-caps; }
    .print table { max-width: 100%; font-size: 0.85rem; border-collapse: collapse; margin: 0.8em auto; }
    .print td, .print th { padding: 1px 6px; vertical-align: top; }
    .page-marker { display: none; }
    .intro { color: var(--muted); margin: 4px 0 20px; }
    .item { border: 1px solid var(--border); border-radius: 2px; padding: 16px 22px; margin-bottom: 16px; }
    .item h2 { margin: 0 0 6px; font-size: 1.2rem; font-variant: small-caps; letter-spacing: 0.05em; }
    .item p { margin: 0 0 10px; }
  </style>
</head>
<body>
  <div class="page">
    <div class="card top">
      <a class="name" href="/home.html">Dictionary of National Biography</a>
      <a href="/index.html">Lives</a>
      <a href="/contributors.html">Contributors</a>
      <a href="/ancillary.html">Ancillary</a>
    </div>
    <div class="card">
[[body]]
    </div>
  </div>
</body>
</html>
"""
HOME = """<!DOCTYPE html>
<html lang="en">
<!-- Written by tools/site_pages.py: edit that, not this. -->
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dictionary of National Biography, 1885&ndash;1927</title>
  <meta name="description" content="The Dictionary of National Biography, 1885 to 1900, with its supplements to 1927: [[count]] lives and references, searchable, cross-referenced and signed." />
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <script src="/article-urls.js"></script>
  <script src="/search-api.js"></script>
  <script src="/typeahead.js"></script>
  <link rel="stylesheet" href="/face.css">
  <style>[[style]]
    nav { display: flex; flex-wrap: wrap; gap: 14px 28px; align-items: center; justify-content: center;
          padding: 14px 24px; font-size: 0.95rem; }
    form { position: relative; width: 280px; margin: 0; }
    input { width: 100%; padding: 6px 10px; border: 1px solid var(--border); border-radius: 3px;
            font-family: inherit; font-size: 0.9rem; background: var(--panel); color: var(--text); }
    #search-typeahead { display: none; position: absolute; top: 100%; right: 0; width: 360px;
      max-width: 90vw; margin: 4px 0 0; padding: 0; list-style: none; background: var(--panel);
      border: 1px solid var(--border); max-height: 70vh; overflow-y: auto; z-index: 100;
      font-size: 0.9rem; box-shadow: 0 4px 12px rgba(0,0,0,0.12); }
    #search-typeahead mark { background: #ffe033; padding: 0 2px; border-radius: 2px; color: inherit; }
    .hero { display: flex; flex-direction: column; align-items: center; padding: 10px 24px 32px; text-align: center; }
    .title { font-style: italic; font-size: 1.6rem; color: #5c4a32; }
    .subtitle { font-variant: small-caps; letter-spacing: 0.1em; color: var(--muted); }
    .divider { color: #8b7355; font-size: 1.4rem; letter-spacing: 0.3em; margin: 4px 0 8px; user-select: none; }
    .hero img { max-height: 74vh; max-width: 100%; border: 1px solid var(--border);
                box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
    .caption { margin-top: 10px; max-width: 34em; font-size: 0.88rem; font-style: italic; color: var(--muted); }
    @media (max-width: 720px) { form { width: 100%; } #search-typeahead { left: 0; right: auto; width: 100%; } }
  </style>
</head>
<body>
  <nav>
    <a href="/index.html">Lives</a>
    <a href="/contributors.html">Contributors</a>
    <a href="/ancillary.html">Ancillary</a>
    <form action="/index.html" method="get" role="search">
      <input id="search" type="text" name="q" placeholder="Search lives&hellip;" autocomplete="off" />
      <ul id="search-typeahead"></ul>
    </form>
  </nav>
  <div class="hero">
    <div class="title">Dictionary of National Biography</div>
    <div class="subtitle">Edited by Leslie Stephen and Sidney Lee &middot; 1885&ndash;1900, with the supplements to 1927</div>
    <div class="divider">&#x223C;&#x25C6;&#x223C;</div>
    <img src="/title_page.jpg" alt="Title page of the first volume of the Dictionary of National Biography, London, Smith, Elder, &amp; Co., 1885" />
    <div class="caption">All sixty-three volumes and the seven supplementary ones: [[count]] lives and references,
      searchable and cross-referenced, with their writers named.</div>
    <!-- imprint -->
  </div>
  <script>
    const searchClient = createSearchClient("/search-api", [[key]]);
    initTypeahead({ inputEl: document.getElementById("search"),
                    dropdownEl: document.getElementById("search-typeahead") });
  </script>
</body>
</html>
"""


def set_in(template: str, **parts: str) -> str:
    return re.sub(r"\[\[(\w+)\]\]", lambda m: parts[m[1]], template)


def printed(volume: int, pages: range, writers: frozenset[str]) -> str:
    """The pages' text as HTML, their notes after it; the Dictionary's own
    writers linked to what they wrote."""
    found, failed = load_pages(volume, pages=pages)
    if failed or not found:
        raise SystemExit(f"volume {volume}: front pages not readable: {failed}")
    doc = render_pages([(p.page, p.text) for p in found], volume, contributors=writers)
    return doc.body_html + footnotes_html(doc.footnotes)


def write(name: str, text: str) -> None:
    (Path(DNB.site_dir) / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"  site/{name}")


def main() -> None:
    rows = json.loads(DNB.derived("articles/index.json").read_text(encoding="utf-8"))
    writers = frozenset(c["full_name"] for c in json.loads(
        DNB.derived("articles/contributors.json").read_text(encoding="utf-8")))
    write("home.html", set_in(HOME, style=STYLE, count=f"{len(rows):,}", key=json.dumps(DNB.search_key)))
    for p in PIECES:
        write(f"{p.file}.html", set_in(PAGE, style=STYLE, title=p.title, body=(
            f'      <h1>{p.title}</h1>\n      <p class="meta">{p.printed}</p>\n'
            f'      <div class="print">{printed(p.volume, p.pages, writers)}</div>')))
    write("ancillary.html", set_in(PAGE, style=STYLE, title="Ancillary", body="\n".join((
        '      <h1>Ancillary</h1>\n      <p class="intro">What the book prints about itself.</p>',
        *(f'''      <div class="item">
        <h2>{p.title}</h2>
        <p>{p.says}</p>
        <a href="/{p.file}.html">Read &rarr;</a>
      </div>''' for p in PIECES)))))


if __name__ == "__main__":
    main()
