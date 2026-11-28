# Adversarial review — round 6

Backlog item 78; 2026-11-28. Scope: fuzz and Unicode edge cases, API stability,
and large-input performance.

## Findings fixed

`unique_characters` treated each item from its iterable as one character.
Passing an iterable of text chunks such as `["中A", "B"]` therefore sent a
multi-character string to Unicode category lookup and raised `TypeError`.
The helper now flattens string chunks in first-seen order, applies the existing
control/surrogate filtering to each character, and rejects non-string items
clearly. Seeded Unicode, malformed-HTML, and chunk-order cases cover the API
boundary.

## Validation and API stability

Round-5 baseline: **597**. Round-6 full suite: **786 passed** (**31.7%**
growth), using the shared `.venv-tools` pytest environment. Public callable
signatures were compared and remain unchanged. The wheel build and packaged
import/CLI help smoke checks passed. The worker-reported secret scan found no
findings.

## Performance evidence

Two successful benchmark batches are recorded in the session log. Each median
is from three unprofiled timings after warmup; cProfile and tracemalloc were run
separately. VM load caused timing variation, so both batches are shown. Python
peaks are tracemalloc results, not total process memory.

| Workload | Input size | Batch A median (s) | Batch B median (s) | Python peak (MiB) |
| --- | ---: | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 2.1845 | 3.6381 | 0.001 |
| charset deduplication | 4,000,000 | 6.7838 | 6.8699 | 0.001 |
| HTML collection | 10,000 | 0.4861 | 0.3839 | 1.303 |
| HTML collection | 20,000 | 0.9179 | 0.5809 | 2.608 |

The captured log reports these medians and peaks but does not include
function-level cProfile summaries; no call-count or hotspot conclusion is
claimed here.
