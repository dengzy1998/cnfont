Latest review: [round 11](ROUND11_REVIEW.md). The round-2 results below are historical.

# Adversarial review — round 2

Date: 2026-11-27. Scope: local file handling, malformed input, size and work
amplification, symbolic/hard links, and encoding edge cases.

## Confirmed findings and fixes

- Recursive character collection followed file symlinks outside the selected tree. Explicit source symlinks are rejected; discovered links are skipped. POSIX reads are anchored to directory descriptors with no-follow opens, with entry, depth, and aggregate size budgets.
- Font preflight and parsing reopened a pathname. A bounded immutable snapshot now supplies both operations. WOFF/WOFF2 directories, actual compressed streams, and metadata have independent expansion checks; Brotli 1.2.1 or newer is required for bounded WOFF2 decoding.
- Malformed font exceptions could escape the operational error boundary. The boundary now includes expected fontTools structural/codec failures, with deterministic mutated-font regressions.
- Publishing the CSS after the font could leave mismatched outputs on failure. Preflight rejects nonregular output entries and links; a staging backup restores the font if CSS replacement fails.
- Output stems now reject cross-platform special punctuation, device names, controls, and surrogates. Charset collection excludes unpaired surrogates. CSS metadata escapes angle brackets as well as quotes, backslashes, and controls.

## Verification

- Baseline: **135 passed**. Expanded full suite: **245 passed**, adding **110** tests (**81.5%** growth). No tests are skipped or expected to fail.
- Run from this repository: `../.venv-tools/bin/python -m pytest -q`. Tests use self-contained fixtures, including failure injection and hostile inputs.
- Local secret scan covers candidate Git files and historical blobs using credential patterns and entropy heuristics. No credential findings remained; the sole reviewed entropy match was cnfont documentation’s explicit 62-character ASCII alphabet. The scanner permits that exact SHA-256 only. No live credential validation was performed. An external scanner could not be installed because network access is blocked.
- See README for operational limits and trust boundaries. This review is not a security certification or a replacement for process isolation.

## Publication

Changes are retained locally. Publication is conditional on a passing full suite
and clean scan; GitHub access was unavailable in this environment.
