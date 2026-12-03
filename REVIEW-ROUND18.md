# Round 18 adversarial review — 2026-12-03, item 338

## Findings and scope

No new production defect reproduced; no production code changed in this round.
Reviewed descriptor-anchored traversal, decoded/source byte accounting, font snapshots, compressed directory arithmetic, CSS/resource escaping, font lifetime and two-file rollback. Added failures at preparation and each publication step, beyond the prior second-replacement checks. No additional production defect reproduced. The round-17 symlink guard is unchanged; the separately gated round-16 proposal remains unapplied.

Reviewed implementation boundaries: `src/cnfont/charset.py:102; src/cnfont/subsetter.py:212; src/cnfont/subsetter.py:279`. These are reviewed locations,
not claims of new fixes. Regression cases live in `tests/test_round18.py`.

Read round-17 review, BUILD-LOG and README in full, inspected Git status/diffs and
source, and independently re-ran the actual working-tree baseline. The initial
HEAD/status and SHA-256 hashes are in `tools/round18-initial-state.json`.
Round-16 handoff files were not edited. Validation concerns the current checkout,
which includes uncommitted prerequisites, rather than a clean HEAD checkout.

## Added coverage

| Contract | Added cases |
| --- | ---: |
| Aggregate decoded-byte budgets before HTML stripping | 1,500 |
| Ignored directory entries and exact traversal depth budgets | 1,200 |
| Preparation/first/second publication failures | 1,200 |
| Missing-glyph failure closes fonts and retains prior outputs | 1,500 |
| Repeated CLI sources and real TTF/WOFF/WOFF2 reopening | 900 |

All 6,300 added cases use bounded deterministic inputs. Expected outcomes
include exact payloads, externally observable file contents/permissions/inodes,
reopened font cmap coverage, exit statuses and independently parsed HTML.
Unlike round 17's predominantly isolated fuzz probes, these exercise compositions,
resource rejection and fault propagation through real entry points.

The first test draft incorrectly reopened files after removing read permissions.
The fault probes were corrected to assert retained modes before restoring read
access for content inspection; targeted reproductions pass. This was a test
oracle error, not a production fix. `.round18-tmp/new-draft.log` records that obsolete
diagnostic draft and is not validation evidence for the final source.

## Validation

Baseline: **20,697 passed**; exact independent run is in
`tools/round18-baseline.log`. Final full-suite result: **26997 passed in 520.99s (0:08:40)** (+30.44%; 6,300 added).

From the project root, after creating the basetemp parent:

```sh
mkdir -p .round18-tmp
.venv/bin/python -m pytest -q --basetemp="$PWD/.round18-tmp/full" > tools/round18-full.log 2>&1
```

Final run logs, source/test hashes and verification details are recorded in
`tools/round18-validation.json`. Temporary test data stays in `.round18-tmp/`.

## API and dependency review

`tools/round18-audit.json` records unchanged public signatures/annotated fields
relative to HEAD, satisfied installed runtime requirements, a successful
`pip check`, and matching hashes for every installed hashed RECORD entry examined.
Production source hashes also match the initial working-tree snapshot.

No dependency declarations or runtime loading paths changed. Requirements and
setuptools build floors remain unpinned. Installed RECORD checks are relative to
local metadata; no independent provenance, live advisory freshness, minimum-version
matrix, dependency installation, lockfile or isolated build was verified.

## Fresh large-input profiles

`tools/round18-benchmark.json` includes three unprofiled timing samples, their
median, a separate cProfile run and a separate tracemalloc peak for each workload.
Timing reflects shared-host load and is descriptive; there are no speed assertions.
Peak figures cover Python allocations, excluding native codec memory. cnfont's
benchmark covers collection; real font round trips run in the new CLI tests.

| Workload | Input size | Median seconds | Python peak bytes |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 1.805 | 796 |
| charset deduplication | 4,000,000 | 5.995 | 796 |
| HTML collection | 10,000 | 0.291 | 1,366,632 |
| HTML collection | 20,000 | 0.776 | 2,734,416 |

## Documentation and publication

README testing counts and BUILD-LOG are updated from successful final logs.
Offline README usage checks use synthetic assets and source-checkout CLI wrappers;
no installation or external service is involved. The final candidate-file and
reachable-history credential scan uses inherited redacted patterns. Pattern
scanning cannot prove the absence of every secret.

Commit scope: the current reviewed tree, including the inherited round-17
symlink guard/tests and round-18 coverage. The round-16 sibling proposal is excluded.
Actual commit/push outcomes are recorded in `../ROUND18-COMPLETION.md`. Nothing deployed or submitted.
