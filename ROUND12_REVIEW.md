# Round 12 — staged output permission review

Reviewed 2026-11-29 UTC from checkout 09bb8ad. The fresh review examined
filesystem metadata across cnfont's two-file staged publication.

## Finding and fix

Publishing regenerated font and CSS files replaced their directory entries
with staged files, silently changing the existing outputs' access modes. The
publisher now applies each existing regular file's ordinary read/write/execute
bits to its staged replacement before taking rollback links. Special privilege
bits are cleared. Existing rollback behavior remains intact; the pair is still
not crash-atomic.

## Tests

The baseline suite passed **3,341 tests**. This round adds **1,543 cases**:
every ordinary Unix permission combination across both-existing, font-only,
and stylesheet-only output states; three special-bit checks; regeneration with
real synthetic fonts in TTF, WOFF, and WOFF2; and a simulated second-file
publication failure that checks old bytes and modes after rollback. The full
suite passed **4,884 tests** with no failures, errors, or skips (**+46.18%**).

    mkdir -p "$PWD/.pytest-tmp-round12"
    ../.venv-tools/bin/python -m pytest -q --basetemp="$PWD/.pytest-tmp-round12/full"

pip check and git diff --check passed. The public API and dependencies are
unchanged. README output-safety guidance and this review are linked from the
README. Candidate-file and reachable-history secret scans must both be clean
before publication; evidence is kept in the ignored .pytest-tmp-round12/
directory. Only the existing public origin on main is eligible for a normal
push.
