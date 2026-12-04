# Round 22 adversarial review

Reviewed 2026-12-04. Scope: Unicode category handling, malformed HTML,
portable output names, compressed table streams, font dependency versions,
and package metadata. `tests/test_round22.py` adds **17,794** deterministic
seeded cases, from **59,313 to 77,107** (+30.00%). These repeatable samples do
not prove exhaustive codec correctness.

## Findings

- No reproducible production defect was found in the reviewed input paths.
  Independent Unicode category and zlib stream oracles matched the code's
  documented contracts. No speculative runtime change was warranted.
- The installed fontTools is 4.69.1 and Brotli is 1.2.1. The declared minimums
  are fontTools 4.60.2 and Brotli 1.2.1. Those floors cover the reviewed
  fontTools arbitrary-file-write fix (CVE-2025-66034) and Brotli decoder
  fixes (CVE-2026-111497); fontTools 4.43.0 also fixed the earlier SVG XXE
  issue (CVE-2023-45139). No lower-bound change was indicated.
- Dependency resolution is not lock-pinned. No lock, constraints, or hash
  files, direct URL dependencies, or runtime downloads are declared. Local
  package metadata does not establish independent provenance.

## Fixes applied

Added seeded regressions for Unicode extraction, malformed HTML, portable
filename rejection, and compressed-stream mutation. No runtime fix was
needed.

## Validation

The full suite passed **77,107 passed, 0 failed** in 718.52s using this
project's `.venv` and
`--basetemp="$PWD/.pytest-tmp/round22/full-final"`. The output is recorded in
`.pytest-tmp/round22/full-final.log`. An offline scan of the three changed
round-22 files found no private-key, cloud-key, GitHub/service-token, JWT,
credential-assignment, bearer-token, or credentialed-URL patterns. It did not
scan repository history.
