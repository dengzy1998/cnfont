# Adversarial review — round 11 (backlog 150)

Reviewed 2026-11-28 UTC, resume #2. Fuzzing round 8, Unicode edge cases
round 7, API stability round 7, performance profiling round 7, dependency
updates audit round 6. Work and scratch writes were performed inside this project.

## Findings and review chains

The inherited session left a small family-name validation change. Fresh review
confirmed non-string CSS family overrides previously leaked AttributeError;
isolated surrogate strings reached expensive subsetting before a late encoding
failure. Keep the focused preflight validation: require a nonempty string
encodable as UTF-8 before constructing the subset worker or creating output.
The existing CnfontError boundary and valid family strings remain compatible.

A test-only plugin replayed the round-10 implementation without editing the
production source: all **80** new preflight/output-preservation regressions
failed against that implementation. The tests use 32 isolated surrogate strings
and eight invalid non-string values, with and without existing output files.
A worker trap proves invalid metadata cannot reach subsetting. Existing font and
CSS bytes, input bytes and directory contents are checked after each rejection.

The original 748 saved cases passed independently. Their HTML oracle now checks
exact decoded text rather than character inclusion alone. Another 72 real-font
round trips verify valid Unicode family names, exact cmap/report accounting,
percent-decoded CSS URLs and TTF/WOFF/WOFF2 compatibility. Codecs, source
traversal, bounds and rollback were inspected and retained; no additional
production defect was reproduced. README validation/error semantics were polished.

The first expanded full run exposed a test-only import/local-variable shadowing
error in the strengthened HTML oracle (180 failures, 3,161 passes). The oracle
now imports unescape directly; all 180 focused cases passed before the final
complete rerun. The failed log is preserved as oracle-import-error.log.

## Tests and reproduction

Round-10 baseline: **2,441 passed**. Final full suite: **3,341 passed in
79.92s**; **900 added (+36.87%)**, no failures,
errors or skips. The 900 new cases comprise the 748 saved Unicode/HTML/CSS/report/API/error
cases, 80 preflight and output-preservation regressions, and 72 real-font
TTF/WOFF/WOFF2 Unicode-family round trips. Inputs include combining marks,
emoji, supplementary characters, controls and isolated surrogates.

```sh
mkdir -p "$PWD/.pytest-tmp-round11"
../.venv-tools/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp-round11/final"
```

The parent directory must exist. Full and focused logs, including reproduced
failures, are retained under the ignored project-local `.pytest-tmp-round11/`.
`tools/round11-validation.json` records counts and gates; tests use deterministic
seeds and structural/independent oracles rather than wall-time assertions.

## API stability and dependency audit

AST comparison against `2fafaad` confirmed
**25 unchanged public signatures and annotated fields**,
including defaults and return annotations. Existing public exports, fresh
wheel imports outside the source tree and CLI help passed. No required
dependency or public signature was changed. See `tools/round11-audit.json`
and `tools/round11-package.json`.

The installed shared environment has fontTools 4.69.1,
Brotli 1.2.1, Markdown 3.11.4,
OpenCC 0.1.7 and pytest 9.2.0.
`pip check` passed. Declared requirements/floors and the earlier local advisory
evidence were reviewed; no update was justified by available local evidence.
Fresh official PyPI release/vulnerability and GitHub advisory requests were
attempted and blocked (`Operation not permitted`). **Current upstream release
and advisory status remains unverified.** This is a local compatibility audit,
not a completed online vulnerability audit.

## Performance profiling

Fresh evidence: `tools/round11-benchmark.json`. Each workload has one warmup,
three unprofiled samples, a separate cProfile run and a separate tracemalloc run.
Python peaks exclude native allocations. Shared-host timings are descriptive.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 1.3041 | 0.001 |
| charset deduplication | 4,000,000 | 3.0915 | 0.001 |
| HTML collection | 10,000 | 0.3811 | 1.303 |
| HTML collection | 20,000 | 0.5250 | 2.608 |
| synthetic font WOFF2 subset | 100 | 0.0271 | 0.715 |
| synthetic font WOFF2 subset | 1,000 | 0.2878 | 2.762 |

Charset deduplication and HTML collection are measured at two sizes. Two
additional profiles exercise actual WOFF2 subsetting of a self-generated
1,200-character/1,201-glyph TrueType font at 100 and 1,000 requested characters;
all requested glyphs are present. This adds core font work to the earlier
collection-only profile set. The tiny synthetic font is a reproducible local
workload, not a representative production CJK font. Profiles show expected
bounded allocations; no timing threshold or speculative optimization was added.

## Publication gates

The final full suite, offline wheel build/import/CLI smoke tests, `pip check`,
API comparison and `git diff --check` passed. Candidate files and all reachable
Git blobs are scanned with the existing reviewed credential-pattern and entropy
rules before committing, then scanned again after the commit. Gate/push evidence
is stored in `.pytest-tmp-round11/secret-scan-*.json` and
`.pytest-tmp-round11/result.json` (local ignored files).

Only the existing `https://github.com/dengzy1998/cnfont.git` origin on `main`
is eligible, using the user's already-public repository authorization. Live
visibility lookup was attempted but blocked. No repository creation or visibility
change occurs. A normal push is attempted only after every local gate passes;
network failure leaves the verified commit local. No force push or proxy bypass.
