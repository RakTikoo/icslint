# Changelog

All notable changes to icslint, newest first. Entries cover the changes
landed since the v0.1.0 release; each one links the pull request that made it.

## Unreleased — changes landed 2026-11-25 to 2026-12-20

- Accept several files and folders in one `icslint check` run, with one tally for the whole run (#4).
- Warning T03 now names a common Windows timezone name, such as `Pacific Standard Time`, when no VTIMEZONE defines it (#5).
- New `--format sarif` output, for tools such as GitHub code scanning (#8).
- README now has a worked CI recipe and a pre-commit example (#10).
- `.ics` fixture bytes are pinned with `.gitattributes`, so Windows checkouts do not rewrite them (#12).
