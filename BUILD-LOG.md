# Build log

## Round 14 — backlog 255, resume #3

- Full suite: **6,784 → 9,296 passed** (+37.03%), zero failures/errors/skips.
- Fresh review, fixes, test coverage, profiles, README checks and limitations:
  [REVIEW-ROUND14.md](REVIEW-ROUND14.md).
- Inherited round-13 source/tests/evidence retained; signatures unchanged and `pip check` clean.
- Publication: failed. Final secret scan covers candidate trees and reachable history.

## 2026-11-30 — backlog item 239, OSS trio round 13

- No additional production defect was reproduced. Added 1,900 generated
  Unicode collection and compressed-stream cases (+38.90% over round 12); the
  full project-venv suite passed **6,784 tests**. Details are in
  [ROUND13_REVIEW.md](ROUND13_REVIEW.md).
- Public API signatures are unchanged; `pip check` passed. Official release and
  advisory pages show installed versions meet the fixed-version boundaries;
  direct PyPI API access was blocked.
- Performance profiles, offline audit evidence, and the review are in
  `tools/round13-*` and [ROUND13_REVIEW.md](ROUND13_REVIEW.md).
- Offline candidate and reachable-history secret scans were clean.
- Work remains local; no push, publication, deployment, or submission.

## 2026-11-27 — backlog item 54, OSS trio round 5

Resumed and retained the previous session's partial work; reviewed the diffs,
README/API behavior, dependency evidence, profiles and large-input benchmarks.

- Full suite: **449 → 597 passed** (+33.0%), no skips/xfails.
- Command from repo root: `../.venv-tools/bin/python -m pytest -q`.
- Fixes: Reject nonzero face selection for noncollection fonts; replace budget-sized reads with 64 KiB bounded chunks; verify real subset/report contracts.
- Public function argument signatures match round 4. Local wheel build,
  packaged API smoke check and CLI help pass. bisub's wheel was rechecked after
  the resumed separator fix; the other saved packaging checks remain applicable.
- Current installed dependency metadata and `pip check` were rechecked offline;
  no dependency update or network install. Python 3.9/3.10 and minimum-version
  dependency installation remain unverified.
- Repeatable timings, profiles, Python peaks and guard probes are documented in
  [ROUND5_REVIEW.md](ROUND5_REVIEW.md) and
  [tools/round5-benchmark.json](tools/round5-benchmark.json).
- Publication gate: every full suite green and offline secret scan clean for
  candidates and all reachable historical Git blobs. Push attempts target only
  this project's already-public origin. Session summary records actual outcomes;
  this log does not assert a successful remote push. No submissions or deploys.


## 2026-12-01 — round 15, backlog 277, resume #2

- Verified and preserved surviving round-15 files; fresh full suite: **12,196 passed**
  (9,296 baseline, +2,900, +31.20%). Production source unchanged.
- Completed fresh malformed-input/Unicode probes, API and local dependency
  review, large-input profiles and README usage verification. No reproduced
  production defect; documentation and evidence corrections are described in
  [REVIEW-ROUND15.md](REVIEW-ROUND15.md).
- Commit gates: all three suites green, clean candidate-tree/history secret scan
  and whitespace checks. One push attempt per existing origin; actual outcomes
  recorded in the session handoff. No deployments, submissions or installs.
