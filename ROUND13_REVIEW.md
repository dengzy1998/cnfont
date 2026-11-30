# Adversarial review — round 13

Reviewed 2026-11-30 from the round-12 checkout. The fresh pass concentrated on
Unicode category filtering, deterministic recursive collection, compressed
font stream boundaries and public API compatibility.

## Findings

No new production defect was reproduced. The generated probes independently
check first-seen Unicode behavior, sorted directory traversal with UTF-8 and
GB18030 inputs, and exact codec expansion lengths across truncated and
misreported zlib/Brotli streams.

## Tests and compatibility

Round-12 baseline: **4,884 passed**. Round 13 adds **1,900 cases**; final suite
passed: **6,784 tests (+38.90%)**, with no failures, errors or skips.

```sh
mkdir -p "$PWD/.pytest-tmp-round13/full"
.venv/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp-round13/full"
```

The AST compatibility check against `a696162` found all **25** public
signatures and annotated fields unchanged. `pip check` passed in the project
venv. Installed fontTools and Brotli versions match the observed current PyPI
releases and meet the fixed-version boundaries in the reviewed advisories.
Evidence and the direct PyPI API network limitation are recorded in
[tools/round13-audit.json](tools/round13-audit.json).

## Performance and local gates

Fresh profiles and descriptive timings are saved in
[tools/round13-benchmark.json](tools/round13-benchmark.json). Timings have no
machine-specific pass threshold; Python peaks exclude native allocations.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 2.6015 | 0.001 |
| charset deduplication | 4,000,000 | 4.7150 | 0.001 |
| HTML collection | 10,000 | 0.2830 | 1.303 |
| HTML collection | 20,000 | 0.7905 | 2.608 |

Full suite, `git diff --check`, and offline secret scans of candidates and
reachable history passed. No push, publication, deployment or submission was
performed.
