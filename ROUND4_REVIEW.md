# Adversarial review — round 4

Scope: public API and CLI contracts, dependency/API compatibility, large inputs,
and README accuracy. Existing partial round-4 tests and README edits were reused.

## Findings fixed

Font-face indices now reject nonintegers and booleans with CnfontError. Original-byte reporting now uses the loaded snapshot, so replacing/deleting the source after loading cannot corrupt the report or abort a successful subset.

Output stems now reject DEL and C1 controls too, matching the README promise
that Unicode control characters cannot occur in output names.

The fontTools dependency floor was raised from 4.40 to 4.60.2 to exclude
known vulnerable dependency releases; see the advisory audit below.

## Tests

Round-3 baseline: **319**. Final full suite: **449 passed**
(**40.8% growth**), with no skips or expected failures.
Run `../.venv-tools/bin/python -m pytest -q` from the repository, or install
`.[test]` (and `.[zhconv]` for bisub) and run `python -m pytest -q`.
Existing boundary matrices were retained; new regression and integration cases
exercise the corrected API behavior and generated output.

## Dependency audit

Test environment: Python 3.12, pytest 9.2.0, fontTools 4.69.1, Brotli 1.2.1,
Python-Markdown 3.11.4, and opencc-python-reimplemented 0.1.7. bisub has no
required runtime dependencies. PyPI release pages accessed through connected web
search confirmed these installed runtime versions as current on the review date.
Direct shell PyPI requests and package downloads were blocked, so minimum-version
installation tests and an automated online advisory scan were not performed.

The audit found cnfont's old `fonttools[woff]>=4.40` range admitted releases
with the OT-SVG subsetting XXE issue
([CVE-2023-45139](https://github.com/fonttools/fonttools/security/advisories/GHSA-6673-4983-2vx5),
fixed in 4.43.0). cnfont now requires `fonttools[woff]>=4.60.2`, also excluding
the separate varLib arbitrary-write issue
([CVE-2025-66034](https://github.com/fonttools/fonttools/security/advisories/GHSA-768j-98cg-p3fv)).
cnfont does not invoke varLib or process designspace files. The
[4.60.2 release](https://pypi.org/project/fonttools/4.60.2/) still supports Python
3.9, preserving the project's declared Python floor. Brotli remains >=1.2.1 for
the bounded streaming API; this also excludes the <=1.2.0 range in
[CVE-2026-111497](https://nvd.nist.gov/vuln/detail/CVE-2026-111497).

bisub and md2gzh dependency declarations are unchanged. Their optional OpenCC and
Python-Markdown extension/preprocessor APIs passed the current-version suite.
This targeted release/advisory review does not claim exhaustive vulnerability
coverage. Library dependencies remain minimum-version ranges.

Release references: [fontTools](https://pypi.org/project/fonttools/),
[Brotli](https://pypi.org/project/brotli/),
[Python-Markdown](https://pypi.org/project/Markdown/),
[OpenCC reimplementation](https://pypi.org/project/opencc-python-reimplemented/).

## Performance

Profiled with `cProfile` and `time.perf_counter` on Python 3.12:

| Workload | Time | Result |
| --- | ---: | --- |
| Deduplicate 2 million characters | 0.987 s | 8 unique characters |
| Deduplicate 4 million characters | 3.018 s | 8 unique characters |
| Collect 10,000 HTML paragraphs (240,000 UTF-8 bytes) | 5.371 s | 7 unique characters |

The charset input repeated `中文字体ABC😀`; HTML repeated `<p>中文 &amp; ABC</p>`.
Deduplication spent its time in `dict.fromkeys`; Unicode-category filtering ran
only on the unique set. HTML collection spent 5.21 s in the standard-library
HTML parser. The full suite also subsets real synthetic TTF/WOFF/WOFF2 inputs;
these collection measurements do not predict native font compression costs.

Times include profiler overhead and concurrent local CPU load; they are single
samples, not portable benchmarks or performance guarantees.

## Secret scan and publication

Publication requires the entire suite to pass and the offline credential-pattern
and entropy scan of candidate files and all reachable historical Git blobs to
return no findings. The scanner does not validate credentials online. Entropy matches for the two
public GitHub advisory URL paths above were reviewed and allowed by exact SHA-256;
the existing exact exception for the README ASCII alphabet was retained. Publication
status is reported by the session separately; this document does not imply that
GitHub accepted a push.
