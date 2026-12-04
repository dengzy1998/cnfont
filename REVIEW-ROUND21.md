# Round 21 adversarial review

Reviewed 2026-12-04. Scope: Unicode collection, HTML extraction, CSS output,
font-container validation, path handling, project metadata and dependency
declarations. `tests/test_round21.py` adds **13,688** seeded cases, taking the
suite from **45,625 to 59,313** (+30.00%). The samples cover scalar-category
filtering, escaped visible HTML, Unicode-normalized filename forms, bounded
zlib streams and truncated sfnt headers. Fixed seeds make the fuzz samples
repeatable; they do not prove exhaustive parser or codec correctness.

## Findings

- **LOW — The previous setuptools note overstated exposure.** The setuptools
  advisory [GHSA-h35f-9h28-mq5c](https://github.com/advisories/GHSA-h35f-9h28-mq5c)
  fixes Unicode-normalization mismatches in `MANIFEST.in` exclusion rules at
  83.0.0. This project's Python 3.9 build marker permits an older compatible
  setuptools, but `MANIFEST.in` contains only `include` and `recursive-include`
  directives; it has no `exclude`, `global-exclude`, `recursive-exclude` or
  `prune` rule. Evidence: `pyproject.toml` and `MANIFEST.in`. **Resolved in
  documentation:** `BUILD-LOG.md` states the exact scope; Python 3.9 support is
  retained. No affected exclusion path was found.
- **INFO — Dependency resolution is not lock-pinned.** Runtime requirements
  are `fonttools[woff]>=4.60.2` and `brotli>=1.2.1`; no lock, constraints, or
  hash file fixes transitive resolution. This is expected for the distributable
  library, but leaves environment resolution variable. No VCS/direct URL
  dependency or dynamic download was found. No lockfile change was warranted.
- **No production defect reproduced.** The round-21 font-header, zlib and
  Unicode fuzz cases produced the expected results or the documented
  `CnfontError`; no code change was justified.

## Dependency review

The local environment has fontTools 4.69.1 and Brotli 1.2.1. The direct
fontTools floor is above the fixed version for
[CVE-2025-66034](https://osv.dev/vulnerability/CVE-2025-66034); Brotli's floor
matches the fix for [CVE-2026-111497](https://osv.dev/vulnerability/PYSEC-2026-4322).
The setuptools advisory above was reviewed against the actual manifest rules.
These are targeted checks, not a complete continuously refreshed advisory
inventory. `tools/round21-audit.json` records local RECORD and `pip check`
results; local RECORD consistency is not independent provenance verification.

## Fixes applied

No reproducible production defect was found, so round 21 required no runtime fix. Changes are regression cases, README/build instructions, and a documentation correction to the setuptools advisory scope.

## Validation

The added tests passed: **45,625 passed**. The full suite passed **59,313 passed, 0 failed** in 354.12s using
`./.venv/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp/round21-full-rerun"`; the complete output and exit marker are in `tools/round21-full.log`. An offline secret scan of changed worktree files found no matches; checked patterns and
file coverage are recorded in `tools/round21-secret-scan.json`. The scan does
not cover repository history. No dependency was installed.
