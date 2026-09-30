# dnb-edition

The *Dictionary of National Biography* — the original 63 volumes (1885-1900),
the 1901, 1912 and 1927 supplements, and the 1904 Errata — as a faithful
digital edition, built from its [Wikisource](https://en.wikisource.org/)
transcription by [wikikit](https://github.com/ahaspel/wikikit).

This repository is the BOOK: its profile (`src/dnb`), its data and its own
tools.  The engine lives in wikikit, which never asks which book it is
building.  A sister project to
[britannica-edition](https://github.com/ahaspel/britannica-edition).

**Status:** the source is imported (33,824 pages, 71 volumes); building is
next.  The plan and what has been measured are in
[`docs/dnb_project.md`](docs/dnb_project.md).

## Setup

wikikit is a local editable checkout beside this one:

    D:/work/wikikit        (or wherever — see [tool.uv.sources])
    D:/work/dnb-edition

Create `.env` (private, never committed) with the database URL:

    WIKIKIT_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/dnb

Then:

    uv sync
    uv run pytest

## License

The **code** in this repository is released under the [MIT License](LICENSE).

The **text** is not. The Dictionary's text comes from
[Wikisource](https://en.wikisource.org/) under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), and everything
derived from it stays under that license.
