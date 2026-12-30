---
paths:
  - "source/**"
  - "intern/**"
  - "scripts/**"
  - "tools/**"
  - "tests/**"
  - "build_files/**"
  - "release/**"
  - ".github/workflows/**"
  - "**/CMakeLists.txt"
---

# Code and tests: steps 2 and 3 of the Codex Standard in Blended

The standard itself is in CLAUDE.md. These are its steps 2 and 3 with everything that is special to Blended, moved here word for word from `docs/codex-standard.md` in PR #262. The numbers are the same.

## 2. Code

Run what applies. State in the PR what could not be checked in this container.

- **2.1 `python3 tools/check_blended.py`.** Always; it's the same check the PR runs.
- **2.2 C++:** `g++ -fsyntax-only` on each changed file, once on `git stash`ed sources and once
  with the change; only new errors count (some come from the container's libraries and appear both times). RNA runtime code compiles only through makesrna: check
  names against the generated prototypes instead.
- **2.3 Python:** `python3 -m py_compile <file>`, then delete the `__pycache__` it creates.
- **2.4 Workflows:** `actionlint` on `.github/workflows/*.yml` (`pip install actionlint-py` in a venv); `.claude/rules/workflows.md` (SHA
  pins, no `${{ }}` in `run:`, least privilege).
- **2.5 YAML:** `python3 -c "import sys, yaml; yaml.safe_load(open(sys.argv[1], encoding='utf-8'))" <file>`.
- **2.6 The code questions.** Answer each that applies, yes or no:
  - Did I over-delete? A file with ID-system glue and runtime logic loses only the glue (Scar 1).
    `python3 tools/list_removed.py` lists what left the interface and is still in Blended: run it
    before the PR, and read every line. PR #265 took two settings of fluid flow fields along with the textures.
  - Does every deregistered ID type still avoid the generic ID APIs, and does `which_libbase`
    still route its listbase (Scars 2, 10; `.claude/rules/id-types.md`)?
  - For every new or rewritten `.cc`: is there an `#include` for each API I call
    (`MEM_guardedalloc.h` for `MEM_new`)?
  - After a rename: `grep -rn "old_name" . --exclude-dir=.git` returns nothing (Scar 20).
  - A format or type-flag change: did I cover what writes it, what reads it, and what classifies
    files by the flag (Scar 22)? When a grep returns several hits in a file, did I read every one?
  - Identity work: did I check artifact names (`OUTPUT_NAME` per platform), not just UI strings
    (Scar 26)?
  - Did I fix each wrong thing I found instead of labeling it (Scar 24)?
  - Is this a menu about something plainly wrong? Then fix it instead (Scar 14).

## 3. Tests

- **Old information hides here, too** (step 0): looking through the tests along with the docs once turned up shortcuts for things
  that were gone.
- **3.1 Source-detectable bug class** → a check in `tools/check_blended.py`, tested against a
  planted violation.
- **3.2 Runtime check that doesn't need a window** → `tests/python/blended_smoke_test.py` (CI),
  not Charles's hardware list.
- **3.2b Deregistered ID types** → `tests/python/blended_id_types_test.py` (CI): every type for every
  kind of issue. A new kind of issue is a new row, checked for every type.
- **3.3 Needs a window** → the build testing part of the PR's Test Plan (step 7.2) and the open
  runtime checks in `docs/runtime-audit.md`.
  First a case in `tests/python/blended_window_test.py`, run on the build without and with the change, with its
  pictures looked at by eye. Only what needs Windows, a real graphics card or Charles's hands goes on
  his list. Since PR #266 the same cases run on every successful Windows build too (`test-windows-build.yml`), drawn by the
  processor.
- **3.4 A new rule or check** → run it against the whole codebase in the same session (Scar 25).
- **3.5 The tests that are easy to forget, and the home page** are listed in the PR template's Test
  Plan. Keep the lines that apply, with their results.
