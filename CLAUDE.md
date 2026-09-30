# Working in this repo

This is a BOOK repository.  The engine is wikikit, checked out at `../wikikit`;
engine changes are committed THERE, everything else here — say which
repository, every time.  EB1911 is the sister book at `../britannica-edition`,
and its `CLAUDE.md` and `docs/status.md` hold the working history this project
inherits.

- **The engine never asks which book it is building.**  A DNB fact belongs in
  this repository's profile (`src/dnb`) or a hook it names — never a `dnb`
  branch in wikikit.  An engine change is a change to a shared function: gate
  it against EB1911 (a full rebuild that diffs to zero) before building on it.
- **Recognise more; never override.**  Headwords are recognised by the
  engine's title rule, not patched in with `article.title = section_name`
  (tried, and deleted for EB1911 for manufacturing ALGEBRAB).
- **Bash only, never PowerShell.  Never put Python in a heredoc** — write the
  script to a file and run it.
- **The user runs `git commit`.**  Draft the message in the console; never
  commit unless told so in that turn.
- `.env` holds the database password: never print it, and filter settings
  errors, which echo their input.
