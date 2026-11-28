# Adversarial review — round 8

Scope: generated Unicode and HTML collection cases, real font output round
trips, CSS URL escaping, API stability, performance, and dependency review.

## Coverage and compatibility

Starting suite: **1,061 passed**. Added **330** tests (31.1% growth); final suite:
**1,391 passed**. Generated code-point windows verify first-seen scalar
deduplication. HTML entity cases compare extraction against their source text.
Synthetic TTF, WOFF and WOFF2 subset outputs are reopened and their cmap,
report, size, CSS filename and staging cleanup are compared.

AST comparisons against round 7 found no public function/method signature or
annotated model field changes (25 functions, 10 fields).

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

## Final checks

The full suite, API comparison, offline credential scan, packaging smoke checks
and final working-tree verification are recorded by the round-8 build session.
Publication status is reported separately and is not implied here.
