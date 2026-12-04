# cnfont

**Your Chinese webfont is 10 MB. Ship 30 KB instead.**

One command to subset a Chinese webfont for the characters your website uses.
中文字体子集化，一条命令。只保留网站需要的字，生成字体和可直接使用的 CSS。

**Measured 2026-11-27 on Noto Sans CJK Regular (SC face), using fontTools
subsetting** (supplied benchmark results):

| Character set | Original size | Subset size | Reduction |
| --- | ---: | ---: | ---: |
| Full GB2312 level-1 preset (3,758 chars in measured input) | 19,484,784 bytes | 1,280,040 bytes | 93.4% smaller |
| A single real document's charset (152 chars) | 19,484,784 bytes | 45,352 bytes | 99.77% smaller |

The benchmark input count is distinct from the bundled `gb2312-1` preset's
3,755 hanzi. Actual sizes depend on the font version, requested characters, and
output format. cnfont prints the actual sizes and savings for every run.

## Install

Requires Python 3.9 or newer.

```sh
pip install cnfont
```

Runtime dependencies are `fonttools[woff]>=4.60.2` and `brotli>=1.2.1` for bounded WOFF2 validation and compression. The project declares minimum compatible versions rather than pinning versions, as expected for an installable library; release environments should resolve and review current versions before building.
Check that your font's license permits subsetting and web embedding. cnfont's MIT
license does not replace the license of your input font.

## Quickstart

Keep a literal set of characters:

```sh
cnfont subset NotoSansSC.ttf --text "网站要用的文字" -o out/
```

Collect characters from a project and individual files:

```sh
cnfont subset font.ttf --from src/ page.html notes.txt -o out/
```

Use a built-in character set:

```sh
cnfont subset font.ttf --preset gb2312-1 -o out/
```

Each run writes `INPUT-subset.woff2` and `font.css` to the target directory and
prints a report to the terminal. Place the two files together on your server,
load `font.css`, and apply the family named in it:

```html
<link rel="stylesheet" href="out/font.css">
```

```css
body { font-family: "Noto Sans SC", sans-serif; }
```

The default family comes from the input font's typographic family name (name ID
16), falling back to the legacy family name (ID 1), then the input filename stem.
Use the actual family in your generated CSS when it differs from this example.

### Combine sources and control output

`--text`, `--from`, and `--preset` form a union and may each be repeated.
Characters are deduplicated in first-seen order: literal text, source files,
then presets. Recursive file discovery is sorted for reproducibility.

```sh
cnfont subset font.ttf --text "品牌名" --from src/ --preset symbols \
  --format woff2 --css-name "Site Chinese" --output-name site-cn -o out/
```

| Option | Meaning |
| --- | --- |
| `--text TEXT` | Literal Unicode text; repeat to add more text. |
| `--from PATH [PATH ...]` | Files and recursively scanned directories. |
| `--preset NAME` | Add a bundled character set; repeat to combine sets. |
| `-o DIR`, `--output DIR` | Required output directory; created if necessary. |
| `--format woff2\|ttf\|woff` | Output format; defaults to `woff2`. |
| `--font-index N` | Zero-based TTC face index; defaults to `0`. |
| `--css-name FAMILY` | Override the CSS family name; leaves font naming metadata intact. |
| `--output-name STEM` | Output filename stem without a directory or extension. |
| `--fail-on-missing` | Fail before writing output if any requested character is absent. |

`font.css` contains a relative `@font-face` URL, the appropriate format hint, and
`font-display: swap`. Reusing an output directory replaces files with the same
names; use separate directories for separate families. cnfont refuses to
overwrite the input font. No `unicode-range` splitting is performed.

Supported source extensions are `.txt`, `.md`, `.html`, `.htm`, `.css`, `.js`,
`.json`, and `.vue`, case-insensitively. Other extensions are ignored, including
when passed explicitly. Text is decoded as UTF-8 (an optional BOM is removed),
with strict GB18030 fallback. Missing or unreadable sources are errors.

For HTML/HTM files, tags, attributes, and comments are removed and character
entities decoded. Content inside script/style elements remains character data;
entity spellings inside these raw-text elements stay literal, as in HTML.
Other formats, including Vue, are collected as plain text, without a JavaScript,
CSS, Markdown, or template parser. Unicode category `Cc` control characters,
including newlines, tabs, and carriage returns, and unpaired surrogates
(category `Cs`) are ignored in all collection
paths (`--text` and `--from`). Regular spaces and other non-control whitespace
are preserved. Collection is conservative:
review the report when collecting a whole project, and use a smaller literal set
for a hand-curated page.

The `unique_characters` helper also accepts an iterable of text chunks and
flattens them in first-seen order while applying the same Unicode filtering.

## Which preset should I use?

| Preset | Characters | Use it for |
| --- | ---: | --- |
| `gb2312-1` | 3,755 | Common simplified Chinese hanzi when page text is not known in advance. |
| `gb2312-2` | 6,763 | Level 1 plus level 2 hanzi, for broader simplified Chinese coverage. |
| `symbols` | 176 | CJK punctuation, full-width forms, and common Chinese punctuation. |

The hanzi presets contain hanzi only: combine with `--preset symbols` and
`--text "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"`
if the same font should also supply punctuation, Latin letters, and digits.
These presets do not guarantee coverage of traditional Chinese, personal names,
or rare ideographs. For known page content, `--text` or `--from` usually yields a
smaller font.

**Provenance:** the committed UTF-8 hanzi data is generated from Python's GB2312
codec, using lead bytes B0–D7 for level 1 and D8–F7 for level 2, and trail bytes
A1–FE, skipping unassigned pairs. `symbols` is the explicit Unicode ranges
U+3000–U+303F and U+FF00–U+FF65 plus punctuation enumerated in the generator.
Regenerate all three files deterministically with:

```sh
python tools/make_presets.py
```

The Python `load_font()` helper validates core glyph-order, character-map, naming
and outline tables before returning a font. Malformed core tables raise
`CnfontError`; failures in other optional tables may still be reported during
subsetting. Callers own a successfully returned font and should close it.

## Report & missing glyphs

An **illustrative** report (not a benchmark):

```text
Size: 10,000,000 bytes → 30,000 bytes (99.70% smaller)
Glyphs kept: 181 / 65000
Requested chars: 180; present: 179; missing: 1
Missing chars: '龙' (U+9F99)
Font: out/font-subset.woff2
CSS: out/font.css
```

Savings are `(original bytes - subset bytes) / original bytes × 100`; a negative
number means the output grew. Sizes include container/compression overhead, so a
tiny input may not shrink. For TTC input, original size is the complete
collection's file size, while glyph totals refer to the selected face.

Requested characters are unique Unicode code points. Present + missing always
equals requested. Glyph counts are different: `.notdef`, composite components,
and layout-dependent glyphs can add glyphs without adding characters. Missing
characters are listed with Unicode code points; lists longer than 20 show the
first 20 and the total count. Their glyphs are not synthesized. Browser fallback
fonts may render them, but they are absent from the emitted subset.

By default missing characters are a warning in the report and the command exits
`0`. Use `--fail-on-missing` for CI: it exits `1` and writes no new font or CSS
when characters are missing. Other expected errors also exit `1` with a concise
`cnfont: ...` diagnostic on stderr; argparse usage errors exit `2`.

### Subsetting choices

cnfont calls fontTools' `TTFont`, `Options`, and `Subsetter` APIs directly.
It keeps the default `.notdef` glyph but drops its outline, and keeps the default
composite/layout glyph closure. Layout features are limited to `kern`, `liga`,
`clig`, `ccmp`, `locl`, `mark`, `mkmk`, `rlig`, `rvrn`, `vert`, and `vrt2`:
common kerning, ligatures, composition, localized forms, required shaping, and
CJK vertical alternates. Other optional stylistic features may be removed.
Other fontTools subsetting defaults are retained. Test the resulting font in its
intended browser, especially for mixed scripts or typography that uses optional
features.

Outline TTF/OTF, TTC faces, and WOFF/WOFF2 inputs are supported. `--format ttf`
emits an uncompressed sfnt: TrueType outlines remain TrueType, while CFF outlines
remain OpenType (`OTTO`), with an `opentype` CSS format hint. The `.ttf` extension
follows the requested format; no outline conversion is attempted.

## Python API

```python
from cnfont.subsetter import subset_font
from cnfont.errors import CnfontError

report = subset_font("font.ttf", "中国ABC", "out", output_format="woff2")
print(report.present, report.missing, report.percent_saved)
```

`subset_font` returns an immutable `SubsetReport`. Characters are deduplicated
and controls/surrogates removed. `font_index` must be a nonnegative integer
(booleans are rejected). Noncollection fonts require index `0`; a nonzero index
is an error rather than an ignored selection. Expected font and output failures
raise `CnfontError`.
The report's original size describes the snapshot actually loaded.

## Testing

<!-- TESTS: 77107 cases -->

Round 22: **77,107 tests**, adding 17,794 seeded Unicode collection, malformed
HTML, filename, and compressed-stream cases to round 21 (**+30.00%**). See
[REVIEW-ROUND22.md](REVIEW-ROUND22.md) for adversarial findings and dependency
review.

Round 21: **59,313 tests**, adding 13,688 seeded Unicode collection, HTML,
filename, compressed-stream, and malformed-font cases to round 20
(**+30.00%**). See [REVIEW-ROUND21.md](REVIEW-ROUND21.md) for findings,
dependency review, and validation scope.

Round 20: **45,625 tests**, adding 10,529 deterministic malformed-input,
Unicode and contract cases to the 35,096-case round-19 baseline
(**+30.00%**). See [REVIEW-ROUND20.md](REVIEW-ROUND20.md) for the
coverage, supply-chain review and validation limits.

From a checkout, install dependencies and run the full suite:

```sh
python -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
mkdir -p .pytest-tmp/round22
.venv/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp/round22/full"
```

`tests/conftest.py` adds `src` to `sys.path`, so installing cnfont itself is
optional if pytest, `fonttools[woff]`, and `brotli>=1.2.1` are already available.
Tests generate
synthetic fonts with `FontBuilder`, including a real two-face TTC, and need no
system fonts or network access. They cover collection, encodings, preset
regeneration, output round trips for TTF/WOFF/WOFF2, CSS, report math, missing
characters, CLI subprocess behavior, and seeded malformed HTML/Unicode inputs.
Round-6 cases also cover chunked text iterators and deterministic Unicode
filtering across malformed HTML.
Round-7 cases add seeded chunk/HTML extraction coverage and Windows device-name
rejection to the output-stem checks.
No real TTC I/O tests are skipped.
For isolated distro test environments, the test bootstrap can also reuse an
already-installed system Brotli extension if the venv lacks it; compression
tests still run against the real encoder and decoder.

## Roadmap

- Dedicated variable font workflows and validation.
- Automatic `unicode-range` splitting for large character sets.
- A web UI for previewing subsets and missing glyphs.

## License

MIT. See [LICENSE](LICENSE).

## Input and output safety

Character-source collection rejects explicit symlinks and skips symlinks found
inside directories. On POSIX, recursive reads are anchored to directory file
descriptors and use `O_NOFOLLOW`, preventing a renamed directory or swapped file
symlink from redirecting a read. Other platforms retain symlink checks but do
not provide the same protection against concurrent directory replacement.
Traversal retains sorted-path order and is limited to 10,000 entries, 64 nested
directories, 16 MiB per text file, and 64 MiB of decoded UTF-8 text in total.
Named pipes and devices are rejected. Unicode controls and unpaired surrogates
are excluded from the charset.

Font input symlinks are rejected. Where supported, the snapshot open uses
`O_NOFOLLOW` to reject a final-component symlink swapped in after the path check.
Ancestor directories must remain trusted.

Fonts are read in bounded 64 KiB chunks into a snapshot (128 MiB maximum) before validation
and parsing. Compressed font directories are checked against a 256 MiB expanded
table budget and 10 MiB metadata budget. WOFF zlib and WOFF2 Brotli streams are
validated with bounded decoders, including checks against falsely declared
sizes. Bounded WOFF2 validation requires `brotli>=1.2.1`.

Output names must be filename stems, without directory separators, controls,
surrogates, trailing spaces/periods, Windows-special punctuation, or reserved device stems (including
`CONIN$`, `CONOUT$`, `COM¹` and `LPT³`). CSS family strings escape quotes,
backslashes, controls, and angle brackets. Family names must be nonempty UTF-8
strings; invalid types and isolated surrogates raise `CnfontError` before
subsetting or creating output files. Output symlinks and nonregular files
are rejected; staged publication restores the previous font if publishing the
stylesheet fails. Replacing existing regular output files retains their ordinary
read/write/execute permissions and clears special privilege bits. These are
exception-recovery measures, not a crash-atomic transaction across two files.
Use output directories and parent paths you trust.
Font parsing still relies on fontTools and native codecs; these checks do not
replace process isolation when operating a service for hostile uploads.

## Round 4 review

See [ROUND4_REVIEW.md](ROUND4_REVIEW.md) for API findings, dependency audit
limits, large-input profiling, and verification evidence.

## Round 5 review and benchmarks

See [ROUND5_REVIEW.md](ROUND5_REVIEW.md) for fixes, API compatibility, dependency
review and performance results. Run `python tools/benchmark.py` from a checkout
to emit JSON with three timing samples, their median, a separate cProfile run,
and a separate tracemalloc peak. Timing is descriptive, with no machine-specific
pass/fail threshold. Python allocation peaks exclude native codec memory.
Pass a licensed local font path to also benchmark real WOFF2 subsetting:
`python tools/benchmark.py /path/to/font.ttc`.
Round-7 measurements and profile summaries are saved in
[tools/round7-benchmark.json](tools/round7-benchmark.json).

## Round 7 review

See [ROUND7_REVIEW.md](ROUND7_REVIEW.md) for generated Unicode/HTML probes,
API compatibility, performance profiling, dependency review and final test
results.

## Round 8 review

See [ROUND8_REVIEW.md](ROUND8_REVIEW.md) for generated Unicode, HTML and real
font-output checks, API stability, profiling and dependency review.
The recorded round-8 profiles are in
[tools/round8-benchmark.json](tools/round8-benchmark.json).

## Round 9 review

See [ROUND9_REVIEW.md](ROUND9_REVIEW.md) for fresh parser/stream and Unicode
probes, API stability, performance profiles, dependency-audit limits and
final test results. Run tests with `--basetemp="$PWD/.pytest-tmp-round9/full"`
from this project root. Fresh profiles are in
[tools/round9-benchmark.json](tools/round9-benchmark.json).

## Round 10 review

See [ROUND10_REVIEW.md](ROUND10_REVIEW.md) for the review/fix/re-review chains,
Unicode and generated regression coverage, final suite count, API/dependency
audit limits, and fresh [performance profiles](tools/round10-benchmark.json).

## Round 11 review

See [ROUND11_REVIEW.md](ROUND11_REVIEW.md) for CSS family validation,
Unicode and real-font regression coverage, final test counts, API and dependency
audit limits, and fresh [performance profiles](tools/round11-benchmark.json).

## Round 12 review

See [ROUND12_REVIEW.md](ROUND12_REVIEW.md) for staged-output permission
preservation, rollback checks, final test counts, and publication gates.

## Round 13 review

See [ROUND13_REVIEW.md](ROUND13_REVIEW.md) for generated Unicode collection and
compressed-stream probes, API compatibility, fresh performance profiles and
dependency-audit limits.

## Round 14 review

See [REVIEW-ROUND14.md](REVIEW-ROUND14.md) for full-plane Unicode/entity probes,
compressed-stream integrity checks, corrupt-font loader validation,
real TTF/WOFF/WOFF2 round trips, publication rollback tests, API compatibility,
local dependency review and fresh performance profiles.

## Round 15 review

See [REVIEW-ROUND15.md](REVIEW-ROUND15.md) for fresh seeded malformed-input
and Unicode checks, independent expected-result tests, API stability, large-input
profiles, local dependency audit limits, and final verification results.

When calling the lower-level `cnfont.subsetter.load_font()` API, close the
returned font (or use it as a context manager). Compressed-font inputs can be
loaded and subset again; coverage reports always describe the current input
font, so glyphs removed by an earlier subset remain missing.
