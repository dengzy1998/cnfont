# Adversarial review — round 9 (item 126)

Reviewed 2026-11-28 UTC. This advances fuzzing to round 6, Unicode edge-case
review to round 5, API-stability review to round 5, performance profiling to
round 5, and dependency-update auditing to round 4.

## Findings

No new production defect was reproduced. Existing byte limits, Unicode scalar
filtering, generated CSS escaping, font codecs and two-file rollback behaved
as documented. Production code is unchanged.

## Test expansion

Starting suite: **1,391 passed**. Added **450** collected tests
(**32.35%** growth). Final full suite: **1,841 passed in
82.28s**, with no failures, errors or skips.

450 deterministic cases compare chunked scalar collection with a Unicode
category oracle, check sorted disk collection with entities/BOM/ignored files,
reopen TTF/WOFF/WOFF2 outputs and compare exact cmap/report accounting, exercise
UTF-8/GB18030 byte boundaries, and inject stylesheet publication failures to
verify restoration of existing font/CSS pairs and staging cleanup.

All pytest runs explicitly used an absolute workspace-local basetemp inside
this project; the read-only xingchi-burn temporary mount and the system default
were never used. Reproduce from the project root:

```sh
../.venv-tools/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp-round9/full"
```

## API stability

AST comparisons against the round-8 commit found **25 unchanged public
function/method signatures and annotated fields**, including defaults and
return annotations. No required dependency or public signature was changed.
The shared workspace evidence is `build-notes/oss-round9-api-dependency-audit.json`.

## Dependency-update audit

Installed fontTools 4.69.1, Brotli 1.2.1, Markdown 3.11.4, OpenCC 0.1.7 and
pytest 9.2.0 remain compatible with the declared floors. `pip check` passed.
Existing minimum-version decisions and prior advisory findings were inspected.
Fresh official PyPI release/vulnerability and GitHub upstream-advisory API
requests were attempted but blocked by the sandbox (`Operation not permitted`).
No update was justified by available local evidence. **Current release and
advisory status could not be independently refreshed**; this is not a new
successful online vulnerability audit.

## Performance profiling

Fresh results are recorded in [tools/round9-benchmark.json](tools/round9-benchmark.json).
Each workload has a warmup, three unprofiled timings, a separate cProfile
summary and a separate tracemalloc run. Python peaks exclude native memory.
Timing varies with shared host load; no wall-time assertions are imposed.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 1.6130 | 0.001 |
| charset deduplication | 4,000,000 | 3.4714 | 0.001 |
| HTML collection | 10,000 | 0.6406 | 1.303 |
| HTML collection | 20,000 | 0.7339 | 2.608 |

Deduplication keeps a tiny unique-character map while HTML collection allocation peaks roughly double with file size. The current evidence does not justify a performance rewrite.

## Packaging and publication gates

Fresh offline wheels and out-of-source packaged imports/module CLI help were
checked. Offline credential-pattern and entropy scanning covers candidate files
and all reachable local Git blobs, including commits waiting for publication.
A clean scoped scan is required alongside all three green suites before a push.

Only the exact existing `dengzy1998/cnfont` origin on main is eligible. These
are the already-public repositories identified by the task; the sandbox also
blocked independent GitHub visibility refresh. No repository creation or
visibility change is part of this review. One push attempt per project is
reserved and recorded before execution; failure leaves commits local with no
retry. Exact output and final hashes are retained in the shared workspace's
`build-notes/oss-round9-summary.json` and per-project push records.
