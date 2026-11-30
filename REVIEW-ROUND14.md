# OSS trio review — round 14, backlog item 255

Resume #3. Surviving uncommitted round-13 work and partial round-14 artifacts
were inspected and retained. Earlier suite logs were not used as this resume's
final verification. Fresh fuzzing, Unicode, API, performance and dependency
review results follow.

## Findings and fixes

Fixed lazy core-table validation escaping the `load_font()` error boundary.
`TTFont` construction reads the directory but defers table decoding. A returned
font could therefore raise raw `TTLibError` on `getGlyphOrder()` or
`getBestCmap()`. The loader now decodes glyph-order, cmap, name and outline tables
(including their post/loca dependencies) within its existing friendly-error
boundary. It closes the font on every validation failure and returns ownership
only after successful core validation. Optional tables may still fail during
subsetting; this is not a claim of complete semantic font validation.

The saved 400-mutation probe was rerun before and after the fix. Eight escaped
errors were reproduced at seeds 34, 137, 147, 174, 329, 343, 360 and 391;
afterward none escaped. Seed 137 reproduces a cmap bounds error here, contrary
to the handoff's clean result. Seeds 34/147 reproduce truncated post-table
errors. Explicit directory-length regressions also cover truncated glyf,
post, cmap and name tables and verify closure of the underlying stream.
See [the probe receipt](tools/round14-font-probe.json).

## Test expansion and full-suite result

Round-13 baseline: **6,784**. Added **2,512** independently
parameterized regression cases (**+37.03%**).
Fresh full suite: **9,296 passed**, zero failures/errors/skips.
Measured pytest summary: `9296 passed in 250.26s (0:04:10)`.

| Round-14 coverage | Cases |
| --- | ---: |
| Full-plane Unicode scalar/chunk order | 400 |
| Numeric entities versus raw-text script/style data | 400 |
| Real zlib/Brotli stream integrity | 400 |
| UTF-8/BOM/GB18030 source-byte budgets | 300 |
| Control/surrogate output stems | 300 |
| TrueType/CFF subsets reopened as TTF/WOFF/WOFF2 | 180 |
| Output rollback and permission preservation | 120 |
| Corrupt font mutation/load boundary | 400 |
| Truncated core tables and stream cleanup | 12 |

Run from the project root with the shared test environment:

```sh
mkdir -p "$PWD/.pytest-tmp-round14"
../.venv-tools/bin/pytest -q --basetemp="$PWD/.pytest-tmp-round14/resume3-full"
```

The 1,500-input malformed-HTML probe also produced no unexpected exceptions in
cnfont's text extractor or md2gzh's fragment transformer. Tests use generated
fixtures and fixed seeds rather than downloaded fonts or network services.

## API and dependency audit

The AST audit against the saved round-13 working source found **27
public classes, callables and annotated fields unchanged**; no removed or changed
signatures. The cnfont loader intentionally rejects malformed core tables earlier.
`pip check` passed. Installed versions: pytest 9.2.0, fontTools 4.69.1,
Brotli 1.2.1, Markdown 3.11.4 and OpenCC 0.1.7, unchanged from round 13.
Declared minimum versions were retained. Fresh PyPI and GitHub API reads failed
with `Operation not permitted`; upstream release/advisory freshness was not
verified. Prior round-13 online observations remain historical evidence.
Only Python 3.12 and the installed dependency set were exercised; minimum-version
matrices and isolated packaging were not run (shared venv lacks setuptools).
See [audit](tools/round14-audit.json) and [validation](tools/round14-validation.json).

## Performance review

Fresh warmup plus three unprofiled timing samples, a separate cProfile run and
a separate tracemalloc run are saved in [profiles](tools/round14-benchmark.json).
These descriptive measurements overlap suite execution and have no timing
threshold. Python peaks exclude native allocations; the synthetic font probe
does not establish worst-case loading cost for large CJK fonts.

| Workload | Size | Median seconds | Python peak MiB |
| --- | ---: | ---: | ---: |
| charset deduplication | 250,000 | 0.2841 | 0.001 |
| charset deduplication | 500,000 | 0.3683 | 0.001 |
| validated synthetic TrueType load | 7,460 | 0.0047 | 0.075 |

## README and preservation checks

README usage examples and Python snippets were executed with local fixtures and
the shared interpreter; install commands were not executed. CLI help and default
behavior were checked against code. Counts and the review link now match this
round. cnfont documents core-table validation and raw-text entity semantics;
bisub documents whitespace separator tolerance and ASS Text ordering; md2gzh
installs its declared test extra. md2gzh's 144 corpus outputs have identical
manifests under `PYTHONHASHSEED=1` and `14`.

Inherited round-13 files outside README/BUILD-LOG remain byte-identical to the
saved pre-review hashes, including their source fixes and tests. Documentation
was extended rather than resetting that work.

## Secret scan and publication

The offline pattern scan covers complete candidate trees and all reachable Git
blobs, including inherited uncommitted changes. See the final
[redacted scan receipt](tools/round14-secret-scan.json). It records locations and
hashes, never matched secret values. Pattern scanning is not proof of every
possible secret's absence. `git diff --check` is required before each commit.

Push retry to the existing public origin `https://github.com/dengzy1998/cnfont.git`: **failed**.
Exit code: 128. fatal: unable to access 'https://github.com/dengzy1998/cnfont.git/': Failed to connect to hatch-egress-proxy port 3128 after 1 ms: Couldn't connect to server
No other repository or remote was created or targeted.
