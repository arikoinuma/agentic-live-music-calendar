Two before-and-after pairs of real migration files, read once with `git show` on December 21, 2026
(`origin/production` and `origin/main`), stored as plain text (`.py.txt`, so no tool lints or imports them).

`scripts/tests/test_migration_graph.py` (Beta1-T10) compares each pair as syntax trees and expects them equal: the two
edits are docstring and comment edits only (Beta1-F1). The test reads these files, not a git ref, so it needs no
`origin/production` (CI's `Python (apps/api)` job has a shallow checkout) and does not go stale when production catches up.
