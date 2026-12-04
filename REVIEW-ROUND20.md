# Round 20 fresh-lens review — 2026-12-04

## Findings and regression expansion

No new production defect reproduced in this review. Production behavior was
retained; no speculative fix was added. The review covered full-range Unicode scalar/chunk invariance, HTML entities and malformed markup, bounded zlib validation, portable filename rejection, CSS URL round trips and corrupted sfnt directories.

`tests/test_round20.py` adds **10,529** independently parameterized contract
cases: 2,100 Unicode; 2,100 HTML; 2,100 zlib; 2,100 filenames; 2,029 CSS; 100 malformed sfnt. The total grows from **35,096 to 45,625**
(**+30.0006%**). Cases use fixed seeds and varied assertions about
results, payload preservation, timing, ownership or error boundaries; passing
these samples does not establish exhaustive Unicode or parser correctness.

A separate exploratory corpus of 20,000 seeded malformed inputs was exercised
against bisub's three container readers and cnfont/md2gzh HTML readers with no
unexpected exceptions. Inherited tests remain present.

Resume verification also exercised a distinct seed (`3582002`) with 4,096
additional inputs per project: supplementary Unicode subtitle round trips,
mutated sfnt/WOFF/WOFF2 headers, or malformed Markdown/HTML and parser controls.
The scripts and results are `tools/round20_fuzz_extra.py` and
`tools/round20-fuzz-extra.json`; no unexpected exception was reproduced.

## Dependency and supply-chain review

Runtime/build declarations, package loading, parser resource boundaries and output
paths were reviewed. No dependency installation, new remote download, VCS/direct
URL dependency, shell execution or dynamic extension was introduced. The existing
setuptools Python-version floors and runtime floors are retained. Installed
runtime/test package RECORD hashes and `pip check` were checked afresh; the audit
is in `tools/round20-audit.json`. RECORD checks establish consistency with local
metadata, not independent package provenance.

The official OSV pages were checked on 2026-12-04 for
[setuptools normalization](https://osv.dev/vulnerability/GHSA-h35f-9h28-mq5c),
[fontTools](https://osv.dev/vulnerability/CVE-2025-66034),
[Brotli](https://osv.dev/vulnerability/PYSEC-2026-4322) and
[Markdown](https://osv.dev/vulnerability/CVE-2025-69534).
The previously documented Python 3.9/macOS setuptools normalization exposure
remains: its Python-3.9-compatible build floor does not include that fix. The
reviewed fontTools, Brotli and Markdown floors already include the cited fixes.
This is a targeted advisory review, not a complete live vulnerability inventory:
a direct OSV query-batch request was blocked with `Operation not permitted`.
The web retrieval and blocked query receipts are in `tools/round20-advisory-web.json`
and `tools/round20-osv.json`. No isolated build, minimum-version/Python-version
matrix, signed wheel verification or dependency lock/hash pinning was performed.

## Validation

A complete foreground pytest run uses the project's own venv, with temporary
files inside the repository:

```sh
PYTHONPATH=src .venv/bin/python tools/round20_fuzz.py
.venv/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp/round20-full"
.venv/bin/python tools/round20_checks.py audit > tools/round20-audit.json
.venv/bin/python tools/round20_checks.py scan > tools/round20-secret-scan.json
git diff --check
```

Exact suite summaries, exit codes, command arguments and source/test hashes are
recorded in `tools/round20-validation.json`; the full output is in
`tools/round20-full.log`. The candidate/reachable-history secret scanner reports
rule names and locations only; a clean pattern scan does not prove absence of
all possible secrets. Publication status is recorded in the workspace
`HANDOFF-round20.md`; local commits do not establish remote publication.

## Verified result

Full working-tree suite: **45625 passed in 583.48s (0:09:43)**, exit status 0.
