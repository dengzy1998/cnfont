# Round 15 review — backlog 277, resume #2

## Verified state and findings

Verified round-14 baseline `b214543` and retained all
surviving tests, README edits and evidence. Fresh full-suite execution included
both existing tests and `tests/test_round15.py` before this resume's changes.

No production defect was reproduced. Corrupt fonts either loaded with usable core
tables or raised `CnfontError`; fontTools warnings about invalid tables and
timestamps are expected during mutation testing. Valid synthetic TTF, WOFF and
WOFF2 files were loaded, subset, reloaded and subset again. The README now
clarifies loader ownership and that resubsetting cannot restore missing glyphs.

The earlier README review links targeted a missing file; this report completes
those links. Receipt invocation labels now identify the project venv actually
used. Production source, dependency declarations and public exports are byte
identical to round 14. No dependency installation or update was made.

## Tests and fresh fuzzing

**9,296 → 12,196 tests**, **+2,900 (31.20%)**.
Fresh result: `12196 passed in 253.89s (0:04:13)`. Zero failures, errors or skips. The surviving
round-15 cases count toward this expansion; no duplicate test file was created.

| Independent round-15 coverage | Cases |
| --- | ---: |
| Incremental HTML entities and raw text | 500 |
| Sorted nested source collection | 400 |
| Short-read and exact-EOF bounds | 400 |
| CSS escaping and URL oracle | 400 |
| TTF/WOFF/WOFF2 resubsetting and coverage | 300 |
| Mutated core-font usability or friendly rejection | 500 |
| Compressed container metadata bounds | 400 |

Fresh resume probes: malformed_html_and_unicode_collection: 2,500; mutated_or_truncated_ttf_fonts: 1,800; mutated_or_truncated_woff_fonts: 300; mutated_or_truncated_woff2_fonts: 300.
No unexpected exceptions or invariant failures. Fixed seed base `0x152277`;
font cases use generated local fixtures with byte replacement and truncation.
Unicode cases include supplementary/new CJK, combining marks, emoji, bidi and
joiner controls, private use, noncharacters and Unicode separators. Allowed
resource-limit rejections are distinguished from unexpected exceptions.
Results: [fresh probes](tools/round15-resume-probes.json).
The workspace harness is `.round15-evidence/resume_review.py`.

Run from this repository root with its own installed test environment:

```sh
./.venv/bin/python -m pytest -q
```

No source or test edits followed the green suite, so that run remains the final
code/test verification. See [validation](tools/round15-validation.json) for the
measured summary, baseline, source and test hashes.

## API and local dependency review

The AST comparison against round 14 retained **27
public classes, callables and annotated fields**, including signatures and
defaults. No additions, removals or signature changes. Byte identity of the
production tree additionally covers constants and exports. `pip check` passed
in the project venv. Installed runtime dependency versions satisfy declarations:
fontTools 4.69.1, Brotli 1.2.1, Markdown 3.11.4 and optional OpenCC 0.1.7 where
applicable. Retained the declared dependency floors: no reproduced local conflict
or dependency defect justified an update. Network installs and upstream freshness
checks were outside the local-only scope; this is not a current advisory audit.
Only Python 3.12.3 and installed dependencies were exercised; Python 3.9/minimum
version matrices and isolated package builds were not run. The pip version
difference from round 14 reflects project versus shared venv metadata.
See [audit](tools/round15-audit.json).

## Performance review

Fresh benchmark execution uses warmup, three unprofiled samples, a separate
cProfile run and a separate tracemalloc run. No machine-specific time assertions.
Measurements are not CPU-isolated and Python peaks exclude native allocations.
Reproduce with `./.venv/bin/python tools/benchmark.py`.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 1.8861 | 0.001 |
| charset deduplication | 4,000,000 | 3.0114 | 0.001 |
| HTML collection | 10,000 | 0.3135 | 1.303 |
| HTML collection | 20,000 | 0.6921 | 2.608 |

Unicode categorization/deduplication and standard-library HTML parsing dominate these workloads. Repeated-character collection retains only the unique character set; HTML parsing allocations scale with the collected input. These are text workloads, not a benchmark of a large real CJK font.
See [profiles](tools/round15-benchmark.json).

## README, secret scan and commit gates

Executed 4 shell usage examples and
1 Python example(s) with local generated fixtures and
the project venv. Installation and pytest blocks were excluded from the usage
helper; the complete suite was run separately. Counts, defaults, limits and API
descriptions were checked against source. See [README checks](tools/round15-readme.json).

Final secret-scan scope is every tracked and unignored candidate file plus all
reachable historical Git blobs, using offline credential/key patterns with
redacted locations only. See [scan receipt](tools/round15-secret-scan.json).
Pattern scanning cannot prove absence of every possible secret. Commits require
all three green suites, a clean scan and `git diff --check`. One push attempt
per existing origin follows the local commit. Actual commit hashes and push
outcomes are recorded in the workspace handoff, without repeated egress retries.
No deploys, submissions or network installs.

The surviving separate 1,800-case synthetic TTF probe is retained in
[font probe](tools/round15-font-probe.json). Synthetic mutation does not
establish semantic validation of every OpenType table or real CJK-font cost.
