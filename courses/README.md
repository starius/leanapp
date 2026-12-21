# Courses authored for Lean Offline

These games teach their subjects through small examples and Lean proofs. The
libraries behind them supply implementation and mathematical infrastructure;
learning a library's API is not the course objective.

| Course | Worlds / levels | Scope |
|---|---|---|
| [Game Theory](game-theory.md) | 19 / 83 | Incentives and equilibria, probability, sequential and incomplete-information games, mechanisms, cooperation and finite/infinite-game bridge worlds |
| [Bitcoin Consensus](bitcoin-consensus.md) | 16 / 82 | Bytes through selected transaction, Script, block and chain rules, with explicit interfaces and versioned limits |

The course directories contain original English lessons, reference proofs,
inventory documentation, pinned Lake manifests, notices and a coverage map.
Android and desktop WebAssembly use the same sources and shared catalog.
Translations and covers are maintained by the existing content pipeline.

An entry's `local_source` in `content/games.json` selects a course directory.
Run `nix/update-sources.py --local-games-only` after changing those sources, and
`git add` new or renamed files first: Nix copies only the files git tracks, so
inside a git checkout the source identity covers the tracked files (with their
working-tree contents), and the script warns about files it leaves out. A course
has no `patches`; edit its sources directly. The script records the exact file list and a SHA-256 source identity in `nix/sources.json`
and refreshes the catalog's `commit` field. This is a local source digest rather
than a remote Git commit. Lake build outputs and generated language catalogs are
excluded; the authored `.i18n/config.json` is included. Nix verifies the source
identity before building; the manual builder copies and checks the same inputs.

Keep copied theorem/code notices and licenses with their exact upstream pins.
Use the coverage map to distinguish an exercise's proved statement from omitted
protocol checks, stronger mathematical theorems and empirical claims.
