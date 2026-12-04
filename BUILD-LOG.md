# Build log

## 2026-12-04 — round 21

- Added 13,688 deterministic randomized Unicode, HTML, filename, compressed
  stream, and malformed-font cases; full suite: **59,313 passed, 0 failed** (+30.00%) in 354.12s.
- No new production-code defect reproduced. The setuptools normalization
  advisory applies to manifest exclusion directives; `MANIFEST.in` here uses
  only positive includes and no `prune` or exclude rules.
- Full-suite and dependency evidence is in [REVIEW-ROUND21.md](REVIEW-ROUND21.md).
- Commit and push outcomes are gated on full-suite and secret-scan results.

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

## 2026-12-03 — round 17, item 326, resume #3

- Reused the saved review, tests and successful prior runs; left item 299 untouched.
- Fixed font input symlink following: reject an explicit symlink and include O_NOFOLLOW when opening the snapshot where supported. The original loader follows a symlink; the fixed loader rejects it. A deterministic stat/open replacement regression verifies that a swapped symlink is rejected before fontTools parses it. The final-component guard does not protect against replacement of ancestor directories; use trusted parent paths.
- Full suite: **12,196 → 20,697 passed (+69.70%)**; 8,501 new round-17 cases.
- The actual checkout baseline is 12,196, from round 15. The separately validated round-16 proposal (15,856 tests) remains under bisub/round16-handoff and is NOT applied here (item 299). Final coverage also exceeds that reported reference by 30.53%.
- README usage checks, public API comparison, installed RECORD verification and
  `pip check` pass. Final candidate/history credential scan is recorded in
  `tools/round17-secret-scan.json`; audit limits and validation provenance are in
  [REVIEW-ROUND17.md](REVIEW-ROUND17.md).
- No commits or public pushes; preserve bisub's separately gated round-16 prerequisites.

## 2026-12-03 — round 18, item 338

- Independent full suites: **20,697 → 26,997 passed (+30.44%)**,
  adding 6,300 deterministic composition/resource/fault cases.
- No new production defect reproduced; production and inherited test hashes
  match the initial working-tree snapshot. Round-16 gate/handoff untouched.
- Fresh API/dependency integrity checks, `pip check`, large-input profiles and
  offline README examples accompany [REVIEW-ROUND18.md](REVIEW-ROUND18.md).
- Exact run summaries and hashes: `tools/round18-validation.json`; full logs:
  `tools/round18-baseline.log` and `tools/round18-full.log`.
- Publication outcome is recorded in the review; nothing deployed/submitted.

## 2026-12-03 — round 19

- Fresh malformed-font, malformed-HTML, Unicode, path-order, entity, and CSS
  probes reproduced no new runtime defect; 8,099 cases added.
- Full suite: **26,997 → 35,096 passed** (+30.00%), no failures/errors/skips.
- Raised the setuptools build floor with Python-version markers. Existing
  fontTools 4.60.2 and Brotli 1.2.1 floors already cover the reviewed advisory
  fixes. The Python 3.9/macOS setuptools release gap is disclosed in
  [REVIEW-ROUND19.md](REVIEW-ROUND19.md).
- README now documents the current full-suite count and project-local
  `.pytest-tmp/round19` basetemp.

## 2026-12-04 — round 20

- Fresh-lens review: Full-range Unicode scalar/chunk invariance, HTML entities and malformed markup, bounded zlib validation, portable filename rejection, CSS URL round trips and corrupted sfnt directories.
- No new production defect reproduced; added 10,529 cases, for a target full
  suite of **45,625** (+30.00%). Actual results are recorded in
  `tools/round20-validation.json` and [REVIEW-ROUND20.md](REVIEW-ROUND20.md).
- Rechecked installed package consistency/integrity and targeted official OSV
  advisories; direct OSV query-batch access was blocked. Existing Python 3.9
  build-backend advisory and lack of artifact pinning remain disclosed.
- Final scans, isolated bisub candidate checks and publication outcomes are
  recorded separately; item 299 remains untouched.
- Verified full working-tree result: **45625 passed in 583.48s (0:09:43)**, exit status 0.
