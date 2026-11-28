# Adversarial review — round 8

Scope: generated Unicode and HTML collection cases, real font output round
trips, CSS URL escaping, API stability, performance, and dependency review.

## Coverage and compatibility

Starting suite: **1,061 passed**. Added **330** tests (31.1% growth); final suite:
**1,391 passed**. Generated code-point windows verify first-seen scalar
deduplication. HTML entity cases compare extraction against their source text.
Synthetic TTF, WOFF and WOFF2 subset outputs are reopened and their cmap,
report, size, CSS filename and staging cleanup are compared.

Fresh AST comparisons against round 7 found no public function/method signature
or annotated model field changes (15 public functions/methods, 10 fields).

## Dependency review

Installed pytest 9.2.0, fontTools 4.69.1 and Brotli 1.2.1 satisfy declared
requirements; `pip check` is clean. Release and advisory pages were reviewed on
2026-11-28. The fontTools floor remains 4.60.2 and Brotli remains 1.2.1; no
dependency change was indicated.

## Performance

`tools/round8-benchmark.json` records three timings after warmup, separate
cProfile summaries and tracemalloc peaks. Results are descriptive and host
load varies; Python allocation peaks exclude native codec memory.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 chars | 4.5810 | 0.001 |
| charset deduplication | 4,000,000 chars | 4.3118 | 0.001 |
| HTML collection | 10,000 paragraphs | 0.5904 | 1.303 |
| HTML collection | 20,000 paragraphs | 2.1065 | 2.608 |

HTML parsing dominates collection time. Timing spread was high under local
load, while measured Python allocation peaks doubled with the input size. No
performance rewrite was indicated.

## Final checks — resume 3 (2026-11-28 UTC)

Verified the existing round-8 commit and clean working tree before making this
documentation follow-up. A fresh full suite passed: **1,391 passed in
66.92s**, with no failures, errors or skips. The existing round-8 commit contains the
test expansion reported above.

Fresh-lens checks of the generated fuzz cases, Unicode boundaries, public API
contracts and saved performance profiles found no further correctness fix.
Dependency versions still match the audit above; `pip check` passed. The saved
round-8 profiles were inspected rather than rerun; the advisory review above
was not a new online vulnerability scan during this resumption.

Verification used an explicit `--basetemp` on the workspace disk, never the
system `/tmp`. The preferred `~/workspace/xingchi-burn/tmp` is outside this
session's writable sandbox, so the permitted sibling workspace path was used:

```sh
../.venv-tools/bin/python -m pytest -q \
  --basetemp=/home/hatch/workspace/opensource-prebuild/build-notes/round8-resume3-tmp/cnfont
```

The parent directory must exist before pytest starts. Initial fixture setup
errors from a missing parent were corrected before the successful full run.

A fresh wheel built offline using host setuptools 68.1.2 and wheel 0.42.0;
packaged imports and `python -m cnfont --help` passed outside the source tree.
The shared test environment has no setuptools, so the build exposed the host
build packages without downloading dependencies. Offline credential-pattern
and entropy scans cover candidate source files and reachable local Git blobs;
no candidates were found. This is a scoped offline scan, not a guarantee that
all possible secrets or vulnerabilities are detectable.

The shared workspace `build-notes/oss-round8-resume3-summary.json` records
final commit hashes, scan evidence, and exact publication outcomes. Publication
is gated on green suites and a clean final scan; a failed push leaves the local
commits intact and receives no further retry in this resumption.
