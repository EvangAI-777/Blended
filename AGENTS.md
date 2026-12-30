# AGENTS.md — Blended

Instructions for coding agents other than Claude Code, Codex code review in particular. Claude
Code reads `CLAUDE.md` instead; the two say the same things where they overlap.

## What this repository is

Blended is a fork of Blender 5.2 (GPL-2.0-or-later), published by CHJ 3 Productions LLC, being
chiseled: upstream Blender is the marble and Charles is the chiseler (`BLENDED.md` §4,
"Chiseling"). The method is **subtraction**: Blender features that don't belong are removed completely, and the
compile errors are followed to every dependent site. `BLENDED.md` is the design authority. It
records what was removed and why (§10, the datablock audit: 39 → ~19 ID types), and its decisions
are locked: don't propose restoring something it removed.

**"Charles" is the project owner** (CHJ 3 Productions LLC; he/him). The docs use "Charles" where they used to say "the developer"; that's intentional, not an inconsistency. "Developer" stays only as a role name, such as "developer testing". Older CHANGELOG entries, the `docs/wtf.md` notes and the scar stories in `docs/scars.md` keep "the developer" as historical records.

Built with Claude (Anthropic) as implementation partner and Codex (OpenAI) as reviewer of every pull request, across the whole project, not a version range (`BLENDED.md` §4, "Built with Claude and Codex").

Status: 1.0.0-dev, Phase 1 runtime audit. Charles runs each Windows CI build on hardware
and reports; fixes go in through pull requests. Claude tries each build's
hands-on list on Linux first, in a real window (`tests/python/blended_window_test.py`). The same test and the import test
run on every successful Windows build, a release's included (`.github/workflows/test-windows-build.yml`). `docs/runtime-audit.md` lists known runtime
behavior (Categories A–D). Check it before reporting expected behavior as a bug.

## Map

| Path | What it is |
|------|------------|
| `BLENDED.md` | Design authority and locked decisions |
| `CLAUDE.md` | Operational rules for AI sessions (conventions, CI, PR loop), and the Codex Standard |
| `CHANGELOG.md` | Release record and per-session detail |
| `docs/runtime-audit.md` | Runtime audit protocol, known behavior, build findings |
| `docs/scars.md` | Past failures and the rules they produced |
| `docs/upstream-sync.md` | Merging upstream Blender; the divergence register |
| `.claude/rules/` | File-scoped rules (code and tests, C++ ID types, docs, CI) |
| `tools/check_blended.py` | Fast source checks, run on every PR |
| `tools/blended_version.py` | Blended's version and every place that repeats it: checks them, sets a new one everywhere, checks a release tag |
| `tools/list_removed.py` | What a change took out of the interface although Blended still has it; run before a PR that removes something |
| `tools/compare_with_blender.py` | Runs a real Blender and Blended next to each other and lists the differences |
| `docs/design/` | An older version of the design art: reference, not the spec; its README lists where it differs from the repo. The art is kept unedited on purpose and the README's list is known to be incomplete, so don't file individual differences between the art and the spec as findings. Do flag the README if it's wrong about something it does say |

## Conventions

C/C++: 2-space indent, 99 columns, `snake_case`, `#pragma once`, SPDX headers, `blender::`
namespaces, `BKE_`/`BLI_`/`ED_`/`WM_`/`RNA_`/`DNA_` prefixes. Python: PEP 8, 120 columns.
Run `python3 tools/check_blended.py` before pushing.

## Review guidelines

Judge the change, not the author. This repo is about work ethic and quality, not personal
judgments (`BLENDED.md` §4, "Work, not judgment").

Check these first. Each comes from a real failure, most of them bugs that shipped in a build:

1. **Deregistered ID types** (`.claude/rules/id-types.md`). These codes have no `IDTypeInfo`:
   `ID_SCR_LEGACY`, `ID_WM_LEGACY`, `ID_WS_LEGACY`, `ID_PA`, `ID_GD_LEGACY`, `ID_LS`, `ID_MB`,
   `ID_TE`, `ID_CU_LEGACY`, `ID_CF`, `ID_LP`, `ID_PAL`, `ID_LT`, `ID_MSK`, `ID_VF`, `ID_BR`. Any
   generic ID API that goes through the type info fails or crashes for them: `BKE_libblock_alloc`,
   `BKE_id_new`, `BKE_id_new_nomain`, `BKE_id_new_name_validate` (namemap index -1),
   `BKE_id_copy`, `BKE_id_free` (except screens), `IDRemapper::add`. Flag any such call reachable
   with one of these types. Since PR #262 some of these handle them on purpose: names, copy, free and
   remap work for the eleven types with a `DeregisteredIDType` (`BKE_idtype.hh`). Allocation still
   doesn't. The table in `.claude/rules/id-types.md` says where each step is handled; a step or a type
   missing from it is a finding, and so is a loop without `ALL` where every type has to be reached.
2. **`Main` listbases of removed types stay.** `bmain->screens`, `bmain->wm`, `bmain->curves` and
   the other non-indexed listbases are kept and routed by `which_libbase`. Removing one, or adding
   it to `BKE_main_lists_get`, is a regression.
3. **Removed Python types.** `bpy.types.MetaBall`, `Speaker`, `PaintCurve`, `CacheFile` and the
   removed `bpy.data` collections (for example `bpy.data.workspaces`, `bpy.data.curves`) don't
   exist. One error in `scripts/startup/bl_ui` stops the whole UI from loading.
4. **Keymaps.** An item a Blended editor adds in C must also be in
   `scripts/presets/keyconfig/keymap_data/blender_default.py`, or the default keyconfig wipes it.
5. **File format.** `.blended` is the native format; `.blend` is read-only import. A file-type
   change touches three paths: what writes the format, what reads it, and what classifies files by
   `FILE_TYPE_BLENDER` / `FILE_TYPE_BLENDED`. Check all three.
6. **Documentation consistency.** A change that alters behavior updates `CLAUDE.md`,
   `CHANGELOG.md`, `BLENDED.md` and `.github/README.md` in the same PR. Within a PR, ordered lists,
   version numbers, dates, build numbers and commit hashes must agree across files. Dates come from
   the CHANGELOG version headings; the project began in spring 2026. A new place with the version is in the
   list in `tools/blended_version.py`, and a version is set with that script, not by hand. It opens every
   document to look for more.
7. **Accuracy.** A claim in a doc, comment, commit message or PR description that the record
   contradicts (the diff, the CHANGELOG, `docs/runtime-audit.md`, a quoted source) is a finding,
   even with no code change (Codex Standard 1.4, in `CLAUDE.md`).
8. **Workflows** (`.github/workflows/`). Actions pinned to full commit SHAs; no `${{ }}`
   expressions inside `run:` scripts (pass them through `env:`); least-privilege `permissions`.
9. **Every type for every kind of issue.** When a finding holds for one ID type, editor or file kind,
   name the others it holds for, too. `tests/python/blended_id_types_test.py` is the table for the ID types.
10. **Cuts and renames.** A file with ID-system glue and runtime logic loses only the glue. After a
   rename or a removal nothing still names the old thing: scripts, menus, shortcuts, tests and docs. A
   new or rewritten `.cc` includes what it calls (`MEM_guardedalloc.h` for `MEM_new`).
11. **Taken over from upstream.** The change is in `docs/upstream-sync.md` (the divergence register and
   the last commit taken over), and nothing comes back that `BLENDED.md` removed.
12. **Tests.** A new check fails on the old code. None is skipped or weakened to get green.
13. **This repository works on its own.** A test, workflow, script, doc or release that reads, needs or
   waits for Fun-Innovation or Possibility is a finding. Naming them is fine.
14. **Releases** (`build-windows.yml`). The tag is checked before the build, only the `release` job may
   write, and a title or text that Charles wrote on the release stays.

Claude follows the Codex Standard in `CLAUDE.md` for every change, steps 0 to 8, with Blended's details in `.claude/rules/code.md` and `.claude/rules/docs.md`; a PR that skips one of its steps (for example a doc the step 4 update matrix requires) is a finding. Its shared part has the same words in Fun-Innovation, Blended and Possibility; changing it in only one is a finding, too. Each repository gets the change in a pull request of its own, so for a short while one can be ahead of the others: the pull request says so, and that isn't a finding. What only Blended needs stands right after the shared part.

The check of the Codex Standard only reads this repository's own `CLAUDE.md`. Every repository works on its
own, and nothing here depends on another one.

Not a finding: the known gaps in `docs/runtime-audit.md`, decisions in `BLENDED.md`, plans marked as such,
and historical records that say what was true then.

A finding should name the input or call path that reaches the failure. Plans written into
`CLAUDE.md` or `docs/` at implementation detail are reviewed as if they were code.
