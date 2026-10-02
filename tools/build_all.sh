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
#   nohup bash tools/build_all.sh > build_NAME.log 2>&1 &
set -euo pipefail

# UTF-8 for every Python step's output: the log is a file, which Windows opens
# as cp1252, and a "→" in a progress line (the xref pass prints one) raised
# UnicodeEncodeError and stopped the build after 26 minutes.
export PYTHONIOENCODING=utf-8

START=$(date +%s)
elapsed() { local s=$(( $(date +%s) - START )); printf "%d:%02d" $((s / 60)) $((s % 60)); }

echo "=== DNB build started $(date '+%Y-%m-%d %H:%M:%S')"
uv run python -m wikikit.db.check_connection

echo "=== Clearing built articles (source pages kept) [$(elapsed)]"
uv run python -m wikikit.db.truncate_all --keep-source-pages

echo "=== Detecting entries, volumes 1-70 [$(elapsed)]"
for vol in $(seq 1 70); do
  uv run wikikit detect-boundaries "$vol"
done

echo "=== Assembling + exporting [$(elapsed)]"
uv run wikikit corpus-export

# The export leaves `rendered_html` to this pass (it renders once, after the
# cross-references are resolved), and the viewer shows nothing without it.
echo "=== Post-export: math · contributors · xrefs · render [$(elapsed)]"
uv run python -m wikikit.pipeline.post_export

echo "=== DNB build finished [$(elapsed)] $(date '+%Y-%m-%d %H:%M:%S')"
