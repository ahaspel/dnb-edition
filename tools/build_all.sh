#!/bin/bash
# Build the DNB from its imported source: detect every entry, then assemble
# and export the corpus.  The book's own driver — deliberately short.  What
# EB1911's rebuild_all.sh does beyond this (printed-page map, post-export
# resolution, gates, bundles) arrives here as the DNB needs each piece; a
# shared driver is extracted once both exist, not guessed at now.
#
# Volume 71, the Errata, is apparatus, not entries: it has no article span and
# is not walked here.
#
# Run from the repository root:
#   mkdir -p logs; nohup bash tools/build_all.sh > logs/build_NAME.log 2>&1 &
set -euo pipefail

# UTF-8 for every Python step's output: the log is a file, which Windows opens
# as cp1252, and a "→" in a progress line (the xref pass prints one) raised
# UnicodeEncodeError and stopped the build after 26 minutes.
export PYTHONIOENCODING=utf-8
# The environment as it stands: a server running from it would stop a sync.
export UV_NO_SYNC=1

START=$(date +%s)
elapsed() { local s=$(( $(date +%s) - START )); printf "%d:%02d" $((s / 60)) $((s % 60)); }

echo "=== DNB build started $(date '+%Y-%m-%d %H:%M:%S')"
uv run python -m wikikit.db.check_connection

# Which words broken over a page close up, and which keep their hyphen.
echo "=== Hyphen table [$(elapsed)]"
uv run python tools/build_hyphen_map.py

echo "=== Clearing built articles (source pages kept) [$(elapsed)]"
uv run python -m wikikit.db.truncate_all --keep-source-pages
# ... and their exported files: the export writes what the book now holds and
# removes nothing, so an entry that has moved left its old file behind, and the
# post-export pass took it up again (six doubled lives, 2026-12-27).
find data/derived/articles -maxdepth 1 -name '*.json' -delete

echo "=== Detecting entries, volumes 1-70 [$(elapsed)]"
for vol in $(seq 1 70); do
  uv run wikikit detect-boundaries "$vol"
done

# Our page -> the number the book prints, and the scan that shows it.
uv run python tools/page_maps.py

echo "=== Assembling + exporting [$(elapsed)]"
uv run wikikit corpus-export

# The export leaves `rendered_html` to this pass (it renders once, after the
# cross-references are resolved), and the viewer shows nothing without it.
echo "=== Post-export: math · contributors · xrefs · render [$(elapsed)]"
uv run python -m wikikit.pipeline.post_export

echo "=== Site pages and the local search [$(elapsed)]"
uv run python tools/alphabet.py
uv run python tools/lives.py
uv run python tools/site_pages.py
uv run python -m wikikit.site.build
# the search engine on this machine, and the key it was started with here
MEILI_INDEX=dnb ARTICLES_DIR=data/derived/articles \
  MEILI_MASTER_KEY="$(uv run python tools/local_search_key.py)" \
  uv run python ../wikikit/src/wikikit/site/index_search.py | tail -1

echo "=== DNB build finished [$(elapsed)] $(date '+%Y-%m-%d %H:%M:%S')"
