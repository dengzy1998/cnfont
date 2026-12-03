# Round 17 adversarial review — 2026-12-03, item 326

## Result and scope

**12,196 → 20,697 passed (+69.70%)**, adding 8,501 round-17 cases.
The actual checkout baseline is 12,196, from round 15. The separately validated round-16 proposal (15,856 tests) remains under bisub/round16-handoff and is NOT applied here (item 299). Final coverage also exceeds that reported reference by 30.53%.

Resumed from the prior on-disk work and log. Reused the completed review,
6,000/5,000/5,600 original round-17 tests and prior green suites; resume #3 adds
3,501 cnfont and 3,300 md2gzh cases. No round-16 apply/commit work was repeated.

## Findings and fixes

Fixed font input symlink following: reject an explicit symlink and include O_NOFOLLOW when opening the snapshot where supported. The original loader follows a symlink; the fixed loader rejects it. A deterministic stat/open replacement regression verifies that a swapped symlink is rejected before fontTools parses it. The final-component guard does not protect against replacement of ancestor directories; use trusted parent paths.

All fuzz seeds are deterministic and bounded. Oracles include exact Unicode
payloads, conserved text/timing, first-seen character order, percent-decoded CSS
resource names, domain errors for malformed fonts and independent HTML inspection.
Malformed HTML/Markdown tests check determinism, structure, ownership and byte
budgets. These do not turn md2gzh into a sanitizer for hostile HTML.

## Dependency and supply-chain review

Reviewed dependency declarations, the setuptools build backend, source imports
and dependency entry points. No runtime package download, dynamic user-selected
extension or shell execution was introduced. Runtime floors remain unchanged:
fontTools >=4.60.2, Brotli >=1.2.1, Markdown >=3.8.1; bisub remains dependency-free
with optional OpenCC >=0.1.7. `pip check` passes in each project environment.

All hashed RECORD entries checked for pytest, fontTools, Brotli, Markdown and
OpenCC match installed files, with no missing files or direct-URL installation
metadata. RECORD integrity is relative to local metadata, not independently
verified provenance. Minimum versions and the setuptools build requirement are
unpinned; no reproducible dependency lock or isolated build was verified.
No installs, network advisory lookup, upstream freshness claim or Python/minimum
version matrix. The existing dependency floors were retained within this scope.
Public signatures and annotated fields match HEAD (including bisub's inherited
round-16 source changes). Details: [audit](tools/round17-audit.json).

## Validation and documentation

Full-suite result: `20697 passed in 220.26s (0:03:40)`. Final expanded full-suite run in resume #3, project-local basetemp parent created first.

Command (run from the project root, after creating the basetemp parent):

```sh
.venv/bin/python -m pytest -q --basetemp="$PWD/.round17-tmp/resume3/full"
```

Source/test hashes, counts and evidence provenance are in
[validation](tools/round17-validation.json). Both production fixes have explicit
original-versus-fixed probes; the sibling receipts are `tools/round17-red-probe.json`.
README usage snippets were exercised offline using source-checkout CLI wrappers
and synthetic local fixtures; see [README receipt](tools/round17-readme.json).
The README test count and input-boundary descriptions are updated. Scratch data
is excluded from publication by `.round17-tmp/` in `.gitignore`.

The final [secret scan](tools/round17-secret-scan.json) covers tracked and
unignored candidate files plus every reachable historical Git blob using the
inherited credential patterns. A clean pattern scan cannot prove no secrets
exist. No commit or public push: bisub's green working tree still depends on
separately gated round-16 changes. Item 299 and its handoff remain untouched.
