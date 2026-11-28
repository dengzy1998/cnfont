# Adversarial review — round 10 (backlog 141)

Reviewed 2026-11-28 UTC. Fuzzing round 7, Unicode edge cases round 6,
API stability round 6, performance profiling round 6, dependency audit round 5.

## Findings and review chains

The round-9 suite covers arbitrary mutations and codec limits, but its mutator did not systematically test sfnt directory offsets/checksums and compressed payload truncation against the real TTF/WOFF/WOFF2/CFF paths. No production defect reproduced: malformed table records are rejected through the friendly CnfontError boundary; valid mutations remain parseable and emitted cmap/report accounting agrees. Bounded zlib/Brotli validators reject declared-size mismatches and truncation.

The first 600-case pass was reviewed for oracle independence and end-to-end scope. Mutated fonts use seeded byte/table edits and accept only a clean CnfontError or a reopened subset whose cmap, glyph count, requested text, and output size agree. Compression expectations come from the real zlib/Brotli encoders. Resume #2 independently reran the entire suite: **2,441 passed in 60.69s**. Fresh candidate and reachable-history secret scans were clean; the committed test and profiling work was retained.

## Tests and reproduction

Baseline: **1,841 passed**. Added **600** collected cases
(**32.59%** growth). Final full suite: **2,441 passed in
55.89s**, with no failures, errors or skips.

600 added cases: 160 mutated sfnt truncation/table-offset/byte probes, 120 HTML numeric-reference and Unicode checks, 120 short-read bounded-reader cases, 100 real zlib/Brotli exact-size/false-size/truncation checks, 80 CFF output round trips over TTF/WOFF/WOFF2, and 20 decoded aggregate-budget boundaries before HTML stripping.

From the project root, using the shared tools environment:

```sh
mkdir -p "$PWD/.pytest-tmp-round10"
../.venv-tools/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp-round10/full"
```

The parent directory must exist before pytest creates its basetemp. All test
scratch data and packaging scratch files stay inside this project. Logs,
including any earlier red/infrastructure runs, remain in workspace `build-notes`.

## API stability and dependency audit

An AST comparison against `b65b368` confirms
**25 unchanged public function/method signatures and annotated fields**,
including argument defaults and return annotations. Public imports and module
CLI help were also checked from a freshly built offline wheel outside the source
tree. No public signature or required dependency was changed.

Installed fontTools 4.69.1, Brotli 1.2.1, Markdown 3.11.4, OpenCC 0.1.7 and
pytest 9.2.0 were inventoried; `pip check` passed. Declared floors and the prior
local advisory evidence were reviewed. Fresh official PyPI release/vulnerability
and GitHub upstream-advisory API requests were attempted but denied by the
sandbox (`Operation not permitted`). No dependency update was justified by local
evidence. **Current upstream releases and advisories could not be refreshed.**
This is a local compatibility audit, not a successful online vulnerability scan.

## Performance profiling

Fresh measurements: [tools/round10-benchmark.json](tools/round10-benchmark.json).
Every workload has a warmup, three unprofiled timings, a separate cProfile run
and a separate tracemalloc run. Python allocation peaks exclude native memory;
shared-host timings are descriptive and carry no wall-time pass threshold.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 1.7265 | 0.001 |
| charset deduplication | 4,000,000 | 1.7902 | 0.001 |
| HTML collection | 10,000 | 0.2925 | 1.303 |
| HTML collection | 20,000 | 0.6703 | 2.608 |

The unique-character map remains bounded by distinct characters, while HTML parsing and decoded-content assembly dominate allocation. Existing two-million/four-million character and ten-/twenty-thousand HTML profiles show the expected scaling pattern; timing is noisy and does not warrant a rewrite.

## Publication gates and evidence

`git diff --check`, offline wheel creation/import/CLI checks, and the full suite
passed. Before publication, scan candidate files and all reachable Git blobs
with the reviewed credential-pattern and entropy rules, then scan the final
commit. Only the existing `https://github.com/dengzy1998/cnfont.git` origin on
`main` is eligible. No repository visibility change is requested.

One ordinary push is attempted after the green suite and clean secret scan.
An unreachable egress proxy leaves commits local without retry or force push.
The actual result and final commit are recorded in workspace
`build-notes/cnfont-round10-push.json` and `oss-round10-summary.json`.
