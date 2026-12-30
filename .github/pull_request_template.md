## Summary

<!-- What this PR changes and why, in a few sentences. Lead with the actual thing. -->

## What Changed

<!-- For code PRs: describe the functional changes and what they affect.
     For doc/content PRs: table of destinations, before/after counts, structural changes. -->

| Item | Details |
|------|---------|
|      |         |

## Why This Change

<!-- Problem being solved, architectural decision, or design rationale. -->

## Test Plan

<!-- Every kind of testing this PR needs, in one place. Fill in each part, or write "None" and why.
     Say plainly what has not been run yet. -->

### Automated

<!-- What ran and its result: `python3 tools/check_blended.py`, actionlint, syntax checks, and any
     smoke-test (`tests/python/blended_smoke_test.py`) changes, with the build they first run in. -->

### Tests that are easy to forget

<!-- Keep the lines this PR needs and give each its result, or "not run" and why. Take out the others. -->

- [ ] Every type for every kind of issue: `tests/python/blended_id_types_test.py <blended>`, with its table (`.claude/rules/id-types.md`)
- [ ] The new checks fail on the old build
- [ ] If something was removed: `python3 tools/list_removed.py` was run before opening the PR, and every line on it is gone on purpose
- [ ] Smoke test and `blended_prefs_check.py` in a local Linux build
- [ ] That build has the same parts as the Windows one: `blended_release.cmake`, and what's switched off is named (`bpy.app.build_options`)
- [ ] Skipped tests: which ones, why, and whether what's missing can be installed
- [ ] With a window: tried with mouse and keyboard on a virtual screen
- [ ] `tests/python/blended_window_test.py`: every case passes, and the pictures were looked at by eye
- [ ] On Windows, if the tests or their workflow changed: the run of `test-windows-build.yml`, its result, and its pictures looked at by eye
- [ ] Undo and redo, two windows, New Main Window, quit: no crash, no "Not freed memory blocks"
- [ ] Files: a legacy `.blend` opens, a `.blended` survives save and reopen
- [ ] Files from a real Blender, one per type: `tests/python/blended_import_test.py`. What's still a known gap is in `docs/runtime-audit.md`
- [ ] First start with an empty user folder, and next to an existing Blender folder
- [ ] Launcher: every mode opens in its editor
- [ ] Upstream's own tests, where one covers the change (`tests/python/`, `make test`)
- [ ] Refused sites: none, or allowed by Charles and the step run again from the start

### Home page

<!-- The GitHub Pages site (Phase 2; today its design is in `docs/design/`), and the README as the
     repo's front page. "Not touched" otherwise. -->

- [ ] Opened in a browser, wide and narrow, with no errors in the console
- [ ] Every link and download clicked
- [ ] Versions and build numbers match
- After merge: the live page opens

### Build testing

<!-- The hardware tests this change needs on the next Windows build, written before merge in the
     same form as the chat list: the setup block, then one line per test. The build runs only
     after merge; when it is handed to Charles, the full chat list is posted verbatim as a
     comment on each merged PR it carries. "None" if the PR doesn't change the built program. -->

### Developer testing

<!-- What Charles should try hands-on beyond the build list: design or UX calls,
     screenshots to take, behavior to judge by eye. -->

### User testing

<!-- If applicable or necessary: what outside users should try, and what feedback to collect.
     "Not needed" otherwise. -->

## Substantive Changes

<!-- Anything beyond mechanical edits that needs review: logic changes, design decisions,
     broken links fixed, placeholders resolved, structural changes and their reasoning.
     If most of the diff is mechanical and a little is substantive, say so. -->

## Deliberately Preserved

<!-- Things that look like mistakes but aren't: unusual patterns, ASCII art, all caps,
     lowercase where normal English has caps, wording left verbatim. Say why so the
     next person doesn't "fix" them. Delete this section if nothing applies. -->

## Verification Checklist

### Every PR
- [ ] The Codex Standard in `CLAUDE.md` was followed, steps 0 to 8, and a step was only skipped on purpose
- [ ] Workflows, if any changed: `actionlint`, and the YAML parses (2.4, 2.5)
- [ ] A new check was tried against a planted mistake, and run against the whole repository (3.1, 3.4)
- [ ] The docs table in the Codex Standard was gone through row by row, `AGENTS.md` included (4)
- [ ] The whole diff was read, every line. What was removed still stands somewhere, or Charles said yes (5)
- [ ] The title and description match the final diff (7.1)
- [ ] This repository works on its own: nothing here reads, needs or waits for Fun-Innovation or Possibility
- [ ] The version is the same everywhere: `python3 tools/blended_version.py`
- [ ] The project owner is named "Charles", not "the developer", wherever the person is meant; "developer testing" stays as a role (Codex Standard 1.4)
- [ ] Every claim in this description is checked against its source: what changed against the diff; what ran against its output; build numbers, verified findings and dates against the CHANGELOG and `docs/runtime-audit.md`; quotes against the actual words. Anything not verified says so (Codex Standard 1.4)

### Code PRs
- [ ] `python3 tools/check_blended.py` passes (also runs on the PR)
- [ ] Builds locally: `cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -C build_files/cmake/config/blended_release.cmake && cmake --build build --target install`
- [ ] No new warnings introduced
- [ ] Follows coding conventions (SPDX header, `snake_case`, 2-space indent for C/C++)
- [ ] If it takes something over from upstream: `docs/upstream-sync.md`, "The Workflow Now", was followed, and `tools/compare_with_blender.py` was run before and after
- [ ] If the release part of `build-windows.yml` changed: the release step was run with a stand-in for `gh`, and the tag check with a right and a wrong tag
- [ ] If touching branding/version files, checked the `docs/upstream-sync.md` conflict-prone list and divergence register

### Doc/Content PRs
- [ ] All links (internal and external) verified
- [ ] Formatting consistent with repo style (em-dashes, bold labels, etc.)
- [ ] If new directory: nav entry in `_layouts/default.html`, breadcrumb if needed
- [ ] If new `.md`: Jekyll front matter present (`layout: default`, `title: "..."`)
- [ ] Related indices updated (`README.md`, `index.md`, etc.)

## Notes

<!-- What reviewers should know: corrections made during review, what's still open,
     false starts that were reworked, anything unexpected. An accurate record beats
     a clean one. -->

## Check audit

<!-- The very last step before merging, on the newest commit. Read this description from GitHub again and go through every box in it. -->

- [ ] Every test above was really run on the newest commit, or run again if something changed since, and its result is written next to it
- [ ] Every test this PR needs is in the list, the home page and the ones that are easy to forget included
- [ ] Nothing was skipped, or it says what and why
- [ ] What wasn't tested is said, and Charles knows
- [ ] Docs, credit lines and Claude's memory say what is true now, and the test files, their comments and counts were looked through for old information
- [ ] Nothing found on the way is only in the chat: every list, test and table is up to date, and what waits on the side branch is written down here or goes into the next PR
- [ ] Codex's findings, if there were any: each one checked in the code and answered, and the fixes and everything held for this repository are on this PR. Every thread has its answer and is resolved
- [ ] This template still lists every kind of test we do; what's new got a line
- [ ] CI is green and Codex is clean on the newest commit
- [ ] Waiting was quiet: one check in the background, no PR watched, and no message that only said it's waiting (0)
- [ ] No box is left empty: `gh api repos/EvangAI-777/blended/pulls/<number> --jq .body | grep -E '^ *- \[ \]'` finds nothing

---

_Generated with [Claude Code](https://claude.ai/code)_

## After merging

<!-- These can only be done once it's on main, so they're a list and not boxes. Say in the PR how they went. -->

- The checks on `main` are green
- The live page opens, when it changed
- The Windows build, if one is due: dispatched on `main`, its smoke test read in the log, the result and pictures of `test-windows-build.yml` looked at, and the link given to Charles
- For a release: the zip and its `.sha256` are on it, and the checksum fits
- The PR isn't watched any more, and the branch is restarted from `main`
- What the next session needs is in the doc it belongs to, and in Claude's memory
- The next PR is made ready from what's held on the branch
