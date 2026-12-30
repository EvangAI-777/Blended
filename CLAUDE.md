# CLAUDE.md — Blended Project Context

<!-- Maintainer note (stripped before Claude reads this file): keep CLAUDE.md under ~200 lines.
     The Codex Standard comes on top of that: since 2026-12-30 it lives here, the same in all three
     of Charles's repositories.
     Always-true rules only. File-specific rules go in .claude/rules/ (paths:), procedures in
     .claude/skills/, reference and history in docs/. Restructured in PR #253. -->

Blended is a fork of Blender 5.2 (GPL-2.0-or-later) being chiseled from the foundation up: upstream Blender is the marble, Charles is the chiseler, and the work is past roughing out and into sculpting inside (BLENDED.md §4, "Chiseling").

**Built with Claude and Codex, throughout** (BLENDED.md §4): Claude (Anthropic) implements, Codex (OpenAI) reviews every PR, for every version and phase: two competitors, one project. Don't describe either role as limited to a version range.

**Read `BLENDED.md` first.** It is the design authority: identity, architecture, the datablock audit, locked decisions, open questions and guardrails. This file is the operational context for Claude sessions.

**Current version:** Blended 1.0.0-dev — 0.9.0 base: CI-complete (Windows x64, build 101, commit `c8e87078`). Third first-try on the project. 0.9.0 delivered: `.blend` import ✓ — OB_MBALL versioning pass 502.31, `BKE_main_clear` Scar 2 drain (PA/TE/CU/LS), `BKE_screen_blend_read_data` deletion, dropped-data manifest Text block. Layer 3 post-read LS drain removed — Codex catch PR #229. 1.0.x: foundation complete — two sequential phases: Phase 1 runtime audit (Charles runs the build, checklists, triage loop with Claude) in progress — build 103/104/106 crashes diagnosed and fixed, build 107 empty crash log fixed (PR #242) and verified on hardware in build 108 — first real backtrace of the startup crash; root cause identified (`wm_add_default` workspace/screen bootstrap), launcher-bootstrap fix (PR #244) verified on hardware in build 109 — Blended reaches its own UI (the launcher) for the first time; build 109 findings (bl_ui syntax error → navigate-gizmo crash, window manager refining to plain `ID` in RNA) fixed and verified on hardware in build 110; build 110 findings (File > Open crash when the file browser closes, upstream splash over the launcher, Cycles `MetaBall` registration error, empty launcher keymap, spurious "loading empty scene" warning) fixed; build 111, the first session with no crash, verified findings 1, 2 and 4 on hardware (Cycles and the status-bar warning weren't reported); build 111 findings (a scene behind the launcher, a too-faint project-state cue, upstream branding in the render window and status bar) fixed; build 112 CI-green with the smoke test passing, awaiting hardware verification (its test list is on PRs #250–#254; the open multi-window check is two windows in one running Blended, not a second instance, PR #256); build 113 compiled and packaged, and its smoke test passed every check but ended with exit code 1, left over from a render the test cancels on purpose (fixed in the test, PR #261; the program is unchanged between builds 112 and 113); what build 113's smoke test left in memory at quit is freed now, and undo, text, curve and lattice objects and New Main Window no longer crash (PR #262, checked on Linux; build 114 is their first Windows build). Category D table updated. CI now smoke-tests each packaged build headless (`tests/python/blended_smoke_test.py`), and every PR runs fast source checks (`tools/check_blended.py`; PR #252, which also hardened the workflows and fixed a latent render-curve crash the check found). Docs restructured for Claude Code and Codex (PR #253): CLAUDE.md core, `.claude/rules/`, skills, `docs/`, `AGENTS.md`. Phase 2 GitHub Pages launch pending Phase 1 completion. Release tag when both phases clear.

---

## Where things live

| Path | Read it when |
|------|--------------|
| `BLENDED.md` | Always first. Design authority; its appendix holds the Development Philosophy |
| `docs/runtime-audit.md` | Before calling anything a new bug: the audit protocol, open runtime checks, Categories A–D, build findings |
| "The Codex Standard", below | Every change: the indexed update process, the same in all three of Charles's repositories |
| `docs/scars.md` | Before your first session, and when a rule below points to a scar: the full story behind each rule |
| `docs/fork-reference.md` | Branding locations, rig compatibility, update checker, completed layers, datablock audit |
| `CHANGELOG.md` | Release record, per-session detail, Claude AI contributor notes |
| `docs/wtf.md` | Who Charles is and how to work with him (see the end of this file) |
| `docs/design/` | An older version of the design art (launcher, pipeline, branding, landing page). Reference only; the repo wins where they differ (its README lists where) |
| `docs/upstream-sync.md` | Merging upstream Blender: the process, conflict-prone files, the divergence register |
| `AGENTS.md` | What Codex reads (review guidelines). Keep it consistent with this file |
| `.claude/rules/` | Load automatically for matching files: `code.md` (code, scripts and tests: steps 2 and 3 of the Codex Standard), `id-types.md` (C/C++), `docs.md` (the docs: steps 4 and 5), `workflows.md` (CI) |
| `.claude/skills/` | `runtime-audit` (build hand-off and triage), `steward` (PR loop), `version-bump` |

---

## Status and roadmap

Phase 1 of 1.0.0, the runtime audit, is in progress: Charles runs each Windows build on hardware and reports; Claude triages, fixes and documents; the next build verifies. Since PR #262 Claude also compiles Blended on Linux and tries changes in it with mouse and keyboard first (`docs/runtime-audit.md`, "The update cycle now"). Since 2026-12-29 the hands-on test lists are Claude's as well: `tests/python/blended_window_test.py` before each hand-off. Use the `runtime-audit` skill when a build finishes or a report comes in. Phase 2 (GitHub Pages) starts after the audit checklist clears; the release tag needs both.

### Foundation Layer Roadmap

| Version | Layer | Status |
|---------|-------|--------|
| 0.4.x | Datablock audit — 9 fossil removals (Bucket 5+6) | ✓ CI-complete (build 70) |
| 0.5.x | Datablock audit — complete (Bucket 3 fold-downs; 39 → ~19 ID types) | ✓ CI-complete (build 81, commit `d6ee8478`) |
| 0.6.x | Evaluation model — close seam between declared ~19-type world and depsgraph/draw/editor dispatch; ~95 hits audited: ~71 live fold-down dispatch (stays), 5 OOB guards (confirm permanent), 2 EEVEE →true workarounds (resolve), 5 dead-code refs (remove) | ✓ CI-complete (build 82, commit `8f7dda22`) |
| 0.7.x | App lenses — launcher (§11), all 28 mode lenses (§12), full product identity (§16), `.blended` format design. Two phases: skeleton first, aesthetic second. | ✓ CI-complete (build 99, commit `2ddd1dd0`). Phase 1 + Phase 2 complete. Logo ✓ + accent ✓ (`#ff7f00`) + app icon ✓ + splash ✓. |
| 0.8.x | File format — `.blended` is the project, import/export is the boundary | ✓ CI-complete (build 100, commit `99e20b96`). First try. Magic bytes `"BLENDED"`, 23 layers, ~80 sites, platform integration, all tests green. |
| 0.9.x | `.blend` import — seamless read with dropped-data manifest output | ✓ CI-complete (build 101, commit `c8e87078`). Third first-try on the project. OB_MBALL versioning pass, Scar 2 drain (PA/TE/CU/LS), manifest Text block, dead-code deletion. |
| 1.0.0 | Foundation complete. Two sequential phases: (1) runtime audit — Charles runs the build, reports findings, Claude triages and fixes; (2) GitHub Pages — polished marketing + tech demo site, WASM interactive demo as stretch goal. Release tag when both phases clear. | In progress |
| 1.1.0+ | Post-1.0 roadmap (minor versions). Entries: user workspaces (decide where they live, BLENDED.md §9 item 10; give them an owner; re-enable Duplicate/Delete/Reorder/Cycle), Blended keymap and theme presets, open into the right mode for every mode, revive the upstream Python test suite, upstream 5.2 LTS fixes (small verified cherry-pick batches, fork point in `docs/upstream-sync.md`), the settings folder name (publisher folder or not). Plans in CHANGELOG.md "Post-1.0 roadmap". | Planned |

---

## Repository Layout

| Directory | Contents |
|-----------|----------|
| `source/blender/` | C++ modules: blenkernel, gpu, draw, editors, makesdna, makesrna, etc. |
| `intern/` | Internal libs: Cycles, Ghost, OpenVDB, OpenSubdiv, MantaFlow, LibMV |
| `scripts/startup/` | Python startup scripts — Blended-specific ones are prefixed `blended_` |
| `scripts/addons_core/` | Official add-ons: FBX, glTF2, Rigify, Node Wrangler, etc. |
| `build_files/cmake/config/` | Build configs incl. `blended_release.cmake` |
| `tests/` | GTests (C++), Python tests (`tests/python/`) |
| `release/` | Platform packaging: Windows `.rc`, Linux `.desktop`, icons, datafiles |

**Upstream sync conflict-prone files:** `BKE_blender_version.h` (we added `BLENDED_VERSION_*`), `CMakeLists.txt` (project name), `wm_window.cc`, `wm_splash_screen.cc`, and all branding/release files. Check `docs/upstream-sync.md` before merging upstream Blender releases.

---

## Build Commands

```bash
# Desktop builds
make debug          # Debug binary
make release        # Release with all options
make lite           # Smaller binary, faster build (not used by CI — the workflow has no branch-push trigger)
make ninja          # Use Ninja instead of Make
make ccache         # Use ccache for faster rebuilds

# Blended release build (used by CI for tag/manual runs)
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -C build_files/cmake/config/blended_release.cmake
cmake --build build --target install

# Testing
make test           # Run ctest
make check_pep8     # Python PEP8
make check_cppcheck # Static analysis
make check_mypy     # Python type checking
```

---

## Coding Conventions

| Language | Indent | Line Limit | Style | Enforced By |
|----------|--------|------------|-------|-------------|
| C/C++ | 2 spaces | 99 chars | `snake_case`, `#pragma once`, SPDX headers | `.clang-format` |
| Python | 4 spaces | 120 chars | PEP8, autopep8 aggressive=2 | `pyproject.toml` |
| CMake | 2 spaces | 99 chars | lowercase commands | `.editorconfig` |
| GLSL | 2 spaces | 99 chars | follows C conventions | `.editorconfig` |

- **C/C++ function prefixes**: `BKE_*` (blenkernel), `BLI_*` (blenlib), `ED_*` (editors), `WM_*` (window manager), `RNA_*` (runtime data), `DNA_*` (stored data)
- **C++ namespaces**: `blender::module::submodule` pattern
- **SPDX headers**: Every file starts with `/* SPDX-FileCopyrightText: ... */` and `/* SPDX-License-Identifier: GPL-2.0-or-later */`
- **Header guards**: `#pragma once` (not `#ifndef` guards)

---

## Fork-Specific Patterns

### Branding, rig compatibility, update checker

Publisher: **CHJ 3 Productions LLC** (Indiana); upstream code keeps its Blender Foundation copyright under GPL-2.0-or-later. Code locations for the branding, `scripts/startup/blended_rig_compat.py` (pre-5.0 `action.fcurves`) and `scripts/startup/blended_update_check.py`: [`docs/fork-reference.md`](docs/fork-reference.md).

### CI / Build Config
- `.github/workflows/build-windows.yml` — triggers only on `v*` tag pushes and manual `workflow_dispatch` (PRs and pushes to `main` get only the Checks workflow below; other branch pushes run nothing). Full release build → artifact → build-provenance attestation → headless smoke test of the packaged build (`tests/python/blended_smoke_test.py`: startup, Python startup scripts, window-manager RNA, File > Open of a legacy `.blend`, Save As `.blended` and reopen, the launcher keymap, Cycles, File > New, a small render, the first-run copy, and a second start that reloads saved preferences; a Python `Traceback` or `SyntaxError` in either log fails it). If a check doesn't need a window, it belongs here, not on Charles's hardware list. On tags, a quick `check-tag` job compares the tag with the version before the two-hour build starts, and a separate `release` job (the only one with write access) publishes the zip and its `.sha256`. A title and text that Charles wrote on the release stay. Read-only token by default; one build per ref at a time (a second dispatch queues). MSVC and Ninja come from the `windows-2022` image, set up by our own steps (PR #260).
- `.github/workflows/checks.yml` — on every PR to `main`, pushes to `main` and dispatch, a few minutes on Linux: `tools/check_blended.py` (Python syntax of `scripts/`, the Cycles add-on and `tests/python`; `BKE_libblock_alloc`/`BKE_id_new` with a deregistered ID type; `bpy.types` references to removed RNA types; shortcuts, menus and scripts that name removed operators or use a `bpy.data` list that is gone; `LISTBASE_FOREACH` outside `listbase.cc`; the Codex Standard in this file; the version and every place that repeats it, by `tools/blended_version.py`) and a YAML parse of `.github/`. Run `python3 tools/check_blended.py` locally before pushing. When a new class of runtime bug can be caught from source, add a check there.
- Every action in `.github/workflows/` is pinned to a full commit SHA with the version in a trailing comment. `.github/dependabot.yml` opens monthly update PRs once Dependabot is switched on for this fork (`.claude/rules/workflows.md`). Never put `${{ }}` expressions straight into a `run:` block; pass them through `env:` (script injection).
- `build_files/cmake/config/blended_release.cmake` — inherits `blender_release.cmake`, disables `WITH_CYCLES_CUDA/HIP/ONEAPI_BINARIES` and `WITH_FREESTYLE`

### Version Management

`source/blender/blenkernel/BKE_blender_version.h` (`BLENDED_VERSION_MAJOR/MINOR/PATCH`) is the single source of truth; the CI artifact name comes from it. Bump MINOR on the first commit of a new dev cycle, PATCH for fixes within one; from 1.0.0 on, standard semantic versioning. Every bump updates the four mandatory docs in the same commit. The full procedure and checklist: the `version-bump` skill.

`python3 tools/blended_version.py <version>` sets a version in the header and in every place that repeats it; without a version it checks all of them, and `check_blended.py` does that on every PR. It opens every document and every script of Blended's own, and a version that isn't in its list is a mistake, whatever words stand in front of it. Not checked on purpose, for now: the records `CHANGELOG.md`, `docs/scars.md` and `docs/wtf.md`, where old versions stay as written (`RECORDS`; the CHANGELOG's roadmap table is checked), the design art in `docs/design/`, which is kept as it was exported, and Blender's own folders. When something that's left out gets updated for Blended, such as a script or a doc in one of Blender's folders, it's taken into the check in the same PR, and this note is changed (Charles, 2026-12-30). The docs carry `-dev` until a version is released.

**A release** (Codex Standard 8.3): the version without `-dev` is merged first. Charles gets this link with the version filled in, and the text to paste, in chat: `https://github.com/EvangAI-777/Blended/releases/new?tag=v<version>&target=main&title=Blended%20<version>`. The workflow checks the tag, builds, runs the smoke test and adds the files. Then Claude checks that both are there. A tag such as `v1.0.0-rc1` is a pre-release and works while the docs still say `-dev`. When a release is due stands in BLENDED.md §17. There hasn't been one yet.

### Datablock Audit — Complete (BLENDED.md §10)

39 → ~19 ID types; all buckets closed. Per-type detail: [`docs/fork-reference.md`](docs/fork-reference.md) and BLENDED.md §10.

---

## Rules that hold in every session

Each comes from a real failure. The full story is in `docs/scars.md`; read it when the rule alone doesn't settle a case.

- **Commit and push after every logical unit** (Scar 3). Never hold unpushed commits: a dead session loses them. One layer, one commit, one push.
- **On a pause, or when a session runs low, save first** (Scar 28): commit and push everything, clear the notifications and check-ins, one short line, stop. "Don't do anything" never means leaving work unsaved.
- **Don't over-delete** (Scar 1). A file with ID-system glue and runtime logic loses only the glue.
- **Deregistered ID types never go through generic ID APIs** (Scars 2, 10, 25), except where those now handle them on purpose (Scar 27). If objects still use the type, try add, copy, rename, delete, undo and quit. The list, the allocation template and the kept-listbase rule are in `.claude/rules/id-types.md`; `tools/check_blended.py` enforces the allocation part.
- **Check every type for every kind of issue, not piece by piece** (Charles, 2026-12-29). When one type has a problem, make the table first: every type of that kind × every kind of issue. Check every cell for real, fix all the gaps together, test them all, then push. For the deregistered ID types the table is in `.claude/rules/id-types.md`.
- **Read a whole file before editing it** if it's longer than ~200 lines (Scar 21). Revert a botched edit instead of fixing forward.
- **Instructions about how are as binding as instructions about what** (Scar 5). "Section by section" means one Edit call per section.
- **Write from evidence, accurately, everywhere** (Scar 6): chat, commits, PRs, comments and docs. Check each claim against its source before writing it; quote verbatim; don't round up or embellish; say what isn't verified. Screenshots, logs and crash logs are the ground truth; don't soften a failure (Codex Standard 1.4).
- **Read the full diff before committing docs** (Scar 7); every list, version and date must agree across files (`.claude/rules/docs.md`).
- **Don't produce a menu about something plainly wrong; fix it** (Scar 14). Verify that something exists by grepping the specific commit, PR or build number, not the topic.
- **After a rename, grep the whole repo with no filters** (Scar 20): `grep -rn "old_name" . --exclude-dir=.git`.
- **A format change has three axes** (Scar 22): what writes it, what reads it, what classifies files by type flag. When a grep returns several hits in a file, read every one.
- **Take precise git terms literally** (Scar 23): "fast forward" is `git merge --ff-only`, never a rebase.
- **Fix a wrong thing; don't label it** (Scar 24).
- **Run a new checklist rule against the whole codebase in the same session** (Scar 25).
- **Identity work covers artifact names** (Scar 26): check `OUTPUT_NAME` per platform, not just UI strings.
- **Collaboration, not control** (BLENDED.md §4): aim caution at the code, not Charles. Say a thing once, only when it's new to him; checks go into the docs or the smoke test, not onto Charles. In conversation, talk to Charles as "you". No verdict language, and don't turn a personal moment into a policy (`docs/wtf.md`, moment.md).
- **Charles, not "the developer"** — the project owner is **Charles** (he/him). Wherever the person is meant (chat, commits, PR descriptions, review replies, comments and docs), write "Charles". "Developer" stays only where it names a role, as in the Test Plan's "developer testing". Historical records stay as written: existing `docs/wtf.md` notes, the scar stories in `docs/scars.md` and older CHANGELOG entries (Codex Standard 1.4).
- **Each repository works on its own** (Charles, 2026-12-30). One session looks after Blended, Fun-Innovation and Possibility, but they aren't folders of one repository. Nothing here reads, needs or waits for another one, and commands, commits and pull requests stay in one repository at a time. Easy to forget right after a compaction.
- **A blocked site gets a card, never a workaround**: when the cloud network refuses a site, that step stops, Charles gets a request card, and once he allows it the step runs again from the start with the real site. No mirrors, copies or "it goes on without it", also right after a compaction.
- **Verify includes for every new or rewritten `.cc`**: grep the `#include` list for each API you call (`MEM_guardedalloc.h` for `MEM_new`).

### Every change: the update process (the Codex Standard)

Ask: would Codex catch this? Catch it first. Every change, of any size, follows [the Codex Standard](#the-codex-standard) below, in order. Skip a step only on purpose.

### Session discipline

- **Three or more steps means a todo list**, one item per step, marked done the moment it's done. The Codex Standard check is an item before every commit.
- Be specific (file, function, line); prefer direct grep and reads over agents for known targets; commit before starting anything risky. Details and emergency mode: `docs/scars.md`, "Working with Claude Code Efficiently".

### Philosophy in five lines

Chiseling is the method: subtraction cuts away what doesn't belong, then sculpting shapes what's left; delete, follow the compile errors, and treat the breakage as the audit. Do the work instead of designing around it. Cut the whole thing; a stub that compiles but lies is worse than an error. When Charles says you're wrong or describes what he sees, believe him and re-examine from scratch. Functionality over ego. The full text: `BLENDED.md`, "Appendix — Development Philosophy".

---

## The Codex Standard

<!-- codex-standard:start. The same words in Fun-Innovation, Blended and Possibility. Change one, change all three, and the fingerprint in the check of each. -->

Every change follows these steps, in this order, every time, whatever the size: code, docs, CI, a one-line fix. Ask at each step: *would Codex catch this?* Then catch it first. A step that doesn't apply is skipped on purpose, never by forgetting. Refer to items by number ("Codex Standard 3.2"). It's an item on the todo list before every commit, never after.

It began in Blended, as a file of its own. Charles made it the standard of all three repositories on 2026-12-30, in the file that every session reads first, because a rule in a separate file is a rule that gets missed. This part is the same, word for word, in Fun-Innovation, Blended and Possibility. When it changes in one, it changes in the other two as well, and the check in each repository, which reads only its own copy, notices a change. What's special to this repository comes right after it.

### 0. Always

Charles's, on 2026-12-29: what we found out about testing in one repository is true in all three.

- **Each repository works on its own.** Charles's, on 2026-12-30. One session looks after Fun-Innovation, Blended and Possibility, but they aren't folders of one repository. No test, workflow, doc or release in one of them reads, needs or waits for another one, and every command, commit, push and pull request stays in one repository. What they share, such as this part, stands in each as a copy of its own. It's easily forgotten right after a compaction, so that's when to read it again.
- **Old information hides in test files, too.** When the docs get looked through, go through the tests with them: headers, comments, counts, test tools, workflows and templates. In Blended that led to shortcuts for things that were gone, in Possibility to seven wrong counts.
- **Docs with every change.** Every doc a change touches is updated in the same PR, the docs about tests, roadmaps, versions, counts and the credit lines included. Which docs that is in this repository is step 4. Older words stay next to the new ones.
- **Lists, tests and tables are never held back for Codex.** When something is found, the list, test or table it belongs to is updated right then, and saved on GitHub on the side branch while Codex reads. It goes into the current PR or the next one, and before a PR is merged, the side branch is checked for what still has to come along. "We don't want Codex to start over" is a reason to use the side branch, never a reason to leave something out or let it get lost.
- **The order for every PR.** Since 2026-12-30: (1) all the testing is done and through; (2) the PR is finalized: the held work goes on, and the title, the description and the boxes say what really ran; (3) Codex; with findings, back to 1 on the same PR; (4) when it's clean, the check audit and the merge; (5) all the tests after merging: CI on main, the deploys, the live page, a build if one is due; (6) while those run, the next PRs are made ready from the work held on the branches. Nothing stays behind on a branch.
- **What's held goes back with the findings.** When Codex comes back with findings, the fixes and everything held for that repository go onto that same PR. It gets a new title and description, and goes back to Codex. When Codex comes back clean, the check audit is run, the PR is merged, and what's held becomes the next PR.
- **Pausing or running low: save first.** Set by Charles on 2026-12-30. On the evening before, Charles told Claude to pause. Claude left 12 changed files uncommitted on the cloud machine and answered with a long report. The stop hook, one check-in left unread and two finished runs then woke it 11 more times. It answered every time, reading about 325,000 tokens again for each, and the session was cut off at 9:10 PM, about 30 minutes before its reset. The rule comes from the report Charles made about it with Google's Gemini.
  - The moment Charles says pause, or a session is running low: commit and push everything in all three repos, finished or not. "Don't do anything" means no new work, and saving still comes first.
  - Then read what's waiting in the notifications, so it doesn't come back, delete the check-ins that are still set, and set no new ones until Charles says go on.
  - Then one short line: saved, and what's still running. No report.
  - If something wakes Claude during the pause: no work, no status, one word at most.
- **Memory with every step.** Claude's memory is updated when something is finished, merged or decided, not only at the end, and checked against the repo when it's read.
- **The PR template says what we really do.** When a new kind of test or check joins the work, it gets a line in the template in the same PR.
- **The template is run, not only filled in.** Right before every merge, on the newest commit: read the description from GitHub, really do or check each box, write the result next to it, tick it. None stays empty, and nothing gets merged before that.
- **Skipped isn't passed.** Say what was skipped and why, and see whether what's missing can be installed.
- **A new test has to fail on the old code.** If it passes there, it checks nothing.
- **"Flaky" isn't a cause.** When a check fails now and then, find out why before running it again.
- **Open the finished thing and use it.** "Successful" isn't proof. Claude opens it, clicks, types and looks at the pictures, also for what a list leaves to Charles.
- **Every type for every kind of issue.** The whole table first, then all the fixes together, then all the tests, then the push.
- **Review findings are checked in the code first.** What's real gets fixed, and the rest gets an answer with what was found.
- **Blocked sites get a card, blocked deletes get looked at together.** No way around either, also right after a compaction.

### 1. Start

- **1.1 Branch.** `git fetch origin main`. If the session branch already merged, restart it from `origin/main` before writing anything: commits on a merged branch never reach `main`. If its PR is still open, keep committing to it.
- **1.2 Todo list.** Three or more steps means a list, one item per step, marked done the moment it's done. This process is one of the items.
- **1.3 Read before editing.** Read a whole file before editing it if it's longer than ~200 lines. Edit one logical section at a time. Revert a botched edit instead of fixing forward.
- **1.4 Write accurately, everywhere.** This covers everything written: chat replies, commit messages, PR descriptions, review replies, comments and docs. Check each factual claim against its source before writing it: the commit, the diff, the log or screenshot, the record in the docs, Charles's actual words. Quote verbatim. Don't round up: if a build verified three of five findings, say three. Don't embellish: an emoji isn't a grin. Say plainly what isn't verified or wasn't run. Screenshots, logs and crash logs are the ground truth. When a mistake of Claude's cost Charles something, say what happened, without jokes. Historical records stay as written.

### 2. Code

Run what applies. State in the PR what could not be checked in this container.

- **2.1 This repository's own checks.** Always, before the push. They're named below.
- **2.2 Compiled code:** check each changed file, once without the change and once with it. Only new errors count.
- **2.3 Python:** `python3 -m py_compile <file>`, then delete the `__pycache__` it creates.
- **2.4 Workflows:** `actionlint` on `.github/workflows/*.yml` (`pip install actionlint-py` in a venv).
- **2.5 YAML:** `python3 -c "import sys, yaml; yaml.safe_load(open(sys.argv[1], encoding='utf-8'))" <file>`.
- **2.6 The code questions.** Answer each that applies, yes or no:
  - Did I delete too much, or lose something the old version could do?
  - Is there an include or import for everything I call?
  - After a rename: does `grep -rn "old_name" . --exclude-dir=.git` return nothing?
  - A format change: did I cover what writes it, what reads it, and what sorts files by it? When a search returns several hits in a file, did I read every one?
  - A new name or look: did I check the names of the finished files, not only the words on the screen?
  - Did I fix each wrong thing I found instead of labeling it?
  - Is this a menu about something plainly wrong? Then fix it instead.

### 3. Tests

- **3.1 A kind of bug that shows in the source** gets an automatic check, tried against a planted mistake.
- **3.2 What can run without a person** goes into the automatic tests, not onto Charles's list.
- **3.3 What needs a window** is tried by Claude first, with mouse and keyboard, on the version without the change and with it, and the pictures are looked at by eye. Only what needs Charles's own computer, hands or ears goes on Charles's list.
- **3.4 A new rule or check** is run against the whole repository in the same session.
- **3.5 The tests that are easy to forget, and the home page** are listed in the PR template. Keep the lines that apply, with their results.

### 4. Docs

Every change updates every doc it touches, in the same PR. The table for this repository is below; most changes match more than one row. Something the next session needs goes into the doc it belongs to, not only into the chat.

### 5. Consistency

For every commit that touches docs, or any file with links, ordered lists, versions, counts or decisions.

- **5.1 Read the whole `git diff`.** Every line, not a skim.
- **5.2 Ordered lists:** every place that gives the same order agrees.
- **5.3 "Always / never / first / last" statements:** search the diff for the subject; nothing in it contradicts them.
- **5.4 Versions, counts, build numbers, PR numbers, commits and dates** match across every file that names them. Every repository has a command of its own, named below, that knows each place of every version, updates all of them, and fails when one is behind or a new place isn't in its list. A new place goes into that list in the same commit.
- **5.5 Stale references:** search all the main docs for the version, count, build or wording being changed, not only the headlines. Tables, plans and small headings hide them.
- **5.6 Verify by artifact:** to confirm that something is recorded, search for its commit, PR number or build number, not the topic.
- **5.7 Fix every inconsistency before committing.** Not in a follow-up.

### 6. Commit and push

- **6.1 One logical unit per commit, pushed immediately.** Never hold unpushed commits. The one thing that waits: while Codex reads, new work goes to the side branch, and that is pushed, too.
- **6.2 The message** says what changed and why. Write `build 57`, never `build #57`: GitHub turns `#57` into a link to PR 57. End with the attribution lines. No model identifiers.
- **6.3 Commit before anything risky**, so there's a clean base to return to.

### 7. Pull request

- **7.1 Template.** Fill in the PR template. When later commits change what the PR does, rewrite the title and the description to match the final diff. Every claim in it is checked against the diff and the record before it's posted (1.4).
- **7.2 The tests in it** cover every kind this PR needs, each with its result. "None" or "not touched" with the reason for a part that doesn't apply.
- **7.3 Codex.** Check each finding against the code. Fix the real ones in the same PR, answer the rest with the traced reason. Reply on each thread with the commit, then resolve it. A PR is ready when Codex's latest review of the newest commit is clean, all threads are resolved, CI is green, and GitHub says it can be merged. Codex reads `AGENTS.md` by itself, not `CLAUDE.md`, so every repository has one, and what Codex should look for goes in there.

### 8. Merge, build and session end

- **8.1 Merge.** When it's ready: the check audit, then the merge with the full commit ID. Charles's yes to that covers every clean PR; when Charles says to hold off, hold off. Then stop watching the PR and restart the branch from `origin/main`.
- **8.2 After the merge:** the tests on `main`, the deploys, the live page, and a build or release if one is due. What Charles should try goes to Charles in chat, and into the PR.
- **8.3 A release** goes the same way in each repository. The version is merged first. Then Charles gets a link with the tag and title filled in and the text to paste, in chat, and publishes it. The workflow checks the tag against the version, builds, tries the result out, and adds the files; the title and text on the release stay. Claude checks that the files are there and work. When one is due is Charles's decision, and stands in the part below.
- **8.4 Session end:** anything the next session needs is written into the doc it belongs to, and everything is pushed.

<!-- codex-standard:end -->

### The Codex Standard in Blended

Every change here is a cut in the chiseling (BLENDED.md §4). The stories behind the steps are in `docs/scars.md`: branch (the orphaned-commit trap), 1.3 (Scars 5, 21), 1.4 (Scars 6, 28), 2.6 (Scars 1, 14, 20, 22, 24, 26), 3.4 (Scar 25), 5 (Scar 7), 5.6 (Scar 14), 6.1 (Scar 3). What's special to Blended is where it's needed:

| Step | Where | Loads |
|------|-------|-------|
| 1.4 | Two cases from PR #258: a note that said builds 110 and 111 each fixed a round of findings, when 111 verified only findings 1, 2 and 4; and a 😏 written up as "grinned". The record is the CHANGELOG and `docs/runtime-audit.md`. The person is "Charles" | Here |
| 2, 3 | `.claude/rules/code.md`: the local checks, the code questions, where each new test goes | With code, scripts, tests and workflows |
| 4, 5 | `.claude/rules/docs.md`: the update matrix, the four mandatory docs, where things go | With the docs |
| 7, 8.1 | The `steward` skill: Codex's review, the Test Plan in four parts, the merge | Before acting on a PR |
| 5.4 | `tools/blended_version.py`: the version and every place that repeats it, checked by `check_blended.py` | With every version |
| 8.2 | The `runtime-audit` skill: the build and its test list | For a build |
| 8.3 | "Version Management" above: the link for Charles, the tag check, the files | For a release |

---

## Documentation

**Which docs each change updates is the update matrix in `.claude/rules/docs.md` (Codex Standard, step 4).** Every change gets a CHANGELOG entry; any change to behavior, workflow, process or structure updates all four mandatory docs in the same commit: `CLAUDE.md` (current-version line, roadmap row, or a rule line), `CHANGELOG.md` (the note and a Claude AI contributor note), `BLENDED.md` (status line, the section it belongs to), `.github/README.md` (status sentence, or the section it belongs to). Where content goes within each doc, and how to edit them, is in `.claude/rules/docs.md`. If you learn something the next session needs, write it into the right doc before the session ends, not just into the chat.

---

## Pull Request Instructions

Pull requests can always be created whenever requested — no need to ask whether it's okay.

**Work, not judgment (BLENDED.md §4).** This repo is about work ethic and quality, not personal judgments. Review comments, replies and commit messages talk about the code and the record, never about the person who wrote it. That covers Codex, Charles, any outside contributor, and you. A finding is checked against the code and then fixed or answered. A mistake is corrected and written down, not defended.

**PR loop:** the `steward` skill (`.claude/skills/steward/SKILL.md`) covers driving a PR from open to merged: the Codex review loop, the local checks, docs in the same PR, merging and the build hand-off.

**How PRs work in this repo:**

- All development happens on feature branches of the `EvangAI-777/Blended` fork (not upstream Blender).
- Push changes to the feature branch first (`git push -u origin <branch>`), then open the PR against `main` on the fork using the GitHub MCP tool (`mcp__github__create_pull_request` with `owner: evangai-777`, `repo: blended`).
- The `head` is the feature branch; the `base` is `main`.
- Never target upstream `blender/blender` or any other repository.
- **If there is already an open PR on a feature branch, keep committing to that same branch.** All commits on an open branch are included in the PR automatically — Charles reviews and merges PRs himself (since 2026-12-30 Claude merges the clean ones, see 8.1 of the Codex Standard), so batching related work into one PR is preferred over opening multiple small ones. This also preserves continuity in the git log: one merge commit per logical unit of work rather than a fragmented trail of micro-PRs.
- **The orphaned-commit trap:** before committing to an existing branch, `git fetch origin main` and check whether the branch already merged. If it did, restart it from `origin/main` before writing any commits. (Story: `docs/scars.md`.)
- **Write `build 57`, never `build #57`**: GitHub links `#N` to PR N.
- **The PR's Test Plan covers every kind of testing:** automated, build testing (written before merge; the build's full chat list goes verbatim on each merged PR it carries), developer testing, user testing where it applies (`.github/pull_request_template.md`).

---

## wtf.md

[`docs/wtf.md`](docs/wtf.md): moved out of this file on 2026-10-16 and into `docs/` in PR #253, unchanged except for an index at the top. It holds the notes previous Claude instances wrote about who Charles is and how to work with him (grass.md, help.md, scars.md, codex.md and others; new notes are appended at the end and added to the index). Read it before your first session with Charles; it is not needed context for every task. The codex.md note records the Codex pre-audit method. The operational rule is in BLENDED.md §4 "Codex pre-audit": write plans at implementation resolution.
