# Dictionary of National Biography

**Digital edition in preparation.** The project covers the original
63 volumes (1885–1900), the supplements of 1901, 1912 and 1927, and the
1904 *Errata*. The initial import brought together 33,824 pages across
71 volumes from [Wikisource](https://en.wikisource.org/wiki/Dictionary_of_National_Biography).

## Who wrote each life?

The initials at the foot of a biography refer to a list of writers in
that volume. A signature such as *R. B.* has to be read against the right
list. Some lists survive on Wikisource as tables, others as raw OCR,
and some require a fresh reading of the scan.

The [writer list parser](src/dnb/writers.py) recovers these local keys.
The [contributor code](src/dnb/contributors.py) connects signatures to writers.
See also the rules for [article boundaries](src/dnb/boundaries.py) and
[headings](src/dnb/headings.py).

The [DNB profile](src/dnb/__init__.py) supplies the book’s conventions to
[wikikit](https://github.com/ahaspel/wikikit), the shared publishing engine.
The [project notes](docs/dnb_project.md) record the source survey, design
decisions and measurements. When reporting an ambiguous signature, include
the volume, article heading and printed page.

## Run a first test

Use Git, [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.
Clone both repositories into the same parent directory. Skip the first
clone if you already have `wikikit` there.

```sh
git clone https://github.com/ahaspel/wikikit.git
git clone https://github.com/ahaspel/dnb-edition.git
cd dnb-edition
uv sync
uv run pytest -q tests/unit/test_profile.py
```

Run commands from this directory so [book.env](book.env) selects the
correct profile. The [project configuration](pyproject.toml) installs `../wikikit` in editable mode.
The profile test runs without the imported corpus. For database operations,
set the connection string in a private `.env` file.

```dotenv
WIKIKIT_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/dnb
```

## License

The code is [MIT licensed](LICENSE). The Wikisource text and material derived
from it are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
