# Round 19 fresh-lens review — 2026-12-03

## Findings

Seeded malformed font headers, HTML fragments, mixed Unicode text, unusual
filenames, entity references, and directory ordering produced no new
production defect. The new tests also exercise the public font loader's
error boundary, category-based filtering, CSS escaping, and supplementary
ideographs. `tests/test_round19.py` adds 8,099 deterministic cases.

## Dependency review

The build backend floor previously allowed setuptools releases with known
security issues. It now requires `setuptools>=84.1.0` on Python 3.10+ and
`setuptools>=82.0.1` on Python 3.9. This preserves the package's Python 3.9
support while taking the newest setuptools release compatible with it.
Setuptools 83.0+ requires Python 3.10; therefore Python 3.9 builds on macOS
remain subject to the upstream sdist Unicode-normalization issue
[GHSA-h35f-9h28-mq5c](https://github.com/pypa/setuptools/security/advisories/GHSA-h35f-9h28-mq5c).

The Python 3.10+ floor includes the fixes for setuptools
[CVE-2025-47273](https://osv.dev/vulnerability/CVE-2025-47273),
[CVE-2026-59890](https://osv.dev/vulnerability/CVE-2026-59890), and
[GHSA-xmj3-9gf7-h52w](https://github.com/pypa/setuptools/security/advisories/GHSA-xmj3-9gf7-h52w).
The declared runtime floors also include the known fixes for fontTools
[CVE-2025-66034](https://osv.dev/vulnerability/CVE-2025-66034) (4.60.2) and
Brotli [CVE-2026-111497](https://osv.dev/vulnerability/PYSEC-2026-4322)
(1.2.1). The installed test environment uses fontTools 4.69.1 and Brotli
1.2.1. The repository has no lockfile or artifact hashes; advisory queries
are time-bound and do not establish package provenance. No isolated build or
minimum-version matrix was run.

## Validation

The round-18 baseline was 26,997 passing cases. The full suite passed
**35,096 cases** after adding 8,099 cases (+30.00%).

```sh
mkdir -p .pytest-tmp/round19
./.venv/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp/round19/full"
```

The basetemp stays inside this project. pip check, README usage checks, and
the candidate/history secret scan are recorded with the round-19 validation
log. The scan is pattern-based and cannot establish that all possible secrets
are absent.
