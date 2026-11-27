# Adversarial review — round 5

Backlog item 54; 2026-11-27. Scope: large-input performance, API stability,
README accuracy and dependency updates.

## Findings fixed

fontTools ignores `fontNumber` on single-face inputs. Consequently
`load_font(..., font_index=1)` and the CLI could silently subset the wrong
(single) face instead of rejecting a nonexistent selection. Noncollection
TTF/OTF/WOFF/WOFF2 input now requires index zero. TTC selection is unchanged.
This deliberately tightens invalid-input behavior; callers that passed unused
nonzero indices must pass zero. The old forwarding mock now uses a real TTC
face. Real TTF/WOFF/WOFF2 round trips check character accounting, glyph closure,
file sizes, iterator inputs, Unicode controls, surrogates and missing glyphs.

Bounded reads formerly passed the full 16 MiB text / 128 MiB font budget to
`read()`, reserving that much Python memory even for small files. Reads now use
64 KiB chunks up to EOF or limit+1 bytes, preserving oversize detection and
snapshot semantics. Tests cover chunk boundaries, short reads, and peak Python
allocations for small real files/fonts.

## Validation and API stability

Round-4 baseline: **449**. Final full suite: **597 passed**
(**33.0% growth**), no skips or expected failures.
Run `../.venv-tools/bin/python -m pytest -q` in this workspace, or install
`.[test]` (also `.[zhconv]` for bisub) and run `python -m pytest -q`.
New defect cases were verified failing against the round-4 implementation:
18 failures before the fix.

Public top-level function argument signatures match round 4 by AST comparison.
Existing tests continue to exercise CLI exit codes and output contracts.
A wheel built from an isolated source copy passes CLI `--help` and a packaged
API smoke check outside the source tree; cnfont's smoke check includes bundled
preset data and real Noto CJK WOFF2 generation. README examples/options were
compared with the CLI and API; test counts and changed edge behavior now match.

## Dependency update audit

The saved round-5 review checked these primary release pages on 2026-11-27
before this session resumed:
[fontTools](https://pypi.org/project/fonttools/),
[Brotli](https://pypi.org/project/brotli/),
[Python-Markdown](https://pypi.org/project/Markdown/), and
[OpenCC reimplementation](https://pypi.org/project/opencc-python-reimplemented/).
Installed versions still match those recorded release files: fontTools 4.69.1,
Brotli 1.2.1, Markdown 3.11.4 and OpenCC 0.1.7. No runtime update was needed.
`pip check` passes in the Python 3.12 / pytest 9.2.0 test environment.

The saved review also checked maintainer advisory lists for
[fontTools](https://github.com/fonttools/fonttools/security/advisories),
[Markdown](https://github.com/Python-Markdown/markdown/security/advisories),
[Brotli](https://github.com/google/brotli/security/advisories) and
[OpenCC](https://github.com/yichen0831/opencc-python/security/advisories).
The fontTools list still contains the two issues discussed in round 4; the
existing >=4.60.2 floor excludes their affected releases. The other lists expose
no published advisories. Absence from those lists is not exhaustive advisory
coverage. Existing runtime ranges remain unchanged.

Current fontTools and Markdown require Python >=3.11; pip on the advertised
Python 3.9/3.10 floor must select older compatible versions from the declared
ranges. Only Python 3.12 was executable here. Minimum-version and multi-Python
installation testing remain unverified. Network package downloads and a full
online resolver/advisory scan were unavailable. Unbounded build/test ranges and
lack of a hash-locked release environment remain reproducibility limitations;
this review does not certify every historical version allowed by the manifests.
Wheel builds used the locally available system setuptools 68.1.2, without
network access or changing dependency floors.

## Performance evidence

Saved round-5 results on Python 3.12.3 are retained in
[tools/round5-benchmark.json](tools/round5-benchmark.json). The script warms up,
then times three unprofiled runs and reports their median. cProfile and
tracemalloc each run separately; inputs are constructed before measurement.
Python peaks exclude native codecs and are not total process memory. Concurrent
VM load affects timings; these are descriptive samples, not performance gates.

| Workload | Input size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 2,000,000 | 0.1119 | 0.001 |
| charset deduplication | 4,000,000 | 0.3326 | 0.001 |
| HTML collection | 10,000 | 0.1848 | 1.303 |
| HTML collection | 20,000 | 0.3700 | 2.608 |
| real font WOFF2 subset | 100 | 0.9100 | 64.721 |
| real font WOFF2 subset | 1,000 | 9.1728 | 71.164 |

Deduplication uses a repeated eight-character Unicode string (sizes are input
characters). HTML collection uses 10,000/20,000 repeated paragraphs. Its parser
calls grow from roughly 420k to 840k. Character deduplication spends most of its
time in `dict.fromkeys`; HTML parsing dominates collection.

The real local CJK TTC benchmark requests 100/1,000 consecutive ideographs and
writes WOFF2; it checks requested-character accounting on every run. The larger
case spends most time compiling CFF charstrings and saving through fontTools.
Output size is around 15/267 KiB. Different outlines make this workload unlike a
simple linear comparison of character counts.

Before chunked reads, HTML collection peaked at 16.0 MiB for both sizes; after,
it peaks at 1.30/2.61 MiB. Real-font subsetting peaks fell from about 128 MiB to
64.7/71.2 MiB. These memory comparisons motivated the read fix; timing samples
ran under different VM load and do not establish a speedup. Reads still retain
the complete bounded snapshot and may temporarily hold both chunks and joined
bytes. Existing input/decompression limits remain enforced.

## Resumed verification and publication gate

The saved source changes, regression cases, wheel smoke checks and benchmark
runs were retained. All suites were rerun with this workspace's `.venv-tools`
interpreter; no network packages were installed. Public function signatures were
compared with round 4 again, and `pip check` passed. Only bisub needed another
source fix; its final wheel smoke check also covers literal text separators.

Before publication, candidate files and every reachable historical Git blob are
scanned with the existing offline credential-pattern and entropy scanner. Only
its previously reviewed exact nonsecret exceptions are allowed. A clean scan
and every full suite passing are required before pushing to the existing public
`origin` repositories. Push results are recorded separately; these checks do not
imply that a remote accepted a push. No submissions or deployments were made.
