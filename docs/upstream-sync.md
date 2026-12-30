# Syncing with Upstream Blender

Blended is a fork of [Blender](https://www.blender.org/). This document describes
how to manually merge upstream Blender changes into Blended.

> *"Appreciate what already is."* — Development Philosophy §1, [`BLENDED.md`](../BLENDED.md) appendix
>
> Upstream Blender is the foundation we build on. Syncing is an act of
> appreciation — integrating the work of hundreds of contributors while
> preserving the Blended layer on top. Don't fight the upstream; be WITH it.

**Index**

| Part | What |
|------|------|
| [The Workflow Now](#the-workflow-now) | What a cloud session does, from "what's new upstream?" to the Windows build. Start here |
| [One-Time Setup](#one-time-setup) and [Merge Workflow](#merge-workflow) | A full merge, by hand |
| [Fork Point](#fork-point) | Where Blended left upstream, and the status |
| [Conflict-Prone Files](#conflict-prone-files) and [Divergence Register](#divergence-register) | What Blended does differently on purpose |
| [After Syncing](#after-syncing-version-bump-checklist) | Versions |
| [Cherry-Picking](#cherry-picking) and [Triage via Screenshots](#lightweight-triage-via-screenshots) | Single commits |

## The Workflow Now

Since 2026-12-30. Claude can run a real Blender and Blended next to each other, so differences are seen right away, before anything is merged. The parts further down are still true; this is the order they're used in.

### 1. See what's new

The releases are on [download.blender.org](https://download.blender.org/release/). The commits come from Blender's own site, without their files (a few seconds, about 4 MB):

```bash
git init --bare ../upstream-log && cd ../upstream-log
git remote add upstream https://projects.blender.org/blender/blender.git
git fetch --filter=tree:0 --shallow-since=2026-04-20 upstream blender-v5.2-release blender-v5.3-release
git log --no-merges --format='%h %cs %s' 03de53b7..upstream/blender-v5.2-release
```

Start from the last commit recorded under [Fork Point](#fork-point).

### 2. Compare the running programs

Unpack the newest Blender release, build Blended, and run:

```bash
python3 tools/compare_with_blender.py path/to/blender path/to/blended
```

It asks both programs what they have (operators, types and their properties, lists in `bpy.data`, add-ons, shortcuts) and lets both do the same work (every type of object and modifier, save, open again). `--full` shows every name. It runs without a window, so what's on the screen is step 5's.

### 3. Give every difference a cause

One table for all of them before anything is changed. A difference is one of these:

| Cause | What happens with it |
|-------|----------------------|
| Blended's, on purpose | It has a row in the Divergence Register. If not, it gets one |
| Upstream is newer | A candidate for step 4 |
| A gap in Blended | Into `docs/runtime-audit.md`, and fixed or left as Charles decides |
| The build | Both have to have the same parts switched on. Compare `bpy.app.build_options` first |

### 4. Take over what fits

In small, verified pieces: see [Cherry-Picking](#cherry-picking). Claude lists what fits and why, Charles picks. A fix that Blended needs is looked for in every place with the same cause, not only in the one the commit names.

### 5. Build and run it, before and after

On Linux, with `build_files/cmake/config/blended_release.cmake`, the file the Windows build uses:

| Check | What it's for |
|-------|---------------|
| `tools/check_blended.py` | Names of removed things that came back |
| `tools/blended_version.py` | The version of Blender underneath, and every doc that names it |
| `tests/python/blended_smoke_test.py` | Everyday work, and no memory left at quit |
| `tests/python/blended_id_types_test.py` | Every removed type against every kind of issue |
| `tests/python/blended_window_test.py` | The real window, with mouse and keyboard. Claude looks at the pictures. `.github/workflows/test-windows-build.yml` runs it on every successful Windows build, too |
| `tests/python/blended_import_test.py` | A real Blender writes a file for every type, Blended opens it (known gaps in `docs/runtime-audit.md`). On every successful Windows build, too |
| `tools/compare_with_blender.py` | Step 2 again: only what was meant to change has changed |

A new test has to fail on the old build.

### 6. Write it down, then the PR

The register, the last upstream commit under Fork Point, the CHANGELOG with the upstream commit IDs and authors, and the other docs (the Codex Standard in `CLAUDE.md`, steps 4 to 8). Before the merge, the check audit in the PR template is run on the newest commit. Then the Windows build, and Charles's run on real graphics hardware.

## One-Time Setup

Add the upstream Blender repository as a remote:

```bash
git remote add upstream https://projects.blender.org/blender/blender.git
```

Verify:

```bash
git remote -v
# origin    https://github.com/EvangAI-777/Blended.git (fetch)
# origin    https://github.com/EvangAI-777/Blended.git (push)
# upstream  https://projects.blender.org/blender/blender.git (fetch)
# upstream  https://projects.blender.org/blender/blender.git (push)
```

## Merge Workflow

### 1. Fetch upstream

```bash
git fetch upstream
```

### 2. Create a sync branch

```bash
git checkout main
git checkout -b sync/blender-v5.3-release
```

### 3. Merge the upstream release branch

```bash
git merge upstream/blender-v5.3-release
```

### 4. Resolve conflicts

See the "Conflict-Prone Files" section below for guidance on each file.

### 5. Update library submodules

```bash
python build_files/utils/make_update.py
```

### 6. Build and test

Verify the build succeeds and Blended-specific features still work:

- `tests/python/blended_smoke_test.py` passes and Blended quits without "Not freed memory blocks" (PR #262)
- Window title shows "Blended 0.x.x" (1.x.x since 1.0.0)
- Splash screen shows "Blended" name and tagline (since the Launcher took its place: the Launcher opens at the start, and the About dialog has the name and tagline)
- `blended_rig_compat.py` loads — pre-5.0 Rigify rigs can access `action.fcurves`
- Update checker starts background thread on `load_post`

### 7. Open a PR

Push your sync branch and open a pull request against `main` for review.

## Fork Point

Blended forked from upstream `main` at `03de53b7` (2026-04-23, Blender 5.2 alpha), the last upstream commit before Blended's own history. It is an ancestor of upstream `blender-v5.2-release`. No upstream commits have been merged or cherry-picked since. When some are, record the last one here.

Status on 2026-12-29: still no upstream merge. Upstream has released Blender 5.2.6 LTS and 5.3.1 since the fork point. The first merge has the Divergence Register below to go by; PR #262 added a row for the generic ID code, where conflicts are the most likely to matter.

Status on 2026-12-30: still no upstream merge. Since the fork point, `blender-v5.2-release` has 2,374 commits, 1,436 of them fixes by their title (up to 5.2.6, `7ff2de0b`); `blender-v5.3-release` has 5,325, 2,689 of them fixes.

Cloud sessions use `projects.blender.org` directly, as in the setup above; Charles allowed it and `download.blender.org` in his cloud environment on 2026-12-29. The prebuilt Linux libraries and the Git LFS files come from there too. (Until then this section sent cloud sessions to a GitHub mirror, because the site was blocked. That detour is gone.)

### What can be tried before a merge now

When this document was written, a merge or cherry-pick could only be read, sent to CI and then run by Charles. A cloud session can now do more of it before Charles sees a build:

1. Compile Blended on Linux with the release configuration, with and without the upstream change. The first compile was 7,059 steps; after that only the changed files are compiled. (Correction, 2026-12-30: that build was optimized, but had Blender's small `blender_lite.cmake` set of parts, without sound, USD, Alembic, OpenVDB, Remesh or OpenSubdiv. `tools/compare_with_blender.py` showed it. The real release configuration is 8,138 steps.)
2. Run `tests/python/blended_smoke_test.py` in both builds and compare them.
3. Open both and try the changed part with real mouse clicks and key presses on a virtual screen. `tests/python/blended_window_test.py` does the standard round, and `tests/python/blended_id_types_test.py` checks every removed type in every step.

Done this way so far: PR #262 (memory at quit, undo, text, lattices, New Main Window), which is Blended's own change. No upstream change has gone through it yet. Windows and real graphics hardware still need the Windows build and Charles's run.

## Conflict-Prone Files

These files are modified by Blended and will likely conflict on upstream merges.
For each, keep the Blended additions and integrate new upstream changes around them.

| File | Blended Changes |
|------|-----------------|
| `source/blender/blenkernel/BKE_blender_version.h` | `BLENDED_VERSION_MAJOR/MINOR/PATCH` defines, `BKE_blended_version_string()` declaration |
| `source/blender/blenkernel/intern/blender.cc` | `blended_version_string` buffer, `BKE_blended_version_string()` implementation, `blender_version_init()` call |
| `source/blender/windowmanager/intern/wm_window.cc` | Fallback title `"Blended"`, title suffix uses `BKE_blended_version_string()` |
| `source/blender/windowmanager/intern/wm_splash_screen.cc` | Splash version label, about dialog name/description, tagline `"Blender, simplified."` |
| `CMakeLists.txt` | `project(Blended)` at line ~81 |
| `build_files/cmake/config/blended_release.cmake` | Blended-only file — won't conflict, just preserve |
| `scripts/startup/blended_rig_compat.py` | Blended-only file — won't conflict, just preserve |
| `scripts/startup/blended_update_check.py` | Blended-only file — won't conflict, just preserve |
| `release/windows/icons/winblender.rc` | `CompanyName`, `FileDescription`, `LegalCopyright`, `ProductName` updated to Blended |
| `release/freedesktop/blender.desktop` | `Name`, `Comment`, `StartupWMClass`, `Keywords` updated to Blended identity |
| `.github/` | Workflows, README — Blended-only, won't conflict with upstream |
| `BLENDED.md` | Blended-only file |
| `CLAUDE.md` | Blended-only file |
| `CHANGELOG.md` | Blended-only file |
| `.gitignore` | Negations after upstream's `.*` rule that track `.github/`, `.claude/skills/` and `.claude/rules/` |
| Everything in the Divergence Register below | See the register |

## Divergence Register

Every place Blended deliberately differs from upstream Blender, one row per change: what it is, the main files, why (the `BLENDED.md` section that decides it), and when it could be dropped. Use it to triage each upstream merge: a conflict in a listed file is expected and resolved in Blended's favor; a conflict anywhere else is new and needs a look. Most rows say "never": the subtraction is the point. When a PR adds or removes a divergence, it updates this table.

| Change | Main files | Why | Drop when |
|--------|-----------|-----|-----------|
| Product identity and versioning | `BKE_blender_version.h`, `blender.cc`, `CMakeLists.txt` (`project`), `source/creator/CMakeLists.txt` (`OUTPUT_NAME Blended`, `Blended.exe`), `wm_window.cc`, `wm_splash_screen.cc`, `release/windows/icons/winblender.rc`, `release/freedesktop/blender.desktop` | §16 product identity | Never |
| Blended user folders | `GHOST_SystemPaths{Win32,Unix,Cocoa}` (`Blended\X.X`, `~/.config/blended/X.X`, `Application Support/Blended/X.X`), `appdir.cc` (cache folder, `BKE_appdir_user_dir_migrate_from_blender`), `creator.cc`, `preferences.cc` (`Documents/Blended/Assets`), PR #254 | Blended and Blender must not share add-ons, extensions, recent files or each other's preference files | Never |
| UI text names Blended | ~55 files: operator names and tooltips, RNA descriptions, reports and dialogs (`wm_files.cc`, `wm_operators.cc`, `rna_userdef.cc`, `rna_space.cc`, `io_*.cc`, `system_win32.cc`, `cpu_check.cc`, `render_view.cc`, `info_stats.cc`, `bl_ui`, `bl_operators`, the Cycles add-on), PR #254 | §16 identity. Rule: "Blended" where the text means the running application; "Blender" for Blender versions and compatibility, `.blend` as a Blender file, interop metadata, the Blender unit, preset names and Help links to blender.org | Never. An upstream merge brings back new "Blender" strings: re-run the grep (`docs/runtime-audit.md`, build 111 finding 4) |
| Launcher instead of the splash | `editors/space_blended_launcher/`, `rna_space.cc` (`SPACE_BLENDED_LAUNCHER`), `wm_init_exit.cc` (`WM_init_splash` is a no-op), launcher keymap in `blender_default.py` / `industry_compatible_data.py` / `keymap_hierarchy.py` | §11–12 launcher and mode lenses | Never |
| UI-state ID types removed (`ID_WS`, `ID_SCR`, `ID_WM`) | `workspace.cc`, `screen.cc`, `wm.cc` (`wm_add_default` builds the runtime Launcher UI), `wm_files.cc`, `blendfile.cc` (`kept_ui_*` remap), `screen_edit.cc`, `lib_id_delete.cc` (`id_free_runtime_screen`), `rna_ID.cc` (legacy codes → RNA types), `DNA_ID_enums.h`, `main.cc` (`which_libbase`), workspace operators and menus | §10 Bucket 4 | Never; the post-1.0 user-workspaces plan changes the workspace part |
| Fossil and deprecated ID types removed (`ID_CU_LEGACY`, `ID_GD_LEGACY`, `ID_CF`, `ID_PC`, `ID_SPK`, `ID_PA`, `ID_LS`, `ID_MB`, `ID_TE`) | `idtype.cc`, `main.cc` (kept listbases, `BKE_main_clear` drain), `DNA_ID_enums.h`, the Scar 10 allocators (`particle.cc`, `gpencil_legacy.cc`, `linestyle.cc`, `curve.cc`), `geometry_component_curves.cc`, depsgraph, outliner, animation channels, RNA, `intern/cycles/blender/addon/properties.py` | §10 Buckets 5–6 | Never |
| Runtime types folded down (`ID_LP`, `ID_PAL`, `ID_LT`, `ID_MSK`, `ID_VF`, `ID_BR`) | `lightprobe.cc`, `paint.cc`, `lattice.cc`, mask, vfont and `brush.cc`, plus their permanent homes (Light type flag, Brush embed, `LatticeModifierData`, compositor node tree, `OB_FONT` filepath) | §10 Bucket 3 | Never |
| Deregistered types in the generic ID code (Scar 27, PR #262) | `deg_eval_copy_on_write.cc`, `deg_builder_nodes.cc`, `depsgraph_tag.cc`, `lib_id.cc`, `lib_id_delete.cc`, `lib_query.cc`, `lib_remap.cc`, `lib_id_remapper.cc`, `main_namemap.cc`, `readfile.cc` and `blendfile.cc` (undo), `curve.cc`, `curve_bevel.cc`, `displist.cc`, `lattice.cc`, `workspace.cc`, `main.cc`; second round: `BKE_idtype.hh` and `BKE_main.hh` (`DeregisteredIDType`, the `_ALL` loops), `bpath.cc`, `colormanagement.cc`, `bpy_rna_id_collection.cc`, the Outliner, `DNA_ID.h` (`ID_CHECK_UNDO`, `ID_TYPE_USE_COPY_ON_EVAL`) | Text, curve, surface and lattice objects and the windows still work without registered types. On a sync, new generic ID code upstream needs the same look: does it survive a type without `IDTypeInfo`? And compare every list of `ID_XX` codes with upstream's: a renamed code falls out of it without a compile error. | When no object uses `ID_CU_LEGACY` or `ID_LT` |
| `.blended` native format | `BLENDED` magic in read/write, `FILE_TYPE_BLENDED`, file browser filter/draw/sort, `wm_files*.cc`, `wm_operator_props.cc` (`filter_blended`), platform registration (Windows, Linux MIME, macOS UTI) | §5 file format | Never |
| `.blend` import | `versioning_520.cc` (502.23 `OB_SPEAKER` → `OB_EMPTY`, 502.31 `OB_MBALL` → `OB_EMPTY`), dropped-data manifest Text block | §5, 0.9.0 | Never |
| `.blend` import since PR #265 (replaces the conversions in the row above) | `readfile_legacy_import.cc`, `readfile.cc` (`read_legacy_libblock`, `readfile_main_lists_get`), `BLO_readfile.hh`, `readfile_tempload.cc`, `object.cc`, `node.cc` and `node_composite_mask.cc` (masks from before 4.5), `MOD_lattice.cc` (writes itself) | §5, Scar 29 | Never |
| No texture interface (PR #265) | `bl_ui` (`properties_texture.py` is gone, brush, particle, field, line style and paint panels), `MOD_{displace,warp,wave,volume_displace,weightvg*}.cc`, `space_buttons.cc`, `buttons_context.cc`, `drawnode.cc`, `node_texture_tree.cc`, `object_add.cc`, `rna_object_force.cc`, `rna_dynamicpaint.cc` | §10 (`ID_TE`) | Never |
| Weights of a lattice are freed | `lattice_deform.cc` (PR #265). Blender 5.2.0 leaks them, too | A bug in both | When upstream has it |
| Python UI for removed types | `scripts/startup/bl_ui/` (outliner, dope sheet, topbar workspace menu), `bl_operators` | §10 | Never; review on every sync |
| Blended-only scripts | `scripts/startup/blended_rig_compat.py`, `scripts/startup/blended_update_check.py` | Rigify on pre-5.0 rigs; release updates | Rig compat: when Rigify stops reading `action.fcurves` |
| Release build configuration | `build_files/cmake/config/blended_release.cmake` (GPU binaries and Freestyle off) | Build size; Freestyle removed (`ID_LS`) | Never |
| Repository and tooling | `.github/`, `.claude/`, `docs/`, `tools/check_blended.py`, `tools/blended_version.py`, `tools/list_removed.py`, `tools/compare_with_blender.py`, `tests/python/blended_smoke_test.py`, `tests/python/blended_id_types_test.py`, `tests/python/blended_window_test.py`, `tests/python/blended_windows_desk.py`, `tests/python/blended_import_test.py`, `AGENTS.md`, `CLAUDE.md`, `BLENDED.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.gitignore` (negations for `.github/`, `.claude/`) | Blended's own process | Never |
| Upstream repository tooling removed | `.gitea/`, `.github/FUNDING.yml`, `.well-known/funding-manifest-urls` | Upstream identity and Gitea-only tooling (PR #252) | Never. **An upstream merge brings them back: delete them again.** |

## After Syncing: Version Bump Checklist

When syncing to a new Blender release (e.g., 5.2 to 5.3):

1. Check `BLENDER_VERSION` integer in `BKE_blender_version.h` matches the new upstream value
2. Consider bumping `BLENDED_VERSION_MINOR` or `BLENDED_VERSION_PATCH`
3. Update `.github/README.md` to reference the new upstream base version
4. Test that `.blend` file compatibility is maintained (`BLENDER_FILE_VERSION` tracks upstream)

---

## Cherry-Picking

Rather than doing a full merge, individual upstream commits can be cherry-picked
when they fix something Blended already touches or add a capability that fits
the project's goals without conflict risk.

### When to Cherry-Pick vs Full Merge

Cherry-pick when:
- The change is isolated to one or two files with no Blended overlap
- It's a bug fix in a subsystem Blended modifies (safer to pull in early)
- It's a feature directly relevant to animation or the pipeline identity

Full merge instead when:
- Many related commits need to land together to work correctly
- Dependency libraries (OpenVDB, OpenColorIO, etc.) are updated
- Python version is bumped (requires coordinated changes across many files)

### How to Verify a Cherry-Pick Candidate

```bash
# Find the commit on the upstream branch
git fetch upstream
git log upstream/blender-v5.3-release --oneline --grep="asset librar"

# Preview what the commit changes
git show <commit-sha> --stat

# Cherry-pick onto your sync branch
git cherry-pick <commit-sha>
```

If the cherry-pick conflicts with a Blended-modified file, resolve by keeping
the Blended addition and integrating the upstream change around it — same
strategy as a full merge conflict. See "Conflict-Prone Files" above.

---

## Lightweight Triage via Screenshots

Don't want to run the sync workflow or set up the upstream remote? Just take
screenshots of the upstream commit log and hand them to Claude.

**How:**

1. Go to `https://projects.blender.org/blender/blender/commits/branch/blender-v5.3-release`
2. Screenshot the commit list — one or more pages, however far back you need
3. Open a Claude Code session and drop the screenshots in
4. Say something like: *"here are the upstream commits since our last sync — sort through these and tell me what's worth cherry-picking for Blended"*

Claude will go through each commit, flag what's relevant to Blended's current
scope (animation, depsgraph, branding files, rig system, Python API, dependency
updates), and skip what isn't (WASM, platform-specific subsystems we don't ship,
features in Bucket 6 fossils, etc.). For anything worth pulling, it'll either
apply the cherry-pick directly or give you the SHA and rationale so you can
decide.

Since 2026-12-30 the screenshots aren't needed any more: Claude can read the commit list itself (step 1 of [The Workflow Now](#the-workflow-now)). They still work.

This works well for keeping up with upstream between full merges — catching bug
fixes and small improvements without the overhead of a full sync branch.

