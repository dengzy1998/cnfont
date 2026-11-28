# Adversarial review — round 7

Scope: fresh seeded fuzzing, Unicode boundaries, public API stability,
performance profiling, and a dependency update audit.

## Checkpoint

Starting suite: **786 passed** using the shared `.venv-tools` pytest.

## Findings fixed and coverage

Windows treats `CONIN$`, `CONOUT$`, `COM¹` and `LPT³` (as well as conventional
device stems) as reserved names, and strips terminal dots/spaces from path
components. cnfont now rejects those reserved stems even when an extension is
appended, plus ambiguous trailing dots/spaces. Added **275** tests for chunked
Unicode filtering, HTML entity/comment handling, CSS token escaping, and
filename boundaries. The full suite passes: **1,061 passed**, a **35.0%**
increase over round 6. All **24** Python function and method argument
signatures match the round-6 tree.

## Dependency review

Installed fontTools **4.69.1** and Brotli **1.2.1** satisfy the declared floors;
pytest 9.2.0 passes and `pip check` is clean. The Brotli floor already includes
the fix for CVE-2026-111497; the affected range ends below 1.2.1
([advisory](https://github.com/advisories/GHSA-9v8h-qqgm-4m35)). The fontTools
floor 4.60.2 includes the fix for GHSA-768j-98cg-p3fv
([advisory](https://github.com/fonttools/fonttools/security/advisories/GHSA-768j-98cg-p3fv));
the older SVG XXE issue was fixed at 4.43.0
([advisory](https://github.com/fonttools/fonttools/security/advisories/GHSA-6673-4983-2vx5)).
No update was needed. Latest PyPI releases were checked on 2026-11-28.

## Performance profile

`tools/round7-benchmark.json` contains warmup plus three timed runs, separate
cProfile summaries and tracemalloc peaks on Python 3.12.3. Results are
descriptive; Python peaks exclude native allocations.

| Workload | Input size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 chars | 1.1989 | 0.001 |
| charset deduplication | 4,000,000 chars | 2.6038 | 0.001 |
| HTML collection | 10,000 files' paragraphs | 0.3009 | 1.303 |
| HTML collection | 20,000 files' paragraphs | 0.6858 | 2.608 |

The profile attributes charset work to category lookup and ordered-set
insertion, and HTML collection mainly to Python's `HTMLParser`. The workload
sizes scale close to linearly in both median time and Python peak memory. No
performance change was indicated.

## Final checks

The offline scanner found no credential-pattern or entropy candidates in the
working tree or locally stored Git objects for this repository. The full suite
was rerun after edits. A wheel built with host setuptools 68.1.2 installed into
an isolated target and passed packaged import and CLI-help smoke checks. The
shared pytest environment has no setuptools; no dependency downloads were
needed. `pip check` passed in `.venv-tools`.

All three projects passed the final suites, offline secret scan, wheel build,
and packaged CLI smoke check before the push retry.
