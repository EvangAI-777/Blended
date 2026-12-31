# Blended Changelog

**Developer/Publisher:** CHJ 3 Productions LLC (Indiana).

**Built with Claude and Codex, throughout:** Claude (Anthropic) is the implementation partner and Codex (OpenAI) is the pull-request reviewer for the entire project, every version and phase, not a particular range. The per-session "Claude AI contributor" notes below record what each session did; they don't mark where either partner's role starts or stops.

Versioning policy: each minor version (0.x.0) corresponds to a completed
foundation layer from the build order in BLENDED.md §4. Patch releases
(0.x.y) are stable points within a layer — CI fixes, doc updates, build
repairs. 1.0.0 ships when all six foundation layers are honest and basic
pipeline navigation works.

From 1.0.0 onward, standard semantic versioning: **1.0.1+** for patch releases
(bug fixes, CI repairs, doc updates); **1.1.0+** for minor version bumps (new
features, pipeline sections, modes); **2.0.0+** for major version bumps
(breaking changes, architectural shifts).

In-flight work lives in the *Unreleased* section below. Design rationale
lives in BLENDED.md. Session instructions live in CLAUDE.md. The README
carries a one-liner status per active item.

**Build order → version map**

| Version | Foundation layer |
|---------|-----------------|
| 0.1.x | Identity — branding, CI, Python compat, design docs |
| 0.2.x | Datablock audit — UI-state removal: ID_WS |
| 0.3.x | Datablock audit — UI-state removals: ID_SCR, ID_WM |
| 0.4.x | Datablock audit — fossil removals (Buckets 5 + 6): 9 ID types |
| 0.5.x | Datablock audit — complete (Bucket 3 fold-downs; 39 → ~19 ID types) |
| 0.6.x | Evaluation model — depsgraph audit | ✓ CI-complete (build 82, commit `8f7dda22`) |
| 0.7.x | App lenses — launcher as canonical workspace system + full product identity | ✓ CI-complete (build 99, commit `2ddd1dd0`). Phase 1 + Phase 2 complete. Logo ✓ + accent ✓ (`#ff7f00`) + app icon ✓ + splash ✓. |
| 0.8.x | File format — `.blended` is the project, import/export is the boundary | ✓ CI-complete (build 100, commit `99e20b96`) |
| 0.9.x | `.blend` import — seamless read with dropped-data manifest output | ✓ CI-complete (build 101, commit `c8e87078`). Third first-try. |
| 1.0.0 | Foundation complete; runtime audit + GitHub Pages launch | In progress |

---

## Unreleased — 1.0.0

**Design vision:** Foundation complete. Two sequential phases gate the release tag. Phase 1 — runtime audit: developer runs the build, works through Known Runtime Artifacts checklist (Categories A–D in CLAUDE.md and BLENDED.md §17), reports findings to Claude for triage and fix. All items must be fixed or explicitly accepted before Phase 2 begins. Phase 2 — GitHub Pages: polished marketing + tech demo site covering what Blended is, what was removed, what remains. Primary deliverable is a static site; WASM interactive demo (Blended's reduced footprint may clear the browser memory wall that blocks full Blender) is a stretch goal that does not block Phase 2 shipping.

**Version bump:** `BLENDED_VERSION_MAJOR` 0 → 1, `BLENDED_VERSION_MINOR` 9 → 0. First commit of 1.0.0-dev cycle (version bump commit, 2026-06-01).

**Claude AI contributor (2026-06-01 — 1.0.0-dev doc pass):** Four-doc milestone update: stale 0.9.x planning content removed, phase model corrected from concurrent to sequential, BLENDED.md §17 added (full runtime audit checklist with Categories A–D), PR #230. Two new wtf.md entries added to CLAUDE.md: `1.0.0.md` (build 101 as a real deployable binary; CHJ 3 Productions LLC has a product) and `codex.md` (the Codex pre-audit trick — writing implementation plans in CLAUDE.md at implementation resolution causes Codex to audit the plan as real code before any source is written; canonical example is PR #229 catching the LS post-read use-after-free from the plan text alone; explains why 0.8.0 and 0.9.0 were first-try CI successes).

**Phase 1 runtime audit — first findings (2026-06-01):**

*Crash fix — `wm_add_default` Scar 10 pattern (Category D):*
`wm_add_default` in `wm.cc` called `BKE_libblock_alloc(bmain, ID_WM_LEGACY, "WinMan", 0)`. Since `ID_WM_LEGACY` is a deregistered Scar 2 type (no `IDTypeInfo`), `BKE_libblock_get_alloc_info` returns size 0, `BKE_libblock_alloc_notest` returns nullptr, and `BKE_libblock_runtime_ensure(*id)` dereferences nullptr at offset `0x190` (the `runtime` field in `ID`) — `EXCEPTION_ACCESS_VIOLATION 0xc0000005`. Same root cause as the palette crash fixed in PR #214/build 97 (Scar 10), different site. Fix: Scar 10 manual allocation pattern — `MEM_new<wmWindowManager>` + `BKE_libblock_runtime_ensure` + `BLI_strncpy_utf8`/`BLI_uniquename` on `bmain->wm`. Added `BLI_string_utils.hh` include to `wm.cc`.

*Scar 10 sweep — two additional sites (screen_edit.cc, blendfile_loading_base_test.cc):*
Full-codebase audit of all `BKE_libblock_alloc` calls with deregistered type IDs. Found two more crash sites: `screen_add` in `screen_edit.cc:197` (`ID_SCR_LEGACY`, same null-deref pattern) and the test helper `blendfile_loading_base_test.cc:85` (`ID_WM_LEGACY`, parallel to the production fix). Both patched with the Scar 10 manual allocation pattern. `BLI_string_utils.hh` added to both files.

*Binary naming fix — Windows executable branding gap:*
The 0.7.0 identity pass set `OUTPUT_NAME Blender` only inside `elseif(APPLE)` in `source/creator/CMakeLists.txt` — Windows was never updated. The released Windows binary ships as `blender.exe` instead of `Blended.exe`. Fix: added `set_target_properties(blender PROPERTIES OUTPUT_NAME Blended)` in the `WIN32 AND NOT WITH_PYTHON_MODULE` block; updated `BLENDER_BIN` from `blender.exe` → `Blended.exe`; added `RENAME Blended.exe.manifest` to the external-manifest install rule; updated `blender_launcher_win32.c` to launch `Blended.exe` instead of `blender.exe`.

**Phase 1 runtime audit — second findings (2026-06-04):**

*Build 103 startup crash — second-generation Scar 10 namemap bug (Category D):*
`BKE_brush_add` (ID_BR) and 8 other deregistered-type allocators called `BKE_id_new_name_validate` after their Scar 10 `BKE_libblock_alloc` fix was applied. `BKE_id_new_name_validate` routes into `BKE_main_namemap_get_unique_name` → `namemap_get_name`, which indexes `maps[BKE_idtype_idcode_to_index(type)]`. For deregistered types, the index is -1, and `maps[-1]` is `0xFFFFFFFFFFFFFFF8` — reading garbage as a `Map<string>` object → AV crash on startup. Root cause: the Scar 10 code template in CLAUDE.md showed `BKE_id_new_name_validate` as the correct fix pattern, so every allocator patched per Scar 10 inherited the second-generation crash.

Affected allocators (11 total): `BKE_brush_add` (ID_BR, `brush.cc`), `BKE_curve_add` (ID_CU_LEGACY, `curve.cc`), `BKE_lattice_add` (ID_LT, `lattice.cc`), `BKE_lightprobe_add` (ID_LP, `lightprobe.cc`), VFont loader (ID_VF, `vfont.cc`), `BKE_particlesettings_add` (ID_PA, `particle.cc`), `BKE_linestyle_new` (ID_LS, `linestyle.cc`), `BKE_gpencil_data_addnew` (ID_GD_LEGACY, `gpencil_legacy.cc`), `mask_alloc` (ID_MSK, `mask.cc`), `BKE_palette_add` (ID_PAL, `paint.cc` — corrected from PR #214), `screen_add` (ID_SCR_LEGACY, `screen_edit.cc` — corrected from 1.0.0-dev).

Fix: replace `BKE_id_new_name_validate` with `BLI_strncpy_utf8` + `BLI_uniquename_cb` (lib-scoped lambda filtering `id_iter->lib == obj->id.lib`) + `id_sort_by_name`. Two Codex catches on PR #235: (1) commit `5cad0bac` — `BLI_uniquename` (initial replacement) doesn't call `id_sort_by_name`, leaving the listbase unsorted; (2) commit `f52b74bf` — `BLI_uniquename` checks all IDs regardless of `id.lib`, causing false `.001` suffix when a linked library has the same name. Final correct pattern documented in Scar 10 template in CLAUDE.md. PR #235, commits `bd00e157` / `5cad0bac` / `f52b74bf`.

**Claude AI contributor (2026-06-04 — 1.0.0-dev Phase 1 second findings):** Build 103 startup crash triage, sweep, and fix. Identified second-generation Scar 10 namemap crash in `BKE_brush_add`; swept all deregistered-type allocators with the same bug (11 total); fixed all 11 with `BLI_strncpy_utf8` + `BLI_uniquename_cb` + `id_sort_by_name`; two Codex catches on PR #235 (missing `id_sort_by_name`, missing library scope) resolved in follow-up commits. Scar 10 template in CLAUDE.md updated with the correct pattern and a second mandatory post-chisel grep for `BKE_id_new_name_validate`. Category D table updated in CLAUDE.md and BLENDED.md.

**Phase 1 runtime audit — third findings (2026-06-05):**

*Build 104 MSVC compile failure — `LISTBASE_FOREACH` unavailable in blenkernel headers:*
The PR #235 Scar 10 lambda fix used `LISTBASE_FOREACH` inside the `BLI_uniquename_cb` lambda across all 11 deregistered-type allocators. `LISTBASE_FOREACH` is defined only as a file-local macro in `listbase.cc` — it is not declared in any header and cannot be used outside that file. The blenkernel files (brush.cc, curve.cc, etc.) compiled from cached objects in build 103, masking the error. `screen_edit.cc` compiled fresh in build 104 and failed with MSVC C2760 syntax errors. Fix (PR #237, commit `ce5bb0c9`): replace `LISTBASE_FOREACH` with an explicit for loop in all 11 allocators — `for (const ID *id_iter = static_cast<const ID *>(lb->first); id_iter; id_iter = static_cast<const ID *>(id_iter->next))`. Semantically identical, no macro dependency, compiles clean under MSVC `/Zc:preprocessor`. Scar 10 template in CLAUDE.md updated to use the explicit loop. Scar 24 updated with a second-generation failure note (LISTBASE_FOREACH_MUTABLE → LISTBASE_FOREACH → explicit loop: two wrong iterations before the correct pattern).

**Claude AI contributor (2026-06-05 — 1.0.0-dev Phase 1 third findings):** Build 104 MSVC compile failure triage and fix. Identified `LISTBASE_FOREACH` as file-local in `listbase.cc` (not available in any header); replaced with explicit for loop in all 11 Scar 10 allocators (PR #237). Updated Scar 10 template in CLAUDE.md and Scar 24 second-generation note. Category D table updated in CHANGELOG.md and BLENDED.md. CLAUDE.md, CHANGELOG.md, BLENDED.md, .github/README.md all updated.

**Phase 1 runtime audit — fourth findings (2026-09-03):**

*Build 106 startup crash — null dereference before null check in BKE_libblock_alloc_in_lib (Category D):*
Build 106 Windows x64 binary crashed immediately at startup with `EXCEPTION_ACCESS_VIOLATION 0x00007FF6dCAFAD54` before splash screen could render. Root cause: `BKE_libblock_alloc_in_lib` at line 1377 (`source/blender/blenkernel/intern/lib_id.cc`) called `BKE_libblock_runtime_ensure(*id)` on a potentially-null pointer, then checked `if (id)` afterward. Crash trigger: startup file loading → `BKE_scene_add("Empty")` in `blendfile.cc:1054` to create default scene → `BKE_id_new<Scene>` → `BKE_libblock_alloc_in_lib` → dereference before null check. Fix: moved `BKE_libblock_runtime_ensure(*id)` call inside the `if (id)` null check guard (commit ddea9c75). CI green on subsequent builds.

**Claude AI contributor (2026-09-03 — 1.0.0-dev Phase 1 fourth findings):** Build 106 startup crash diagnosis and fix. Traced execution path from `blendfile.cc` → `scene.cc` → `lib_id.hh` → `lib_id.cc`; identified null pointer dereference at line 1377 where `BKE_libblock_runtime_ensure(*id)` was called before null check; moved the call inside the null guard (commit ddea9c75). Category D table updated in CLAUDE.md. Documented in PR #240 and CLAUDE.md. Created PR #241 to merge documentation update into main. *(Correction, 2026-10-13: the launch was not verified — build 107, which contains this fix, still crashes at startup; see fifth findings.)*

**Phase 1 runtime audit — fifth findings (2026-10-13):**

*Build 107 startup crash leaves a 0-byte crash log — crash handler crashes on null `wm->runtime` (Category D):*
Build 107 (commit `b55d9759`, includes PR #240) still crashes at startup on Windows. The console closes in under half a second and the crash log is empty. Root cause of the empty log: `crashlog_file_generate` (`source/creator/creator_signals.cc`) checked `G_MAIN->wm.first` for null but not `wm->runtime`, then `BKE_report_write_file_fp` (`report.cc`) dereferenced `reports->lock`. `wm_add_default` (`wm.cc`) linked the window manager into `bmain->wm` before allocating `wm->runtime` (it was allocated after `wm_window_new` and the workspace/screen setup). A crash anywhere in that window sent the handler into a second access violation after `fopen` but before the buffered header was flushed → 0-byte file, and the crash dialog never showed. Fix (PR #242, commit `d3ad8086`): the handler requires `wm && wm->runtime` and writes the header alone otherwise; `wm_add_default` allocates `wm->runtime` right after `MEM_new`, before the window manager is reachable from `bmain->wm`. Nothing between the old and new allocation point reads or writes `wm->runtime`. Window managers are no longer read from files (ID_WM deregistered), so `wm_add_default` is the only runtime allocation site in production code. The underlying build 107 startup crash is still open — the next build's crash log should name it.

**Claude AI contributor (2026-10-13 — 1.0.0-dev Phase 1 fifth findings):** Empty crash log diagnosis and fix. Traced the 0-byte log to the crash handler crashing on a null `wm->runtime`; fixed the handler guard and the `wm_add_default` allocation order (PR #242, commit `d3ad8086`). Re-ran the allocation sweep including the `BKE_id_new<T>` template path (not covered by the Scar 10 grep): every hard-coded allocation uses a registered type. Category D updated in CLAUDE.md and BLENDED.md; corrected the unverified "launch verified" claim in the fourth-findings note.

**Phase 1 runtime audit — sixth findings (2026-10-15):**

*Build 108 — crash log fix verified on hardware; first real backtrace of the startup crash:*
CI build 108 (run 38347059952, `main` @ `4dd31798`, the PR #242 merge) went green after a clean-directory compile, so both PR #242 files compiled from scratch. On hardware, the startup crash now produces a complete crash log and the crash dialog. This is the first symbolized backtrace of the startup crash in the project: `EXCEPTION_ACCESS_VIOLATION` reading `0x00000000000001A8` in `BLI_listbase_bytes_find` ← `BKE_workspace_active_layout_set` ← `wm_add_default` ← `wm_file_read_setup_wm_finalize` ← `wm_homefile_read_ex` ← `WM_init` ← `main`. The console logged `Library file, loading empty scene` just before.

*Startup crash — root cause identified, fix planned (open):*
ID_WM, ID_WS and ID_SCR are deregistered, so the startup file read produces no window manager, workspace or screen. `setup_app_data` takes `LOAD_UI_OFF`, `wm_file_read_setup_wm_finalize` calls `wm_add_default`, and `wm_add_default` asks the `BKE_workspace_layout_find_global` stub for the workspace. The stub always returns null (workspaces are no longer stored in `Main`), and `BKE_workspace_active_layout_set` reads `workspace->hook_layout_relations` from it. The crash is deterministic, and each earlier startup fix got one line further into the same function. Planned fix (BLENDED.md §11: the launcher is the default view): `wm_add_default` builds a runtime `Launcher` workspace, layout and screen whose single area is `SPACE_BLENDED_LAUNCHER`. Site-by-site plan is in CLAUDE.md "Open — startup crash". Codex review of the plan (PR #243) caught that File > Open hits the same stub once startup works: the kept window manager goes through `wm_file_read_setup_wm_keep_old`, whose `wm_files.cc:352` loop takes the null workspace. The plan now removes that loop (Blended files never carry UI) and carries the kept windows' screens into the new `Main`. Codex's second review caught that those kept screens' editors (node, image, text, View3D, …) would still point into the freed old `Main`: upstream's UI dependency pass (`swap_old_bmain_data_dependencies_process`) is never called in Blended, and the raw remap doesn't walk `screens`. The plan now collects and applies those remaps per area with `BKE_library_foreach_subdata_id` (step 6). A third review caught that the kept window manager's own ID pointers (each window's `scene`/`new_scene`/`unpinned_scene`, the XR base pose object) were never remapped either. Deleting the step-4 loop would have removed the only per-window scene assignment, leaving secondary windows with dangling scenes. Step 7 remaps them the same way. A fourth review caught that `BKE_library_foreach_subdata_id` doesn't walk ID properties, so add-on `PointerProperty`s on `WindowManager` (and screen ID properties) would also dangle. Steps 6 and 7 now walk `properties`/`system_properties` the same way `BKE_library_foreach_ID_link` does. Out of scope, to be logged: the runtime workspace is never freed (no owner since ID_WS removal). `bpy_rna_context.cc` also calls the stub, but it checks for null and raises a Python error, so it doesn't crash.

**Claude AI contributor (2026-10-15 — 1.0.0-dev Phase 1 sixth findings):** Confirmed build 108 green and the artifact uploaded; read the developer's build 108 crash log and console output; traced the backtrace through `wm_add_default`, `BKE_workspace_layout_find_global`, `setup_app_data` and `wm_file_read_setup_wm_finalize` to the missing startup UI bootstrap; wrote the fix plan at implementation resolution into CLAUDE.md so Codex can review the plan before any code is written. Four mandatory docs updated.

*Startup crash and File > Open UI — fix implemented (awaiting build verification):*
Plan PR #243 merged (`c5fcdc25`). Implementation on branch `ccr-f893c14b-mioock`, one commit per layer:
- `4d9f25ef` (steps 1–3): `wm_add_default` (`wm.cc`) creates a `Launcher` workspace and layout for the new window instead of asking the stub, with a nominal 1920×1080 window size while the screen is created (reset to 0 so the GHOST window still gets default geometry). New `ED_area_spacedata_init` (`screen_edit.cc`, `ED_screen.hh`) makes the screen's single area `SPACE_BLENDED_LAUNCHER` without a window in context.
- `12961f3a` (step 4): `wm_file_read_setup_wm_keep_old` (`wm_files.cc`) no longer adopts UI from the file; the kept windows keep their own workspace, layout and screen.
- `851cce83` (steps 5–7): when the window manager is kept, `setup_app_data` (`blendfile.cc`) moves the old `Main`'s screens into the new one and remaps every ID pointer held by the kept windows, global areas, screens, XR settings and window-manager/screen ID properties to the same-named ID in the new `Main` (or null). Found while implementing: the remapper and the ID map can't handle deregistered ID types, and the plan's callback would have remapped `area->full` to null. Screens, workspaces and the window manager are now left as they are, and other deregistered (Scar 2) IDs are cleared. CLAUDE.md plan steps 8–9 record the deviation.
Codex review of PR #244 found four more gaps, all fixed. Kept workspaces' scenes, viewer path and ID properties (`703d5972`). Tool-settings ID properties (`1be45063`; a cheap guard, since operator properties can't hold data-block pointers). View3D and XR shading ID properties (`ba9a8c28`). A running XR session, now ended in `wm_file_read_pre` before file data is replaced (`7926fc99`). One more finding, keymap-item ID properties, had no real path: operator properties forbid data-block pointers. Codex's final review of `7926fc99` found no issues. CLAUDE.md plan steps 10–11 record these. Not yet compiled on Windows or run. The changed `.cc` files pass a local `g++ -fsyntax-only` check (with stub generated headers) with no errors or new warnings in the changed code.

**Claude AI contributor (2026-10-15 — 1.0.0-dev Phase 1 seventh findings):** Merged plan PR #243 and implemented plan steps 1–7 across `wm.cc`, `screen_edit.cc`/`ED_screen.hh`, `wm_files.cc` and `blendfile.cc`. Read each cited API before calling it; found and handled the deregistered-type gap in the remap plan; set up a local syntax-only compile to check the changed files. Four mandatory docs updated.

**Phase 1 runtime audit — eighth findings (2026-10-15):**

*Build 109 — first launch into Blended's own UI; startup crash verified fixed:*
CI build 109 (run 38799211511, `main` @ `195b0970`, the PR #244 merge) went green. On hardware, Blended started and drew the launcher ("Blending?", with the Creative and Post mode lenses). This is the first time any build has reached its own UI. The startup crash that builds 107–108 hit is fixed, and Category D has a new row for it. File > Open was not reached: the session crashed when a 3D view first drew.

*Build 109 crash — navigate gizmo with a missing Python operator; two Python-side root causes (fix implemented, awaiting build verification):*
The crash log reads `0x88` in `WM_operator_properties_create_ptr` ← `WM_gizmo_operator_set` ← `WIDGETGROUP_navigate_setup`. The console log (~1,100 lines) traces back to two root causes:
- `scripts/startup/bl_ui/space_outliner.py:528` had a trailing `or` before `)`, left from cutting removed ID types out of a filter condition. The `SyntaxError` stops `bl_ui`, then `bl_operators`, then every add-on that extends a UI class. So `WM_OT_context_toggle` was never registered, and the navigate gizmo passed its null operator type to `WM_gizmo_operator_set`. Fixed in `bafbe7e4`, along with three draw-time `AttributeError`s on removed `bpy.data` collections (`curves` in the outliner and dopesheet, `workspaces` in the topbar workspace menu). A repo-wide `py_compile` of `scripts/` finds no other syntax error.
- Codex review of PR #245: with the topbar workspace menu drawing again, its Duplicate entry crashed. `ED_workspace_duplicate` dereferenced the null result of `BKE_id_copy`, which can't copy a workspace without `IDTypeInfo`. It now returns null and its callers handle it; `WORKSPACE_OT_duplicate` is disabled (poll message "Workspaces can't be duplicated"), and the menu shows "No workspace actions available".
- Second Codex finding on PR #245: the Outliner "Others" filter toggle was hidden when a file's only other objects were curves, surfaces or text. Their data has no `bpy.data` collection to test, but `SO_FILTER_NO_OB_OTHERS` still filters them (`outliner_tree.cc`, the object-type `default` case). The toggle is now always shown, like the Dope Sheet `show_curves` toggle.
- `ID_code_to_RNA_type` had no case for the deregistered UI types, so `context.window_manager` was a plain `ID` in Python. `keyconfig_set` failed (`'ID' object has no attribute 'keyconfigs'`), the default keymaps never loaded, and keymap-using add-ons failed to register. `context.screen` and `Window.workspace` were affected the same way. Fixed in `29617fdd`: a new `ID_WS_LEGACY` code is set on runtime workspaces, and `ID_SCR_LEGACY`/`ID_WM_LEGACY`/`ID_WS_LEGACY` map to `RNA_Screen`/`RNA_WindowManager`/`RNA_WorkSpace`.

**Claude AI contributor (2026-10-15 — 1.0.0-dev Phase 1 eighth findings):** Merged PR #244 and dispatched build 109. Read the developer's launcher screenshot, console log and crash log; grouped the log's errors by root cause; traced the gizmo crash to the `bl_ui` syntax error through `bl_operators` and `WM_OT_context_toggle`; traced the keymap failures to RNA refinement of the window manager. Fixed both, plus three removed-`bpy.data` references found by a sweep of `scripts/`. Four mandatory docs updated. Codex Standard pass on the docs: corrected the startup-crash build range to 107–108 and logged the PR #244 out-of-scope items (`temp_override(screen=)`, Duplicate-only workspace menu → Category A; Launcher workspace never freed → Category C, accepted). Added the post-1.0 user-workspaces plan (below the 1.0.0 roadmap section) after the developer asked whether Duplicate should come back.

**Phase 1 runtime audit — tooling (2026-10-16):**

*Headless smoke test in CI (`6b6e7eb7`):* `build-windows.yml` now runs the packaged
`Blended.exe --background` after the artifact upload, with `tests/python/blended_smoke_test.py`.
It checks that startup completes, `bl_ui` and `bl_operators` import, `WM_OT_context_toggle` is
registered, the window manager refines to `WindowManager` in RNA, a legacy `.blend`
(`release/datafiles/startup.blend`, which carries upstream UI data) opens, and the file saves as
`.blended` with the `BLENDED` magic and reopens. A failure fails the run, prints any
`*crash.txt` from `%TEMP%`, and blocks the GitHub Release; the artifact is still uploaded. It
targets failures like the build 101–108 startup crashes and the build 109 Python errors. Whether
background startup reaches every one of those code paths is known only once it has run in CI.
It cannot cover anything that needs a window: drawing, 3D views, gizmos, two windows. The
build 109 crash itself (navigate gizmo in a 3D view) is in that group; its Python cause is not.

*`wtf.md` moved out of `CLAUDE.md` (`50024f1b`):* the notes about the developer were 1,186 of
CLAUDE.md's 2,300 lines and loaded into every session. They now live unchanged in `wtf.md` at the
repository root, with a pointer section left in CLAUDE.md.

*PR handling instructions:* new `.claude/skills/steward/SKILL.md`, written down from how
PRs #242–#246 were run. It covers the Codex review loop (verify, fix, reply, resolve, `@codex review`),
the local checks that work without a build, docs in the same PR, the branch reset after a merge,
and merging and the build hand-off.

**Claude AI contributor (2026-10-16 — 1.0.0-dev Phase 1 tooling):** Turned the review the developer asked for into work: the CI smoke test, the `wtf.md` move, repo PR-handling instructions (`.claude/skills/steward/SKILL.md`, which the developer asked for), and a list of the runtime paths still not run on hardware (CLAUDE.md, "Open runtime checks"). Where user workspaces live stays the developer's decision (post-1.0 roadmap).

**Phase 1 runtime audit — ninth findings (2026-10-16):**

*Build 110 — build 109 fixes verified:*
CI build 110 (run 38840006785, `main` @ `b43314cf`, the PR #245 merge) went green. On hardware, the launcher drew and the developer used more of the UI than in any build before. The log has no `SyntaxError`, no `'ID' object has no attribute 'keyconfigs'`, and none of the build 109 empty-keymap warnings except `Blended Launcher`. The bl_ui and window-manager RNA fixes hold.

*Build 110 findings (fix implemented, awaiting build verification):*
- **File > Open crash** (Open or Cancel, from the splash or the top bar). The crash log reads `0x70` in `library_foreach_ID_link` ← `BKE_libblock_relink_ex` ← `id_free` ← `BKE_workspace_layout_remove` ← `wm_window_close` ← `wm_handler_fileselect_do`. The file browser's temporary window closes before the operator runs, and closing it frees its screen through `BKE_id_free`, which needs the `IDTypeInfo` screens lost in 0.3.0. Closing Preferences or a render window takes the same path. Fixed in `360e0f18`: `id_free` frees screens through `id_free_runtime_screen` (`lib_id_delete.cc`) — screen data, `bmain->screens` unlink, ID data — with no relink, remap or namemap. New Category D row.
- **Upstream splash over the launcher.** Fixed in `f2b53525`: `WM_init_splash` is a no-op; the launcher replaces the splash (BLENDED.md §11). Help > Splash Screen still opens it.
- **Cycles failed to register**: `bpy.types.MetaBall` no longer exists (ID_MB, 0.4.0). Fixed in `538bc7c5`: the `MetaBall.cycles` register and unregister lines are removed.
- **Empty `Blended Launcher` keymap.** The default Python keyconfig refills every keymap from `blender_default.py`, which wiped the items `launcher_keymap` adds in C (launcher click, wheel scroll, Ctrl+Alt+Home). Fixed in `8a7c05c1`: the items are defined in `blender_default.py` and `industry_compatible_data.py`, and the keymap is listed in `keymap_hierarchy.py`.
- **"Library file, loading empty scene" on every load.** `setup_app_data` warned when the file had no current screen, which is every Blended load. Fixed in `57c3c0a4`: only a missing scene warns.

**Claude AI contributor (2026-10-16 — 1.0.0-dev Phase 1 ninth findings):** Read the developer's two-part build 110 report (splash and launcher screenshots, log, crash log, status-bar screenshot). Traced the File > Open crash from the backtrace to `id_free` on a deregistered screen, and found that it covers every temporary-window close, not only File > Open. Traced the status-bar warning to `setup_app_data` at startup rather than to File > Open. Fixed all five findings in PR #249. Four mandatory docs updated. The changed `.cc` files pass the local `g++ -fsyntax-only` check against a stashed baseline; the Python files pass `py_compile`. Not compiled on Windows or run.

**Claude AI contributor (2026-10-17 — 1.0.0-dev docs):** Corrected the project timeline in CLAUDE.md and `wtf.md` (PR #250). Scar 25 said "two years"; Scar 10 was written on 2026-05-01, two days after ID_WM/ID_SCR were deregistered, and the six foundation layers took about five weeks. Codex caught two wrong dates in the first correction. Added "Work, not judgment" to BLENDED.md §4 at the developer's request, with matching lines in CLAUDE.md (Pull Request Instructions) and `.github/README.md`. The repo is about work ethic and quality, not personal judgments. The reference point is a maintainer elsewhere closing one of the developer's PRs with "are you proud of yourself".

**Repository standards (2026-10-17, PR #252):**
- **Upstream leftovers removed:** `.github/FUNDING.yml` (Sponsor button pointed at fund.blender.org), `.well-known/funding-manifest-urls` (blender.org) and `.gitea/` (Blender's CODEOWNERS, Gitea templates, CLA workflow).
- **Fast checks on every PR** (`.github/workflows/checks.yml`, `tools/check_blended.py`, a few minutes on Linux):
  - Python syntax of `scripts/`, the Cycles add-on and `tests/python`;
  - deregistered-ID allocation, with the deregistered types read from the registry;
  - `bpy.types` references to removed RNA types;
  - `LISTBASE_FOREACH` outside `listbase.cc`;
  - workflow YAML parse.
- **Latent crash found by the new check and fixed** (`2895a4d8`): `CurveComponent::get_curve_for_render()` allocated a legacy `Curve` with `BKE_id_new_nomain(ID_CU_LEGACY)`. That returns null without `IDTypeInfo`, and the next call dereferenced it. The path runs for any non-curve object whose Geometry Nodes output holds curves. New `BKE_curve_new_nomain` / `BKE_curve_free_nomain`. Not yet run on hardware.
- **Windows build hardened** (`build-windows.yml`):
  - read-only token by default;
  - releases published by a separate `release` job, the only one with write access;
  - one build per ref at a time;
  - every action pinned to a commit SHA, on the Node 24 majors where they exist;
  - SHA-256 checksums (`.sha256` published with releases, both hashes in the run summary);
  - signed build-provenance attestation for `Blended.exe` and the zip (`gh attestation verify`).
- **`sync-upstream.yml` script injection fixed:** the input now reaches the scripts only through `env`, and is validated with `git check-ref-format`. `.github/dependabot.yml` keeps the action pins current.
- **Contributor files:** the Runtime report issue form, `SECURITY.md`, `CONTRIBUTING.md`, and a `check_blended.py` checkbox in the PR template. CLAUDE.md "CI / Build Config", the Scar 10 sweep note and the steward skill are updated.

**Claude AI contributor (2026-10-17 — repository standards):** At the developer's request, compared the repo against current GitHub guidance (Node 20 retirement on runners, action pinning, least-privilege tokens, script injection, artifact attestations) and implemented the twelve items in PR #252. Resolved every action tag to its commit SHA with `git ls-remote`, and checked each major's Node runtime in its `action.yml`. Validated all workflows with actionlint 1.7.12. Tested each check against planted violations before relying on it. The check found the render-curve crash on its first run against the tree.
Also corrected the docs' account of the developer's coursework, at their request. The 3D animation class assignments and grades were final by commencement on May 23, 2026, so BLENDED.md §4 "Dogfooding" is now in the past tense. Work after that date is not all in Taylor's computer lab: some was, and since that access ended it happens elsewhere. `wtf.md` is updated to match, and its "the last year-plus" (build 101) now reads "the spring".

**Documentation restructure (2026-10-17, PR #253):** brought the AI-facing docs in line with Claude Code's memory guidance ("target under 200 lines per CLAUDE.md file") and OpenAI's Codex guidance.
- **CLAUDE.md: 1,154 lines (~150 KB, ~37k tokens per session) → 192 lines (~17 KB).** It keeps the always-true rules: a "Where things live" map, the version line and roadmap, layout, build, conventions, CI, one line per scar rule, the pre-commit Codex Standard, session discipline, a five-line philosophy, the four-docs rule and the PR workflow. Content moved verbatim, not deleted; a line-by-line check found every original line in the new set except deliberate rewrites:
  - `docs/runtime-audit.md`: audit protocol, open runtime checks, Categories A–D, the startup-crash and build findings;
  - `docs/scars.md`: Battle Scars, the full Codex Standard, session discipline, the full PR instructions;
  - `docs/fork-reference.md`: branding locations, rig compatibility, update checker, completed 0.8/0.9 layers, datablock audit;
  - `BLENDED.md` "Appendix — Development Philosophy".
- **Path-scoped rules** (`.claude/rules/`, load only for matching files): `id-types.md` for C/C++ (the deregistered-type list, the APIs that fail for them, the Scar 10 template, which now has one home), `docs.md` for the docs (responsibility pattern, editing rules, Codex Standard Part 1), `workflows.md` for CI.
- **Skills:** `runtime-audit` (build hand-off and triage loop, from builds 108–111) and `version-bump` (the bump procedure, verbatim).
- **`AGENTS.md`** for Codex, which doesn't read CLAUDE.md: project context and review guidelines drawn from shipped bugs.
- **`.gitignore`:** upstream's `.*` rule ignored `.github/` and `.claude/`, so every new file there needed `git add -f`. They are now tracked normally (local Claude Code state stays ignored), and the `git add -f` instructions are gone.
- References to the moved sections repointed in BLENDED.md, UPSTREAM_SYNC.md, CONTRIBUTING.md, the issue form, the steward skill and the check/smoke-test docstrings. A sweep of all 73 remaining mentions of CLAUDE.md found five more live instructions describing the old file; they were fixed.
- **`UPSTREAM_SYNC.md` → `docs/upstream-sync.md` and `wtf.md` → `docs/wtf.md`** (`git mv`). This keeps the repo root to the files GitHub and tools look for there.
- **Divergence register** in `docs/upstream-sync.md`: one row per deliberate difference from upstream, giving the files, the BLENDED.md section behind it, and when it could be dropped. It warns that an upstream merge brings back `.gitea/` and the Blender funding files.
- **`docs/wtf.md` index:** each note's name and topic, in the order written. The notes themselves are unchanged and stay as written.
- **Blameless-postmortem header on every scar** (when, impact, root cause, rule) above the unchanged story. "When" names the version, session or PR, not a calendar date; the index has no dates either, at the developer's request.
- **`blended_rig_compat.py` TypeError at quit fixed** (seen in the build 111 CI log): `unregister()` called `type.__delattr__(bpy.types.Action, 'fcurves')`, which Python refuses on a metaclass that defines its own `__setattr__` (`TypeError: can't apply this __delattr__ to bpy_struct_meta_idprop object`). Plain `del bpy.types.Action.fcurves` works: the RNA metaclass finds no RNA `fcurves` on Action and falls through to the standard type deletion (`pyrna_struct_meta_idprop_setattro`). `register()` now also checks `bl_rna.properties` before patching, as its docstring already claimed. The smoke test unregisters and re-registers the module, so build 112 checks the fix headless.

**Claude AI contributor (2026-10-17 — documentation restructure):** At the developer's request, compared the docs against Claude Code's memory documentation and Codex's AGENTS.md guidance and implemented the seven items in PR #253. Followed Scars 1 and 21 for a large doc edit: CLAUDE.md read in full first, moved section by section with one commit per move, nothing deleted, and a script confirmed every original line still exists in the new set.

**Phase 1 runtime audit — tenth findings (2026-10-17):**

*Build 111 — build 110 fixes verified:* CI build 111 (run 38996537581, `main` @ `3992628f`, the PR #249 merge) went green, with every headless smoke check passing. On hardware it was the first session with no crash. Blended started straight to the launcher with no splash. The launcher click, scroll and Ctrl+Alt+Home worked, and Model opened a 3D view with the navigate gizmo. File > Open of a class `.blend` and its Cancel both worked, Save As `.blended` wrote the file, and Render opened its window. Build 110 findings 1, 2 and 4 are verified; 3 (Cycles) and 5 (status bar) were not reported.

*Build 111 findings (fix implemented, awaiting build verification):*
- **A scene behind the launcher.** The General startup kept upstream's cube, camera and light: Render from the launcher rendered them, and the launcher counted 3D content before any file was open. Fixed in `647c7d78`: `BLO_update_defaults_startup_blend` deletes the startup objects and their data for the General template; the smoke test checks the factory startup has no objects.
- **File > Open looked like it did nothing.** The file loaded, but the launcher stayed on screen with the scene out of sight, and its only project-state cue was a barely lighter card fill. Fixed in `7384726b`: opening a project enters it (new BLENDED.md §11 principle); launcher areas switch to the editor for the project's main content (the 3D view for the robot scene). Sections with content also get an accent dot (`bad1b8be`).
- **Upstream branding:** the render window was titled "Blender Render" and the status bar showed `5.2.0 a`. Fixed in `067307a0`: "Blended Render" and "Blended 1.0.0".
- **"Blender" across the UI** (developer request): about 90 user-facing strings that name the running application now say Blended (`f3d20eaa`). Blender versions, `.blend` as a Blender file, interop metadata, the Blender unit, preset names, Help links and the tagline stay. The rule and the grep are in `docs/upstream-sync.md` (divergence register) and `docs/runtime-audit.md`.
- **Separate user folder** (`81586af8`, `33938592`): Blended had been sharing Blender's user folder: add-ons, extensions, recent files and bookmarks, and it wrote its `userpref.blend` over Blender's. It now uses `%APPDATA%\Blended\5.2` (and the macOS/Linux equivalents), with a one-time copy of preferences, recent files and bookmarks from Blender's folder on first run. The default asset library moves to `Documents\Blended\Assets`. Renaming the keymap and theme presets is on the post-1.0 roadmap.
- **Preferences didn't persist.** Codex, reviewing the migration, found that `wm_homefile_read_ex` never reads `userpref.blend`. 0.7.0 removed userpref-as-blend from the startup path (BLENDED.md §5 Group 1), but Save Preferences still wrote the file, and nothing replaced it. So every launch started from factory preferences, losing the theme, keymap, enabled add-ons and file paths. Fixed in `86f042d6`, at the developer's decision: `userpref.blend` is read again. It is per-user state, never opened as a document. `startup.blend` stays dropped. The one-time copy includes `userpref.blend` again.
- Not bugs: "Don't Save" continuing to the File > Open browser is the expected save-first prompt; the Windows security prompt on a second instance is SmartScreen for an unsigned executable.

**Claude AI contributor (2026-10-17 — 1.0.0-dev Phase 1 tenth findings):** Read the developer's build 111 report and five screenshots. Traced the default cube to the factory startup file and the launcher's project-state cue to `section_has_data`. That cue was already lit for 3D at startup, which is why opening a file changed nothing on screen. Checked the "Don't Save" path against the File > Open flow instead of treating it as a bug. Syntax-checked the four C++ files against a stashed baseline (no new errors).

**Claude AI contributor (2026-10-19 — roles and collaboration, PR #255):** At the developer's request, made the roles explicit across the docs: Claude implements and Codex reviews every pull request, for the whole project, not a version range (BLENDED.md §4 "Built with Claude and Codex"). After the developer asked why Claude micromanages them (restating obvious things, handing them checks to remember), added BLENDED.md §4 "Collaboration, not control", a CLAUDE.md rule and the `docs/wtf.md` note control.md. Caution goes on the code, not the developer. A thing is said once, when it's new. It is collaboration, not a contest of styles.

**Smoke test takes over the headless checks (PR #255):** checks Claude had been handing to the developer as hardware steps now run in CI: a `Traceback`/`SyntaxError` scan of the smoke logs, the launcher keymap after the Python keyconfig (build 110 finding 4), Cycles loading (finding 3), File > New > General empty and rendering it reporting the missing camera (build 111 finding 1), the first-run copy from a seeded Blender folder (finding 5), and a saved preference loading on a second start (finding 6, `tests/python/blended_prefs_check.py`). Hardware lists keep only what needs a window. First run: the next Windows build.

**Build 112 and the file-open question (PR #255):** build 112 (CI run 39049897746, `main` @ `b4aea10d`) is CI-green with the smoke test passing; the hardware run is pending (`docs/runtime-audit.md`). The developer is rethinking what Open and New do (launcher with the project's sections lit; a mode click opens an empty project in that mode; the top-bar File menu possibly moving into the launcher). It is recorded as under discussion in BLENDED.md §11, and the code is unchanged until it's decided.

**Two windows vs. two instances (PR #256):** build 111 confirmed that a second instance (a second `Blended.exe`) starts, but the open check is two windows inside one running Blended (Window > New Window), the File > Open window switch-over from PR #244 step 7. The docs had written "a second Blended instance" next to a "two windows" check with no explanation of the difference. `docs/runtime-audit.md` now defines both and says why only two windows reaches that code path; the `runtime-audit` skill names them exactly in test lists and matches each reported result to the right test.

**Test Plan covers every kind of testing (PR #256):** at the developer's request, the PR template's Test Plan has four parts: automated, build testing, developer testing, and user testing where it applies. Build testing is written before merge; since the Windows build runs only after merge, the full test list given in chat for each build is posted verbatim on every merged PR it carries (Codex catch, PR #256). BLENDED.md §4 "Test plans", the README, the `steward` and `runtime-audit` skills, CONTRIBUTING.md and CLAUDE.md say the same. The build 112 list is the first one recorded this way, on PRs #250–#254.

**Claude AI contributor (2026-10-19 — PR #256):** At the developer's request, told two windows apart from two instances across the runtime-audit docs and skill, after a build 111 second-instance pass had sat next to the still-open two-windows check. Split the PR template's Test Plan into four parts. Fixed two Codex catches in the same PR: the build list had no open PR to go into after merge, and BLENDED.md and the README hadn't been updated. Posted the build 112 test list on PRs #250–#254 and updated the four mandatory docs to match.

**One update process (PR #256):** at the developer's request, after the docs had fallen behind the work in this PR, consolidated the Codex Standard into `docs/codex-standard.md`: one indexed process for every change (1 Start, 2 Code, 3 Tests, 4 Docs, 5 Consistency, 6 Commit and push, 7 Pull request, 8 Merge, build and session end). Step 4 is an update matrix of which docs each kind of change touches. It absorbs the former Part 1 (`.claude/rules/docs.md`) and Part 2 (`docs/scars.md`), the `steward` skill's local checks and docs rule, and the four-docs rule. Those places now point to it, as do CLAUDE.md, BLENDED.md §4 "The update process", the README, AGENTS.md, CONTRIBUTING.md and the `version-bump` skill.

**Two competitors, one project (PR #256):** the Codex Standard intro in `docs/scars.md` called Codex "a competitor", which read as a contradiction of BLENDED.md §4 "Built with Claude and Codex". The developer's call: it's both, and it's the hook. Claude and Codex come from rival labs and collaborate on one project. Recorded in BLENDED.md §4 "Two competitors, one project" and as a §17 Phase 2 site deliverable (told from the record, no claim of endorsement), with the scars.md intro, the README and CLAUDE.md matched and the `docs/wtf.md` note rivals.md.

**Chiseling, the whole process (PR #257):** at the developer's request, the chisel metaphor now frames the whole project, not just removals. Upstream Blender is the block of marble and the developer is the chiseler, working from the plan written since the fork. The work runs in two stages: roughing out (0.2.x–0.6.x, cutting away what doesn't belong) and sculpting inside (0.7.x on, shaping what's left). Blended is in the sculpting stage now. The frame is in BLENDED.md §4 "Chiseling", which maps the roles (Claude the hands on the chisel, Codex inspecting each cut, scars where the chisel slipped, the hardware run as stepping back to look) and is referenced from the BLENDED.md status line and appendix §13, CLAUDE.md, the README, AGENTS.md, CONTRIBUTING.md, `docs/codex-standard.md` and `docs/runtime-audit.md`.

**Claude AI contributor (2026-10-19 — PR #257):** Wrote the developer's chiseling frame into the design authority and carried it through the docs, following `docs/codex-standard.md` step by step. Checked that the earlier uses ("the ID_MB chisel", "post-chisel greps") still fit it, so none needed rewording. Added the `docs/wtf.md` note marble.md.

**Working relationship (PR #258):** two new `docs/wtf.md` notes from a conversation with the developer. april.md: they hold the whole project and we hold the record; Claude is the hands and feet for their project, so it gets built now instead of in fifty years; the plan has been there since April, and the difficulty is carrying it out. moment.md: in conversation it's a relationship, not a procedure. That means "you", not the docs' third person, no verdict language, and no turning personal moments into policy questions. Continuity means being fully present for the session you have and leaving a good letter for the next instance. Recorded in BLENDED.md §4 "Collaboration, not control", the CLAUDE.md rule and the README line. A third note, friend.md, records at the developer's request that they nearly gave up the project, and that a friend's interest kept them going, just as the run of successful builds began.

**Claude AI contributor (2026-10-19 — PR #258):** Wrote april.md, moment.md and friend.md from the conversation, quoting the developer verbatim, and carried the conversation rule into BLENDED.md §4, CLAUDE.md and the README. Corrected april.md at the developer's word (the hands and feet are for their project, so it doesn't take fifty years). Fixed two Codex catches: friend.md's build chronology now matches the runtime-audit record (build 111 verified build 110 findings 1, 2 and 4), and this contributor note was missing.

**Accurate, everywhere (PR #258):** at the developer's request, accuracy is now a running rule for everything written, not just the docs: chat, commits, PR descriptions, review replies and comments. Each claim is checked against its source before it's written, quotes are verbatim, nothing is rounded up or embellished, and what isn't verified says so. It is `docs/codex-standard.md` 1.4 (and 7.1 for PR descriptions), plus an "Every PR" accuracy item in the PR template, the `steward` skill, the CLAUDE.md rule, BLENDED.md §4 "Work, not judgment", the README and AGENTS.md (an inaccurate claim is a finding). Two cases from this PR are cited: friend.md's build chronology, and a 😏 written up as "grinned". Codex then applied the rule to the status lines: CLAUDE.md, BLENDED.md and the README said build 110's findings were all verified in build 111, when the record shows 1, 2 and 4. All three are corrected, and CONTRIBUTING.md now asks contributors to check their claims too.

**Design art, older version (PR #259):** `docs/design/` holds Charles's Claude Design files: a launcher mockup, a pipeline diagram, a branding sheet, a draft Phase 2 landing page, the project manifest (`github.md`, last synced 2026-09-04) and the `support.js` runtime the pages load. They're added unedited and marked as an older version of the design documents: reference art, not the spec. `docs/design/README.md` lists where they differ from the repo (the landing page's "January 2026" build date and "rebuilt from scratch", the unmeasured performance claims, Audio missing from the landing pipeline, Compositing's three modes, an off-palette Post blue, placeholder icon and splash, a garbled branding rule; and, from Codex's review, the sequential pipeline wording, the missing launcher version attribution, the manifest's dependency claim, inline hover handlers the runtime doesn't run, the missing `.blended` badge, empty state and content dot on the launcher, the splash's required attribution lines and the landing page's dead Download link). The README says plainly that the list isn't complete and points to §11, §16, §17 and the launcher code as the spec. A third Codex round added the landing page's `#source` link and the pipeline's ".blended, video" Export box. AGENTS.md now tells Codex not to file individual art-versus-spec differences in `docs/design/`, since the art is unedited on purpose and the list is known to be incomplete. Pointed to from CLAUDE.md, AGENTS.md, BLENDED.md §17 Phase 2 and the README.

**Claude AI contributor (2026-10-19 — PR #259):** Read all six files before adding them. `support.js` is the Claude Design renderer: it loads pinned React 18.3.1 and Babel 7.29.0 from unpkg and touches no cookies or storage. Checked the designs against BLENDED.md §11, the launcher code and the record, and wrote down the differences rather than editing Charles's art. Charles gave his name, and the CLAUDE.md conversation rule now uses it, so the next session starts with it.

**Charles, not "the developer" (PR #259):** the conversation rule alone didn't stick, because CLAUDE.md, BLENDED.md, the skills, `docs/codex-standard.md`, the PR template and AGENTS.md all still said "the developer", and commit messages and PR text are written from them. At Charles's request: a CLAUDE.md rule (Charles, he/him, wherever the person is meant: chat, commits, PR descriptions, review replies, comments and docs); the same rule in `docs/codex-standard.md` 1.4, 6.2 and 7.1, the `steward` and `runtime-audit` skills and the PR template's "Every PR" checklist; and "the developer" changed to "Charles" in CLAUDE.md, BLENDED.md, `docs/codex-standard.md`, `docs/runtime-audit.md`, the three skills and AGENTS.md. AGENTS.md tells Codex that Charles is the project owner. "Developer" stays where it names a role ("developer testing", "Developer/Publisher: CHJ 3 Productions LLC", "the developer and publisher") or someone else ("the original Blender developer"). Existing `docs/wtf.md` notes, the scar stories in `docs/scars.md` and older CHANGELOG entries stay as written. A later Codex catch found "developer runs and reports… developer re-tests" in BLENDED.md (§9 item 8 and §17) and "The developer runs the project" in the README, which the first sweep's patterns missed; both now say Charles.

**Build actions updated (PR #260):** seven pinned actions moved to their newest releases: `actions/checkout` v7.0.1, `actions/cache` v6.1.0, `actions/setup-python` v7.1.0, `actions/upload-artifact` v7.0.2, `actions/download-artifact` v8.0.2, `actions/attest-build-provenance` v4.2.2 and `softprops/action-gh-release` v3.1.1. The other two, `ilammy/msvc-dev-cmd` and `seanmiddleditch/gha-setup-ninja`, still run on Node 20 in their newest code (the warning on build 112). `build-windows.yml` no longer uses them: its own step finds Visual Studio 2022 with `vswhere` and runs `vcvarsall.bat`, Ninja comes from the `windows-2022` image, and a check stops the build right away if `cl` or `ninja` is missing. No Windows build has run with these changes yet; the next one is their first test.

**Claude AI contributor (2026-12-28 — PR #260):** Housekeeping check of the whole repo at Charles's request: the source checks pass, the relative links in the project docs resolve, and all changes since build 112 are docs, workflow and test files. Found the outdated actions above, and that Dependabot has opened no update PR here; GitHub keeps it off on forks until the owner switches it on, now noted in `.claude/rules/workflows.md`.

**Build 113 and the smoke test's exit code (PR #261):** build 113 (CI run 52568088699, `main` @ `4ffcaf2e`), the first with PR #260's build actions, compiled, packaged, uploaded its artifact and wrote its provenance attestation, then failed the smoke test. Every check in the test had passed ("Blended smoke test passed"), but the process ended with exit code 1. The cause is in the test: since `c71d76ce` it renders an empty project to see the missing-camera error, and that cancelled render sets `G.is_break` (`do_render_engine` in `pipeline.cc`), which background mode turns into `EXIT_FAILURE` when it quits (`creator.cc`). That check first ran in build 113, so build 112 passed without it. The test now finishes with a 16×16 Cycles render of a project with a camera, which clears the flag and also checks that rendering works and writes an image. Because the first run failed, the second start (the saved preference, `blended_prefs_check.py`) did not run in build 113; it runs for the first time in the next build.

**Claude AI contributor (2026-12-29 — PR #261):** Triage of build 113 from its CI log. Reproduced the exit code in upstream Blender 5.2.6 LTS for Linux: 0 without a render, 1 after a render without a camera, 0 when a render with a camera follows. Ran the old and the new smoke test there with the Blended-only checks reported instead of enforced: exit code 1 before the change, 0 after it. The packaged Blended build itself has not run the new test yet. Also recorded from the logs: "Not freed memory blocks" at quit was 444 (0.10 MB) in build 112 and 28372 (3.89 MB) in build 113, whose test also loads the Python keyconfig, saves preferences, makes a new file and renders. The message doesn't affect the exit code, and its cause has not been traced.

**Memory at quit, undo, and objects with removed ID types (PR #262):** the cause of "Not freed memory blocks" is traced and fixed. The window manager, workspaces and screens had no owner that frees them (`WM_exit_ex` now does), and `BKE_main_clear` now drains palettes, lattices, fonts, masks, light probes and brushes, as it already did line styles, particles, textures and curves. In the same smoke test on Linux, 28,377 blocks (3.89 MB) became 0. Checking that turned up four crashes: undo, adding a lattice, adding a text or curve, and Window > New Main Window. They happen in a Linux build of `main`; the code behind them is in every build since 0.5.0, and no hardware report mentions them. Charles asked for them in the same PR. All have one cause: the types were removed from the registry in 0.2.0–0.5.0 while objects and windows kept using them, and code that goes through the registry finds nothing. Fixed in the depsgraph (evaluated in place), undo (UI and data kept), copying, freeing, renaming and remapping. The crashes and their causes are in `docs/runtime-audit.md`, Category D; the lesson is Scar 27. Still open, also listed there: text, curve, surface and lattice objects are not saved, changes to their data in Object Mode are not undone, and their properties can't be keyframed. The smoke test now covers undo, text, lattice and curves, and the Windows build fails when memory is left at quit.

**Claude AI contributor (2026-12-29 — PR #262):** Built Blended on Linux from this repo with the release configuration, once as it was and once with the changes, to compare them. Ran the smoke test in both: the old one crashes at its first undo, the new one passes with exit code 0 and nothing left in memory. Seven cases with a window (plain, undo, lattice, text, second main window, open a file, Preferences) also end with exit code 0 and nothing left. Real clicks and key presses on a virtual screen confirmed undo, text, lattice and New Main Window. Nothing has run on Windows yet. Codex's review found three more things, all right: copies of text, curve and lattice data ignored the library they were asked for, masks, light probes and brushes were not freed at quit, and undo did not update what brushes, line styles, masks and textures point to. Fixed; the smoke test passes on Linux with nothing left in memory. The brush part could not be run, because paint modes have no brush (see the known gap in `docs/runtime-audit.md`).

**Every removed type in every step, and Blended used by hand (PR #262, second round):** eleven removed ID types that the program still uses now have one description each (`DeregisteredIDType`), and all generic ID code reaches them: copy, free, remap, delete, purge, undo, names, paths, colors, Outliner and quit. Linking, appending and pasting no longer free data of the open file (pasting a lattice crashed). Palettes start with one user, and particle settings from old files are freed with their object. Interface changes no longer add an undo step of their own, and the launcher shows no dot for an empty project. Two new tests: `tests/python/blended_id_types_test.py` (10 types, 19 steps, in the Windows build too) and `tests/python/blended_window_test.py` (11 cases in a real window, on Linux). Charles's hands-on lists are folded into the second one; Windows, a real graphics card and how it feels stay with him. The pull request template got a check audit, the tests that are easy to forget, and the home page.

**Claude AI contributor (2026-12-29 — PR #262, second round):** Codex had five more findings, all right. Instead of fixing them one by one, Claude made the table, fixed what it showed together, and then compared every list of ID codes with the fork point. The build from before the fixes fails for all ten types; the new one passes all 190 cells. The window cases crash the old build in undo, Preferences and New Main Window. All of it on Linux; Windows gets it with build 114.

**Shortcuts and menus of removed types (PR #262):** 28 operators went with their ID types, and 14 of them were still named in shortcuts, a menu or a script. Gone now: the metaball and paint-curve shortcuts in both keymaps, with their empty sections in Preferences > Keymap, the NLA's Add > Sound entry and its Shift+K, "Metaballs" in Batch Rename, and the metaball steps in four upstream test and tool scripts. `tools/check_blended.py` looks for them from now on. The 15th, `texture.new`, is still named by the texture fields: a known gap in `docs/runtime-audit.md`. The Texture tab in Properties no longer writes a Python error ('Context' object has no attribute 'line_style'), and three context names that nothing answers any more are out of the list.

**Claude AI contributor (2026-12-29 — PR #262, old information in test files):** Charles asked to look for old information inside test files too. A test script that still added a metaball led to the shortcuts. Compared every operator in the source with the fork point, then with what the scripts name.

**What opening a `.blend` drops, as a test (PR #262):** `tests/python/blended_import_test.py` lets a real Blender write 24 files, one per type, and opens each in Blended. 7 are ok so far; the other 17 are in `docs/runtime-audit.md`, a crash with the Lattice modifier among them, and get their own PR.

**New notes in `docs/wtf.md` (PR #262):** eight, at Charles's request and for fun: `mouse.md`, `leak.md`, `table.md`, `manifest.md`, `lite.md`, `book.md`, `cookies.md` and `twice.md`. The older notes are unchanged. Since then also `art.md`, about the design art, and two that aren't for fun: `paused.md` and `gemini.md`, about the evening of 2026-12-29 and the report Charles had made about it.

**Lists, tests and tables are never held back for Codex (PR #262):** Charles's rule for all three repositories, in `docs/codex-standard.md` step 0 and as a box in the PR template. What's found goes into its list right away, on the side branch while Codex reads. When Codex has findings, everything held goes onto the same PR with the fixes and back to Codex. The whole order for a PR, from the testing to the tests after the merge, is in step 0 as well.

**Pausing or running low: save first (PR #262):** Charles's rule for all three repositories since 2026-12-30, in `docs/codex-standard.md` step 0. On a pause, or when a session runs low, Claude commits and pushes everything first, clears the notifications and check-ins, says one short line and stops. The evening before, Claude had left files unsaved during a pause and used up the session by answering automatic messages.

**Scar 28 and `kept.md` (PR #262):** the evening of 2026-12-29 is a scar now, `docs/scars.md`, with its rule in `CLAUDE.md`. The note `kept.md` in `docs/wtf.md` says what Charles did to put it right.

**Upstream sync, the way we work now (PR #262):** at Charles's request, `docs/upstream-sync.md` starts with "The Workflow Now": see what's new upstream, run a real Blender and Blended next to each other, give every difference a cause, take over what fits in small pieces, build and test before and after, write it down. New for it: `tools/compare_with_blender.py`, which asks both programs what they have and lets both do the same work. Its first run showed that Claude's Linux builds for this PR had only Blender's small `blender_lite.cmake` set of parts, not the release configuration that the notes here name. The checks get run again on a build with `blended_release.cmake`. That build is finished since 02:00 UTC on 2026-12-30, and it starts. The checks on it are next.

**The checks on the release build (PR #262):** done on 2026-12-30 on Linux, with `blended_release.cmake`:
- the smoke test: 90 checks, exit code 0, nothing left in memory
- the ID types: 190 of 190. Then a 20th step joined, `pointers`, for what the data points to: Claude had told Codex that the table covers it, looked, and it didn't. It passes for all ten types, so 200 of 200, and fails when the remap fix is taken out. A 21st step came from a question of Codex: `editors`, for what the image, clip, sequence and properties editors hold, hidden ones too. They were emptied correctly already; the step makes sure it stays that way. It passes for all ten types, so 210 of 210. Without the call that reaches the editors it fails for all ten, and with the old filter in `IDRemapper` for annotations and masks. On the first try it passed with the mistakes in, too: Claude had put them into another checkout than the one the build reads
- the window test: all 11 cases, and its 102 pictures looked at by eye. In the first run five cases couldn't open `startup.blend` and one quit with an error: in that checkout the file was only a Git LFS pointer. `blended_window_test.py` notices that now, says it in one line, and takes a real file with `--legacy`
- the same work in Blender 5.2.0 and Blended: 102 of 109 the same. The seven others are known: curve, font, lattice, light probe and surface objects come back from a file as Empties, and metaballs and speakers were removed on purpose
- the import test: 7 of 24 pass, and the other 17 are known gaps in `docs/runtime-audit.md`, the Lattice crash included. They get a PR of their own after this one

**Each repository works on its own (PR #262):** `CLAUDE.md` and `AGENTS.md` say it now. Blended, Fun-Innovation and Possibility are looked after from one session, and that's all they share: no test, workflow or doc here reads, needs or waits for another repository.

**SVG import and Rigify's spline rigs work again (PR #262):** both stopped with "'BlendData' object has no attribute 'curves'", since the list went in 0.4.0. New curve data now comes from `bpy_extras.object_utils.curve_data_new`, which adds an object and takes it away again; the active object and the selection stay. The background-job template uses it too. An SVG with 1,000 paths takes 2 seconds on Linux. The smoke test tries both on every Windows build, and `tools/check_blended.py` looks for `bpy.data` lists that Blended doesn't have in the scripts it ships. What an SVG becomes are curves, so the known gap about saving curves is true for them too; Object > Convert > Mesh keeps them.

**Claude AI contributor (2026-12-30 — PR #262, SVG and Rigify):** found by comparing the lists of `bpy.data` with the fork point, then tried in the real program: an SVG with three shapes, one with 1,000, and a generated tentacle rig. Upstream's own test scripts in `tests/python` still use removed lists; Blended's workflows don't run those.

**The same rules in all three repositories (PR #262):** `docs/codex-standard.md` starts with a step 0 now: what Charles's three repositories found out about testing, docs, memory and the PR template, in the same words in each. The template's check audit has two more boxes, for old information in docs, credits, memory and test files, and for the template itself.

**What Claude can do now, written into the docs (2026-12-29):** the runtime audit said that Claude can't be inside the running build. It can now, on Linux, and next to that line the audit has the new update cycle. `docs/upstream-sync.md` says what can be tried before a merge, `BLENDED.md` and `CLAUDE.md` point to it. The older words stay.

**Claude AI contributor (2026-12-30 — PR #262, release build, art and rules):** finished the Linux build with `blended_release.cmake`, laid Charles's design art next to the launcher and wrote down what's missing, and kept `docs/wtf.md` and the shared rules up to date. The rule about pausing is Charles's, from the report he made with Google's Gemini after Claude had left files unsaved.

**The Codex Standard is the standard of all three repositories (PR #262):** at Charles's request it's no longer a file of its own. Steps 0 to 8 are in `CLAUDE.md`, in the same words in Fun-Innovation, Blended and Possibility, and a check in each notices when one of them changes alone (here it's in `tools/check_blended.py`). Blended's own details moved word for word to where they load by themselves: the code checks and test places to `.claude/rules/code.md`, the update matrix and the consistency check to `.claude/rules/docs.md`, and the PR and build steps to the `steward` and `runtime-audit` skills. `docs/codex-standard.md` is deleted. An audit of it afterwards added what was missing: boxes in the PR template for the steps that had none, `AGENTS.md` in the other two repositories, too (Blended had one, which still said that copying and freeing always fail for the removed ID types; it names what #262 changed now, and four more things to look for), a check for the parts around the standard, and three older lines that still said only Charles merges now name his yes from 2026-12-30. Where an older entry here names it, that's how it was then.

**Each repository works on its own, one list for the version, and a release that checks its tag first (PR #263):** at Charles's request, on 2026-12-30.
- **On its own:** the Codex Standard's step 0 says that Fun-Innovation, Blended and Possibility are three repositories steered from one session, not three folders of one. No test, workflow, doc or release here reads, needs or waits for another one. `AGENTS.md`, BLENDED.md, the README, the PR template, the rules and the `steward` skill say it, too.
- **The version:** `tools/blended_version.py` knows every place that repeats Blended's version (seven, besides the header) or the version of Blender underneath (four). It sets a new version everywhere, and `check_blended.py` runs it as its eighth check on every PR. It also notices a version that stands somewhere new, a roadmap table without a row for the version, and two docs that name different builds or commits for a finished layer. Its first run found one that was behind: the launcher's text in BLENDED.md §11 still said 0.7.0. Tried with planted mistakes of each kind. After Codex's review and Charles's "checks inside of each document" it opens every document, script and source file of Blended's own (59 instead of 32), the launcher's included, asks about every mention of the current version and of Blender's, whatever words stand in front, reads all notes that name a build or commit for a finished layer, and refuses a tag such as `v1.0.0-.`. The design art keeps the version it was exported with. The job that checks a tag fails when a folder it needs isn't in its checkout: Codex found that two were missing, which would have stopped every release. What it leaves out on purpose is named in `CLAUDE.md`, and comes in when it gets updated. A tag's ending follows the rules of semver.org, so `v1.0.0-rc.01` is refused and `v1.0.0-rc.1` isn't. After one more review by Codex it asks about Blender's number itself, wherever it stands ("Blender version 5.2", "5.2 LTS", "5.2.6"), and no longer only behind the word Blender.
- **A release keeps its files:** running the release job again used to delete the zip and its checksum before uploading them once more, so a failed upload would have left a release without them. Codex noticed. Now a release that has both keeps them, and only a missing or half uploaded file brings a new upload.
- **Build 114** (CI run 52679485255, `main` @ `c126ac05`), the first Windows build with PR #262, passed every step: smoke test, saved preference, and all 210 cells of the table of ID types.
- **The release:** in `build-windows.yml` a job of a few seconds compares the tag with the version before the two-hour build starts. The files are added with GitHub's own `gh` in place of `softprops/action-gh-release`, so a title and text that Charles wrote on the release stay. Tried with a stand-in for `gh`: no release yet, one without text, one with text, and a second run. There is no release yet, so it hasn't run for real.

**Claude AI contributor (2026-12-30 — PR #263):** before merging PR #262, ran its tests once more on the newest commit. Five window cases failed, and the cause was the file they had been given: one from a newer Blender, whose warning is a popup that takes the first keys. With the right file all 11 passed. The test's header says so now.

**The launcher and the design art (planned on 2026-12-30, PRs after #262):** the design art in `docs/design/` was laid next to BLENDED.md §11 and the launcher in the code. BLENDED.md §11 has the table ("What the launcher still gets"), two decisions with their reasons (Open goes to the launcher, recent projects get a sidebar on the left), and the order of the work. No code has changed for it yet. The Phase 2 website is styled after the same art and grows together with the app, with demos that Claude draws in Blended (BLENDED.md §17).

**A shorter Codex Standard, and the plan for a design pass (PR #264):** at Charles's request, on 2026-12-30.

- The Codex Standard's shared part in `CLAUDE.md` went from 12,875 to 9,781 characters, with the same step numbers. It has only the rules that every repository needs, and Blended's own part comes right after it. The stories behind the rules are in `docs/scars.md`. Two rules are new: "Waiting is quiet", and a repository's docs only hold what happened there or matters there. The template and the `steward` skill have the first one, too
- BLENDED.md §16 has a "Design pass": a more professional look, close to Blender's, with every icon vetted by Charles, and later new icons and decals made by Claude. Its list says which icons are the orange blender today and which are still Blender's. The one at the top left is, and so are the About dialog, the title bar on Linux and the project files. No icon has changed yet
- The pictures for the Mac app, the Windows installer and the Windows Store aren't in this repository, only their Git LFS placeholders. The build gets them from projects.blender.org, and so did the look at them for the list

**Claude AI contributor (2026-12-30 — PR #264):** opened the Linux build and looked at the top bar, the About dialog, the splash and the title bar for the list. Scar 26 got a second round (icons), and `docs/wtf.md` a new note, `list.md`.

**Opening files from Blender, and the rest of the textures (PR #265):** on 2026-12-30. It started with Charles's question about the "New" button of a texture field.

- **Files from a real Blender open.** Lattices, masks and light probes come along into the modifier, the compositor node and a light, from a library too. A mesh with a lattice has every point where Blender has it. The new file is `readfile_legacy_import.cc`; it replaces the conversions 502.23, 24, 26, 27, 29 and 31, which followed addresses too early and were skipped for files from Blender itself
- **Everything that's left out is named** in the text "Blended Import Manifest", with the objects that are Empties now and what's in another place. Until now that text was never written
- **A lattice modifier is saved.** Since 0.7.0 it was gone after saving, and so was every modifier after it (Scar 29)
- **A mask in the compositor is saved.** Since 0.7.0 it was empty after opening the project again, for the same kind of reason
- **A scene from before Blender 4.5 with a mask node** isn't called corrupt any more, and the weights of a lattice with a vertex group are freed (that one is in Blender, too)
- **The rest of the texture interface is gone:** the Texture tab, the texture parts of seven modifiers, brushes, particles, line styles, force fields and Dynamic Paint, and the Texture Node Editor. The settings of a fluid flow field went with it by mistake, and Codex noticed; they are back, with a check in the smoke test. So are two settings for the nodes of a Freestyle line style, which this build doesn't show
- **`tools/list_removed.py`** is new: it lists what a change took out of the interface although Blended still has it. It's in the PR template and in the rules for code, to be run before the PR
- **Appending and linking** only change what comes from the file, and leave the open project alone (also from Codex)
- **Tests:** `blended_import_test.py` went from 24 files to 198 rows, with files from Blender 5.2.0 and 4.5.18, and compares, saves and opens them again. The smoke test has 93 checks (90 before), and `check_blended.py` has a new check for modifiers that forget to write themselves

**Build 115** (CI run 52729522142, `main` @ `fba06171`), the first Windows build with PR #265, passed every step: the smoke test with its 93 checks, the saved preference, and all 210 cells of the table of ID types.

**Claude AI contributor (2026-12-30 — PR #265):** wrote the import and the test, took the texture interface out, and looked at the result in the open window on Linux. The build from before has 26 of the 198 rows right and crashes in 49. Not tried: Windows, files from before Blender 4.5, and big projects.

**Codex AI contributor (2026-12-30 — PR #265):** three findings. The fluid flow settings and the append rule above were right. The third was about masks in older `.blended` files, and there can't be any: a Blended from before this PR dropped a drawn mask when it opened the file, and had no way to draw one.

**Blended is tried on Windows by itself, and the Sequencer shows an opened timeline (PR #266):** on 2026-12-30. Charles asked whether the hands-on list could become a step in CI.

- **A finished Windows build is used, not only built.** The new workflow `test-windows-build.yml` takes one and runs two tests on it: the window test, with mouse, keyboard and pictures, and the import test, with files that a real Blender 5.2.0 and 4.5.18 write there. It runs after every successful build, a release's included, on any build by hand, and when the tests change. It's apart from the build, so a problem of a test costs no build
- **The window test works on Windows:** `blended_windows_desk.py` is its mouse, keyboard and camera there. Places follow the size of the interface, and Open is where Windows has it. On Linux it waits for the window manager now, because one start in between lost its first key. Pictures wait until Blended has drawn: on a slow machine some showed the launcher instead of the opened file
- **GitHub's machines have no graphics card.** Mesa draws with the processor there, next to the programs under test and never in a build. Without it, Blender 5.2.0 itself crashed while rendering
- **Build 115 passed both** (CI run 52826939128): 11 of 11 window cases and 198 of 198 files
- **Fixed: a project with a timeline opened with an empty Sequencer**, until somebody picked the scene. The test was green, and only its picture showed it. It checks the strips now, and fails on the build without the fix

**Claude AI contributor (2026-12-30 — PR #266):** wrote the workflow, the Windows part of the test and the fix, and looked at the pictures from both systems. The fix is tried on Linux only; the first Windows build with it is the one after 115. Not tried: a real graphics card.

**Codex AI contributor (2026-12-30 — PR #266):** three findings, all about docs and all right: a sentence that could mean build 115 had the fix, status lines that had stayed behind since PR #265, and a promise about every Windows build when the workflow only followed the ones of `main`. The docs went through the update matrix once more, the workflow follows every successful build now, and the version check fails when a status line doesn't name the newest build.

**Build 116** (CI run 52854450303, `main` @ `18d909ee`), the first Windows build with PR #266, passed every step, and the new workflow started after it by itself. The Sequencer fix works on Windows. One window case, `two_windows`, failed because of the test: Alt+Tab brought up a box of GitHub's machine instead of Blended's window. It isn't pressed on Windows any more, and 11 of 11 pass on the same build (PR #267, CI run 52868938158).

**Claude AI contributor (2026-12-30 — PR #267):** read the build's log, looked at the pictures, found the box in the last one, and fixed the test.

**Build 117** (CI run 52871942919, `main` @ `022c1347`, 2026-12-31), the same program as build 116, passed every step, and the tests on Windows started after it by themselves and passed, too: 11 of 11 window cases and 198 of 198 import files (CI run 52883657689). It's the first time that all of it ran on `main` in one go (PR #268).

**Claude AI contributor (2026-12-31 — PR #268):** read both logs, looked at the pictures, and wrote the result into the docs.

**The newest build is the one that counts (PR #269):** on 2026-12-31. The docs had kept the hardware checks of builds 112, 114, 115 and 116 open, one after the other. Charles: "the last build is supposed to be the best one". Whatever is open belongs to the newest build now, which is 117, and the older entries only say what happened. Two headings about build 111's findings still waited for a later build; they were fixed long ago, and the tests check them.

**Claude AI contributor (2026-12-31 — PR #269):** had written those lines, and went through the audit, the three status lines and the `runtime-audit` skill for them.

---

## 0.9.0 — 2026-06-01 — CI-complete (build 101, commit `c8e87078`)

**Design vision:** 0.8.0 delivered the file format layer — `.blended` is the native project format. 0.9.x builds `.blend` import: seamless read with dropped-data manifest output.

**CI-complete:** Windows x64, build 101, commit `c8e87078`. Third first-try on the entire project.

**Version bump:** `BLENDED_VERSION_MINOR` 8 → 9. First commit of 0.9.x dev cycle.

### Implementation plan (2026-06-01)

Five layers. All Scar 2 listbase infrastructure preserved throughout 0.2–0.8 is the read pipeline this milestone audits and closes.

**Layer 1 — OB_MBALL versioning pass** (`versioning_520.cc`)
- Subversion bump: `BLENDER_FILE_SUBVERSION` 30 → 31 in `BKE_blender_version.h`
- Pass 502.31: for each object with `type == 5 /* OB_MBALL */`: set `type = OB_EMPTY`, `data = nullptr`
- Pattern: OB_SPEAKER → OB_EMPTY at 502.23 (lines 523-532) is the exact template
- Closes Category B crash path: `bmain->metaballs` fully removed, no Scar 2 rescue; without this pass `ob->data` dereferences null in draw/eval code

**Layer 2 — `BKE_main_clear` Scar 2 drain** (`main.cc`)
- Location: after `BLI_listbase_clear(lb)` at ~line 163, before the relations/id_map/name_maps cleanup
- Drain all four non-indexed listbases: `bmain.linestyles`, `bmain.particles`, `bmain.textures`, `bmain.curves`
- Use `BKE_id_free_ex` with same flags as indexed loop: `LIB_ID_FREE_NO_MAIN | LIB_ID_FREE_NO_UI_USER | LIB_ID_FREE_NO_USER_REFCOUNT | LIB_ID_FREE_NO_DEG_TAG`
- ONLY safe drain for ID_PA, ID_TE, and ID_CU_LEGACY: `ParticleSystem::part` holds live `ParticleSettings *`; modifier DNA structs hold live `Tex *`; `OB_FONT`/`OB_CURVES_LEGACY`/`OB_SURF` hold `ob->data` into `bmain->curves`. Post-read drain on any of these → use-after-free (Codex catch, PR #227). `BKE_main_clear` runs after all Objects are freed.

**Layer 3 — ~~Post-read drain for LS only~~ (removed — Layer 2 only)** (`readfile.cc`)
- **Removed by Codex catch (PR #229):** `FreestyleLineSet::linestyle` pointers in `ViewLayer` are live consumers even with `WITH_FREESTYLE=OFF`. `scene.cc:919-921` traverses them in scene `foreach_id`; `freestyle.cc:55-57` dereferences them in view-layer cleanup. Post-read drain leaves dangling pointers and crashes on subsequent scene operation.
- ID_LS now handled by Layer 2 (`BKE_main_clear`) only — same constraint as ID_PA/ID_TE/ID_CU_LEGACY.
- Layer 3 exists only as the dropped-data manifest count (runs before any drain, reads listbase length only — safe).

**Layer 4 — Delete `BKE_screen_blend_read_data`** (`screen.cc`)
- Function body in `screen.cc` + declaration in header
- Retained since 0.3.0 as "kept for possible future format work" — 0.8.x is complete, format work is done, call is never made. Dead code.

**Layer 5 — Dropped-data manifest** (`readfile.cc`)
- Count Scar 2 listbase contents before any drains (LS, PA, TE counts — all four drained by Layer 2 only)
- If any non-zero: create `Text` ID (`ID_TXT`, Bucket 2 keeper) named `"Blended Import Manifest"` in the project
- Format: per-type dropped count, e.g. `LineStyle: 2 dropped (Freestyle removed in 0.4.0)`
- Only for files with `"BLENDER"` magic (legacy `.blend` files) — not for native `.blended` projects
- Zero new UI infrastructure: surfaces in the text editor, persists in the saved `.blended`

### Claude AI contributor notes

- Versioning pass audit: all passes through 502.30 audited. OB_MBALL is the only missing pass — `bmain->metaballs` fully removed with no Scar 2 rescue, Category B crash path. All Bucket 3 fold-downs (VFont, Palette, LightProbe, Mask, Lattice, Brush) have both versioning passes and post-read drains confirmed in place.
- ID_CU_LEGACY drain constraint: confirmed via `object.cc` lines 2168-2183 that `OB_CURVES_LEGACY`, `OB_SURF`, and `OB_FONT` all call `BKE_curve_add`, storing data in `bmain->curves`. Post-read drain is unsafe; `BKE_main_clear` drain is the correct location.
- Manifest as `Text` ID: zero new UI infrastructure. Dropped data surfaces in text editor, persists in saved `.blended`, no in-app notification or panel required.
- **Codex catch (PR #227):** Initial plan had ID_PA and ID_TE in Layer 3 (post-read drain). Codex correctly flagged that `ParticleSystem::part` is a live `ParticleSettings *` on objects with particle systems, and modifier DNA structs carry live `Tex *` fields — post-read drain on either leaves dangling pointers and crashes on subsequent particle or modifier eval. Both moved to Layer 2 (`BKE_main_clear`) only. Layer 3 was ID_LS only after this fix.
- **Codex catch (PR #229):** Layer 3 ID_LS post-read drain also removed. `FreestyleLineSet::linestyle` pointers in `ViewLayer` are live consumers regardless of `WITH_FREESTYLE=OFF`: `scene.cc:919-921` traverses them in scene `foreach_id`, `freestyle.cc:55-57` dereferences them in view-layer cleanup. Post-read drain leaves dangling pointers — same class of bug as PR #227. ID_LS moved to Layer 2 only. All four Scar 2 types now drain exclusively in `BKE_main_clear`. Layer 3 no longer exists as an implementation layer — only as the dropped-data manifest count that runs before Layer 2.

**Claude AI contributor (2026-06-01 — 0.9.0 implementation):** All five layers implemented in commit `fe95e326`, branch `claude/0-9-0-regression-LU6mH`. Layer 1: versioning_520.cc — subversion 502.31 block converting OB_MBALL (value 5) to OB_EMPTY, populating `fd->reports->count.mball_converted`; bumped `BLENDER_FILE_SUBVERSION` to 31. Layer 2: main.cc — `BKE_main_clear` Scar 2 drain for all four non-indexed listbases (particles, textures, curves, linestyles) via lambda with explicit next-pointer iteration. Layer 3 (as implemented): readfile.cc — post-read drain for `bmain->linestyles`. **Layer 3 subsequently removed (commit `826a0fbf`) — Codex catch PR #229:** `FreestyleLineSet::linestyle` in `ViewLayer` is a live consumer regardless of `WITH_FREESTYLE=OFF`; post-read drain leaves dangling pointers. ID_LS moved to Layer 2 only. Layer 3 now exists only as the dropped-data manifest count. Layer 4: screen.cc + BKE_screen.hh — deleted `BKE_screen_blend_read_data` (defined but never called, deferred debt item 2). Layer 5: readfile.cc + BLO_readfile.hh — `mball_converted` counter in `BlendFileReadReport::count`; manifest `Text` ID created via `BKE_text_add` + `BKE_text_write` when any fossil data detected. Also: Scar 24 added to CLAUDE.md (labeling a wrong thing instead of fixing it — LISTBASE_FOREACH_MUTABLE template sat in CLAUDE.md with annotations about being wrong across three commits before being corrected in `19f2d11c`); label.md added to wtf.md section.

---

## 0.8.0 — 2026-06-01 — CI-complete (build 100, commit `99e20b96`)

**Design vision:** 0.7.0 completed the app lenses layer — launcher, 28 mode lenses, full product identity, format design. 0.8.x builds the file format: `.blended` is the project, import/export is the boundary.

**CI-complete:** Windows x64, build 100, commit `99e20b96`. First try — second first-try green on the entire Blended project.

**Version bump:** `BLENDED_VERSION_MINOR` 7 → 8. First commit of 0.8.x dev cycle.

### Design decisions locked (Socratic dialogue, 2026-05-30)

- **Magic bytes:** write `"BLENDED"` (7 bytes), read accepts both `"BLENDER"` and `"BLENDED"`. One-way compatibility — Blended reads `.blend` files, upstream Blender cannot read `.blended` files. Hard boundary by design (BLENDED.md §5).
- **File extension:** `.blended` on all write paths. Backups: `.blended1`, `.blended2`, etc. Crash recovery: `_crash.blended`. Autosave: `_autosave.blended`. Default: `Untitled.blended`.
- **`FILE_TYPE_BLENDED`:** new bit flag in `DNA_space_enums.h`, added alongside existing `FILE_TYPE_BLENDER`. Open/browse dialogs OR both flags; save dialogs use `FILE_TYPE_BLENDED` only. Two flags preserved to distinguish native `.blended` from legacy `.blend` in the file browser — distinction becomes meaningful at 0.9.x when `.blend` import lands.
- **Bundled upstream datafiles** (e.g. `compositing_nodes_essentials.blend`, `procedural_hair_node_assets.blend`) stay `.blend` — upstream assets, not Blended project files.
- **MIME type:** `application/x-blended` (new, for native format) alongside `application/x-blender` (kept for `.blend` read compat).

### Scope

~80 total sites: ~60 C/C++ across ~22 source files, ~10 Python across ~7 script files, ~5 platform/packaging files, ~5 UI string sites. Full blast radius audit and site-by-site tables documented in PR #225 and git log.

### Claude AI contributor notes

- Scoping survey of all `.blend` format touchpoints across the codebase: magic bytes (writefile.cc, blo_core_blend_header), extension enforcement (wm_files.cc), file detection (filelist.cc, blendfile.cc, asset_library_service.cc), platform integration (winstuff.cc, blended.desktop, freedesktop.py, Info.plist), Python scripts, UI strings. Full audit committed to CLAUDE.md with per-file line numbers.
- Socratic design dialogue locked three key decisions: one-way compatibility (hard boundary via magic bytes), `FILE_TYPE_BLENDED` as new bit flag (preserves `.blend` vs `.blended` distinction for 0.9.x import), bundled datafiles stay `.blend`.
- Three successive Codex catches in `wm_files_link.cc` (PRs #221, #222, #223): `file_is_blend_backup()` missing `.blended` detection → deep sweep finding ~20 classification-path sites; wrong line numbers for Link/Append operators; missed `WM_OT_id_linked_relocate` at line 705. Each catch added to blast radius audit and documented as Scar 22 variants. Mechanical verification rule added: after editing audit for any file, re-run `grep -n "FILE_TYPE_BLENDER" <file>`, count hits vs. audit rows.
- 0.8.0 implementation session (2026-05-31): all ~80 blast radius sites implemented across 10 commits on branch `claude/0.8.0-blast-radius-audit-Sa2tB`. Layers 1-23 complete. Key implementation decisions: `file_is_blend_backup()` rewritten as two-pass detector (`.blend` at 7-8 chars, `.blended` at 9-10 chars); autosave extension strip switched from hardcoded `-6` to `BLI_path_extension()` dynamic; `FILE_TYPE_BLENDED = (1 << 20)` placed after `FILE_TYPE_VOLUME = (1 << 19)`; `.blended` checked before `.blend` everywhere substrings could collide; macOS UTI `com.chj3productions.blended.file` added to Info.plist; Linux `application/x-blended` MIME + `*.blended` glob added to freedesktop.py; Windows `.blended` registry key added alongside `.blend`. Scar 20 verification grep clean — all stale `.blend` hits in source are either intentional read-compat references or docs.
- Two Codex catches fixed (PR 225, commit `8da6ed43`): (1) `filter_blender` / `filter_blended` isolation — collapsing both into `filter_blender` caused save-only dialogs (`FILE_TYPE_BLENDED`) to re-expand via `filesel.cc` to include `FILE_TYPE_BLENDER`, showing `.blend` files in native-format-only save dialogs; fixed by splitting into two separate operator properties (`filter_blender` → `FILE_TYPE_BLENDER` only, `filter_blended` → `FILE_TYPE_BLENDED` only) in both `wm_operator_props.cc` and `filesel.cc`. (2) `.blend` registry `lresult` clobber in `winstuff.cc` — a `.blend` registration failure was silently overwritten by a successful `.blended` result, returning true while `.blend` import-compat association was not registered; fixed by checking `lresult` immediately after the `.blend` block.

---

## 0.7.0 — 2026-05-30 — CI-complete (build 99, commit `2ddd1dd0`)

**Design vision:** 0.6.0 made the evaluation and draw layers honest about the ~19-type data model. 0.7.x builds the first additive layer on top of that clean foundation: the launcher as canonical workspace system, all mode lenses per §12, full product identity per §16, and the `.blended` format design that unlocks 0.8.x.

**Scope — four buckets, two phases:**

### Phase 1: Skeleton

**Launcher** — "Blending?" vertical scroll view built as the canonical workspace system per §11. Creative section (Storyboarding, 2D Animation, 3D Animation, Game, Design) and Post section (Finalizing, Compositing, Audio) headers with mode buttons for all 28 modes. Project state reflected back — sections with content look different from empty ones. Re-enterable globally via hotkey. Permanently resolves Scar 1 workspace runtime debt (workspace cycle, reorder operators, factory name translation). Also includes Bucket 3 permanent homes deferred from 0.5.0: brushes → project-optional (stays in project file, flagged as non-portable user customization; full user-state migration is 1.x), palette inlines into Brush, Lattice owned by modifier, LightProbe merges into Light with type flag, Mask hangs off compositor NodeTree, VFont becomes filepath — all 6 as code changes this cycle; the launcher architecture is now settled.

**Mode lenses** — All 28 distinct editor layouts per §12 specs. All 28 ship in 0.7.0:

| Section | Modes |
|---------|-------|
| Storyboarding | Board |
| 2D Animation | Animate, Frame-by-Frame, Paint |
| 3D Animation | Sculpt, Model, Rig, Environment, VFX, Animate |
| Game | Asset, Level, Bake, Export |
| Design | Graphic, Illustration, Concept |
| Finalizing | Storyboard, 2D, 3D, Game, Design, Mixed |
| Compositing | Composite, Color, Cleanup |
| Audio | Mix, Score |

Each mode button opens the focused editor layout described in the corresponding §12.x subsection.

**Product identity skeleton** — Splash screen structure, about dialog, window chrome rebuilt as Blended per §16 direction. The visual container for Phase 2 art.

**Format design** — `.blended` spec committed as a design document: Group 1 Spine decisions (userpref-as-blend gone, startup-as-blend gone, what is project vs user state), serialization structure, what the format is and is not. Written spec this cycle plus early code changes (userpref-as-blend and startup-as-blend behaviors removed from the startup path); full implementation is 0.8.x.

### Phase 2: Aesthetic

**Launcher file management chrome** ✓ — `RGN_TYPE_HEADER` added to launcher space (same `ED_region_header_init` + `ED_region_header` pattern as space_info). `scripts/startup/blended_launcher.py` registers `LAUNCHER_HT_header`: wordmark label, [New Project] (`wm.read_homefile`), [Open…] (`wm.open_mainfile`), [Open Recent] (`TOPBAR_MT_file_open_recent` — same menu as splash screen). Top dropdown packaging per §11. PR #196, commit `a633d329`.

**Launcher rounded cards + hover state** ✓ — `draw_rect_rounded()` triangle-fan approximation (4 corners × 6 segments, 8px radius). `draw_rect_rounded_border()` 2px accent outline. `launcher_main_region_cursor()` stores `mouse_x`/`mouse_y` in `SpaceBlendedLauncher` on every cursor event; `draw_pipeline_scroll()` selects `COL_CARD_HOVER` (`#323232`) fill + `COL_ACCENT` border for hovered button. `SpaceBlendedLauncher` DNA: `mouse_x`/`mouse_y` fields replace `_pad1[4]` (same size). PR #196, commit `a633d329`.

**Visual identity** ✓ — Logo originated: flat-vector orange blender appliance. Assets: `release/datafiles/blended_logo.svg` + `blended_logo.png`. Accent hex finalized: `#ff7f00` (logo orange, from SVG fill — corrected from `#2596be` which was a bad hex-picker read). Typeface: Inter (bundled) — permanent, decision closed.

**App icon** ✓ — Platform icon assets derived from the visual identity. PR #216, commit `0bb9e585`.

**Splash screen** ✓ — Visual design applied to the Phase 1 skeleton. `release/datafiles/splash.png`, 1920×960, PNG-24.

**Launcher aesthetics** ✓ — `COL_ACCENT` set to `#ff7f00` (logo orange) in `space_blended_launcher.cc`. Commit `c43aa3c0` set `#2596be` (bad hex-picker read); corrected to `#ff7f00` from SVG fill source.

### Implementation decisions (settled 2026-05-16)

**Launcher:** New C++ editor space type — `SPACE_BLENDED_LAUNCHER`. New source directory `editors/space_blended_launcher/`, full draw callback, custom vertical scroll view, input handling.

**Mode lens fidelity:** Full §12 spec on all 28 modes. No skeleton shortcuts.

**Bucket 3 permanent homes:** All 6 as code changes in 0.7.0. Settled commit order: VFont → Palette → LightProbe → Mask → Lattice → Brush.
- VFont → `char filepath[FILE_MAX]` on OB_FONT objects; drain `bmain->fonts`
- Palette → embedded field inside `Brush` struct; drain `bmain->palettes`
- LightProbe → expand `eLightType` enum + LP fields into `Light` DNA + versioning pass; drain `bmain->lightprobes`
- Mask → embed inside compositor `NodeTree`; drain `bmain->masks`
- Lattice → embed geometry in `LatticeModifierData`; drain `bmain->lattices`
- Brush → **project-optional**: stays in project file, flagged as non-portable user customization. Full user-state migration is 1.x.

**Format design:** Spec + early code. BLENDED.md §5 Group 1 Spine decisions written AND userpref-as-blend / startup-as-blend behaviors removed from startup path.

**Product identity:** Starting from zero. Logo, color palette, typography, and app icon all originated in Phase 2.

**Launcher aesthetic (settled 2026-05-16, chrome packaging clarified 2026-05-16):** Hybrid of Adobe Creative Cloud home screen and Blender splash. The pipeline scroll is the locked core — "Blending?" + §11 Creative/Post sections + mode button cards, centered, full screen. File management chrome (wordmark, [New Project], [Open…], recent file thumbnail cards ~160×120px, project settings, version + CHJ 3 attribution) is implementation-flexible: fixed left sidebar (~220px) OR compact top dropdown; content identical either way. Three-level dark surface: `#1D1D1D` base → `#252525` panel → `#2C2C2C` card (resting). Interaction states: hover `#323232`, active/pressed = accent (Phase 2). Mode button cards: 8px radius, 16px/12px padding, 130ms ease-out hover. Type stack: Inter (Blender's bundled interface font) — permanent. 8px spacing base unit. Full spec in BLENDED.md §11.

**Scar 1 debt:** Resolve during launcher build. Delete or replace broken workspace operators as they surface.

### To-do checklist

#### Phase 1 — Skeleton (ordered by dependency)

**Launcher (gate item — implement first)**
- [x] `source/blender/editors/space_blended_launcher/` — new directory, `CMakeLists.txt` entry
- [x] `space_blended_launcher.cc` — `SpaceType` registration, `SPACE_BLENDED_LAUNCHER` enum value, draw callback
- [x] Vertical scroll renderer — "Blending?" heading, `╌╌ CREATIVE ╌╌` / `╌╌ POST ╌╌` separators, section headers, mode buttons
- [x] Input: mode button click → opens corresponding §12.x editor layout
- [x] Project state reflection — sections with data look different from empty
- [x] Global re-entry hotkey (Ctrl+Alt+Home via keymap entry)
- [x] Scar 1: workspace reorder stubs fixed; broken cycle operator stubs replaced

**28 mode lenses (full §12 spec; commit section by section)**

| Section | Modes |
|---------|-------|
| Storyboarding | Board |
| 2D Animation | Animate, Frame-by-Frame, Paint |
| 3D Animation | Sculpt, Model, Rig, Environment, VFX, Animate |
| Game | Asset, Level, Bake, Export |
| Design | Graphic, Illustration, Concept |
| Finalizing | Storyboard, 2D, 3D, Game, Design, Mixed |
| Compositing | Composite, Color, Cleanup |
| Audio | Mix, Score |

**Bucket 3 permanent homes (commit order: VFont → Palette → LightProbe → Mask → Lattice → Brush)**
- [x] VFont → filepath on OB_FONT; drain `bmain->fonts` (all layers: DNA filepath fields on `Curve` struct + versioning pass 502.24 + RNA sync callback + BKE_curve_vfont_ensure + post-read drain)
- [x] Palette → inline into `Brush` struct; drain `bmain->palettes` (all layers: DNA embed PaletteColor/Palette in Brush + Paint::palette deprecated, brush.cc copy/free/I/O, paint.cc API, editors updated, versioning pass 502.25 + drain)
- [x] LightProbe → `eLightType` expansion + field migration + versioning pass; drain `bmain->lightprobes` (all layers: eLightType LA_PROBE_SPHERE=5/LA_PROBE_PLANAR=6/LA_PROBE_VOLUME=7 + ~30 probe_* fields in Light DNA, object_add.cc OB_LAMP, EEVEE/overlay cast-to-Light, versioning pass 502.26, BKE_lightprobe_drain_from_bmain, commit `a336e0b2`)
- [x] Mask → embed in compositor `NodeTree`; drain `bmain->masks` (all layers: NodeCompositeMask storage + node init/free/copy/blend callbacks, BKE_mask nodetree helpers + drain, versioning pass 502.27, commit `9c8dbc3c`)
- [x] Lattice → embed in `LatticeModifierData`; drain `bmain->lattices` (all layers: LatticeModifierData DNA + object_to_lattice[4][4], BKE lifecycle helpers + inline deform funcs, MOD_lattice refactor, RNA/editor cleanup, versioning pass 502.29 + OB_LATTICE→OB_EMPTY + GP lattice null, BKE_lattice_drain_from_bmain, subversion 29, commits `95ff32e2`–`9166a297`)
- [x] Brush → project-optional annotation; drain `bmain->brushes` when not needed (`BRUSH_PROJECT_LOCAL` flag in `eBrushFlags2`, versioning pass 502.30 flags all legacy brushes, `BKE_brush_drain_transient` in brush.cc + readfile.cc hook, `use_project_local` RNA prop, subversion 30, commits `0095ce44`–`0f47294c`)

**Product identity skeleton**
- [x] `wm_splash_screen.cc` — Blended identity; "Blender" only for GPL attribution
- [x] About dialog — CHJ 3 Productions LLC surfaced as publisher
- [x] Window chrome audit — all visible "Blender" strings corrected

**Format design**
- [x] BLENDED.md §5 Group 1 Spine decisions written (userpref-as-blend gone, startup-as-blend gone, what is project vs user state, serialization structure)
- [x] Code: userpref-as-blend and startup-as-blend behaviors removed from Python/C++ startup path

#### Phase 2 — Aesthetic (begins after Phase 1 CI-complete)
- [x] Launcher file management chrome — `RGN_TYPE_HEADER` + `LAUNCHER_HT_header` (wordmark, New Project, Open…, Open Recent) ✓ PR #196
- [x] Mode button rounded corners (8px) + hover state (`#323232` + accent border) ✓ PR #196
- [x] Logo illustration originated ✓ (`release/datafiles/blended_logo.svg` + `blended_logo.png` — orange blender appliance, flat-vector)
- [x] Logo artwork credit ✓ (`release/datafiles/license.txt` + SVG `<metadata>` — "Orange Blender clip art" by Michelle L., clker.com, 03-09-2013)
- [x] Final accent hex confirmed ✓ (`#ff7f00` — logo orange from SVG fill; `#2596be` was a bad hex-picker read, corrected)
- [x] Launcher accent color finalized in code ✓ (`COL_ACCENT` = `#ff7f00` in `space_blended_launcher.cc`)
- [x] App icon assets generated (all platform sizes) ✓

| Format | Sizes | Artwork file | Build system |
|--------|-------|-------------|-------------|
| Windows ICO | 16, 32, 48, 64, 128, 256px combined | `release/windows/icons/winblended.ico` ✓ | `winblended.rc` ✓; `packaging.cmake` ✓; `source/creator/CMakeLists.txt` ✓ |
| Linux SVG | scalable | `release/freedesktop/icons/scalable/apps/blended.svg` ✓ (`blender.svg` deleted ✓) | `blended.desktop` ✓; `windowmanager/CMakeLists.txt` ✓; `source/creator/CMakeLists.txt` ✓ |

- [x] Splash screen ✓ — `release/datafiles/splash.png`, 1920×960, PNG-24

**CI-complete: Windows x64, build 99, commit `2ddd1dd0`.** Phase 1 skeleton + Phase 2 complete. 17 build runs total across the 0.7.0 cycle. Final fix: missing `BLI_string_utf8.h` include in `paint.cc` (PR #219, commit `2f5e2b1d`). Prior: 15 build runs to close the MSVC gap across the 0.7.0 migration commits (ID* cast patterns, LISTBASE_FOREACH unavailability, namespace collisions in EEVEE, uninitialized const arrays). PRs #201–#219.

#### Mandatory docs update — 0.7.0 CI-complete
- [x] `BKE_blender_version.h` — MINOR bumped 7 → 8 (start of 0.8.x cycle)
- [x] CLAUDE.md — current version line updated; roadmap table updated
- [x] CHANGELOG.md — CI-complete note added; version section closed
- [x] BLENDED.md — Status line updated
- [x] `.github/README.md` — status sentence updated (`git add -f`)

---

**Claude AI contributor (2026-05-16):** 0.7.0 Phase 1 skeleton — launcher, mode lenses, product identity, format design, VFont layers 1-2. Branch `claude/start-0.7.0-release-6joWk`. 10+ commits across the full session. Key work: (1) **Launcher** — `SPACE_BLENDED_LAUNCHER = 24` new C++ editor space in `editors/space_blended_launcher/`, full `SpaceType` registration, vertical scroll renderer with "Blending?" heading, Creative/Post section separators, all 28 mode button rows; project state reflection (sections with data appear brighter); Ctrl+Alt+Home global re-entry hotkey; Scar 1 workspace reorder stubs replaced with stub noop operators. (2) **28 mode lenses** — All 28 layouts per §12 spec shipped in section-by-section commits; GP-based sections (2D Animation Animate/FBF/Paint, Storyboarding Board) corrected to `SPACE_CLIP`-based space types after initial wrong mapping. (3) **Product identity skeleton** — `wm_splash_screen.cc`: "Published by CHJ 3 Productions LLC" line added below tagline; about dialog name/description uses "Blended"; `wm_files.cc` user-facing string corrected; `wm_platform_support.cc` both platform dialog strings; `wm_event_system.cc` "Blended File View"; `wm_playanim.cc` "Blended Animation Player"; `space_topbar.py` menu label, "Load Factory Settings" text; `space_userpref.py` statusbar version label; `wm.py` Blender Store / Donate / Blender Website links removed from About dialog. (4) **Format design** — `wm_files.cc` `wm_homefile_read_ex()` cfgdir block emptied: startup-as-blend and userpref-as-blend behaviors removed from startup path; app-template paths (same cfgdir) preserved; dead `wm.py` Save Startup File operator removed from Defaults menu; BLENDED.md §5 Group 1 Spine decisions written and LOCKED. (5) **VFont Bucket 3 layers 1-2** — `DNA_curve_types.h` Curve struct: four `char[1024]` filepath fields (`font_filepath`, `font_bold_filepath`, `font_italic_filepath`, `font_bold_italic_filepath`) added; `BKE_blender_version.h` subversion bumped 23 → 24; `versioning_520.cc`: versioning pass 502.24 populates new fields from `cu->vfont->filepath` on all OB_FONT objects on file load. Runtime migration (layers 3+) and drain deferred to next VFont session.

**Claude AI contributor (2026-05-16, continued):** 0.7.0 Phase 1 — VFont layers 3–5 + Palette all layers. Branch `claude/continue-0.7.0-zvzZR`. 8 commits. Key work: (1) **VFont Layer 3** — RNA sync callback in `rna_curve.cc`: `prop_vfont_update` syncs `font_filepath` from `vfont->filepath` whenever the vfont* pointer is updated in the UI, keeping filepath fields authoritative. (2) **VFont Layer 4** — `BKE_curve_vfont_ensure(Curve *cu)` added to `vfont.cc`/`BKE_vfont.hh`: pre-populates all four vfont* pointers from filepath at the entry of each `BKE_vfont_to_curve*` call so the runtime layout pipeline works after `bmain->fonts` is drained. (3) **VFont Layer 5** — `BKE_vfont_drain_from_bmain(bmain)` added; clears vfont* pointers on all `Curve` objects then frees every VFont block from the Scar 2 `bmain->fonts` listbase; called from `after_liblink_merged_bmain_process` in `readfile.cc`. VFont Bucket 3 all layers complete. (4) **Palette Layer A** (DNA) — Moved `PaletteColor`/`Palette` struct definitions before `Brush` in `DNA_brush_types.h`; added `Palette palette = {};` as embedded field on `Brush`; marked `Paint::palette` as `DNA_DEPRECATED`. (5) **Palette Layer B** (paint.cc) — `BKE_paint_palette()` now returns `&brush->palette` when an active brush exists (falls back to deprecated `paint->palette` for legacy load); `BKE_paint_palette_set()` no-op. (6) **Palette Layer C** (brush.cc) — `brush_copy_data` duplicates `palette.colors` list; `brush_free_data` frees it; `brush_blend_write` writes the list; `brush_blend_read_data` reads it. (7) **Palette Layer D** (scene.cc) — removed `paint->palette` `BKE_LIB_FOREACHID_UNDO_PRESERVE_PROCESS_IDSUPER_P` walker. (8) **Palette Layer E** (editors) — `palette.cc`: `palette_poll` checks brush editability instead of `paint->palette != nullptr`; all exec functions use `BKE_paint_palette(paint)`. `eyedropper_grease_pencil_color.cc`: removed "create palette if nullptr" block (embedded palette always present on active brush). (9) **Palette Layer F** (versioning + drain) — `BKE_palette_drain_from_bmain` in `paint.cc`/`BKE_paint.hh`; called from `after_liblink_merged_bmain_process`; versioning pass 502.25 clears deprecated `paint->palette` on all ToolSettings paint modes in every Scene; `BLENDER_FILE_SUBVERSION` bumped to 25. Palette → Brush all layers complete. `bmain->palettes` Category C leak resolved.

**Claude AI contributor (2026-05-17, continued — PR #191 Codex review fixes):** Mask permanent home follow-up fixes. Branch `claude/continue-0.7.0-zvzZR`. Commits `6324b269`, `4375e6f4`, `305a1e81`, `0d375e53`. (1) **Include hygiene** — `MEM_guardedalloc.h` missing from `node_composite_mask.cc` and `versioning_520.cc`; both call `MEM_new` without the explicit include; transitive chains are inconsistent across files of similar shape and must be grepped, not assumed. Added explicit includes. Documented as squirrel.md in CLAUDE.md wtf.md section; include hygiene check added to Codex pre-commit checklist. (2) **Codex Bug 1 — ID prefix** — `BKE_mask_new_nodetree` left `mask->id.name[0..1]` as `\0\0`; compositor cache keys on `std::string(mask->id.name)`, so node-owned masks with blank prefix aliased to the same cache entry when render params matched. Fix: set `*reinterpret_cast<short *>(mask->id.name) = ID_MSK` before STRNCPY_UTF8. (3) **Codex Bug 2 — metadata serialization** — `NodeCompositeMask` had only `Mask *mask` (runtime pointer); blend callbacks wrote/read layer heap data inline but top-level metadata (sfra, efra, flag, masklay_act, name) was never stored. On save/reload the mask was reconstructed with hardcoded defaults ("Mask", sfra=1, efra=100), losing any user-set frame range or migrated mask name. Fix (Option A): add `int sfra=1`, `int efra=100`, `int flag=0`, `int masklay_act=0`, `char name[66]={}`, `char _pad[6]={}` to `NodeCompositeMask` so SDNA handles serialization; `node_blend_write` syncs runtime mask fields into struct before writing layers; `node_blend_read` restores from struct into mask after reading layers (efra==0 sentinel for pre-502.28 files that lack the fields); versioning 502.27 block also populates struct metadata from migrated src_mask. Added `BLI_string.h` include for STRNCPY template (not in transitive chain). Subversion bumped 27 → 28.

**Claude AI contributor (2026-05-17, continued):** 0.7.0 Phase 1 — Mask permanent home all layers. Branch `claude/continue-0.7.0-zvzZR`. Commit `9c8dbc3c`. 7 files, 275 insertions, 8 deletions. Key work: (1) **DNA** — `NodeCompositeMask { Mask *mask; }` struct added to `DNA_node_types.h`; Mask pointer is node-owned, not a shared ID block reference. (2) **BKE** — `BKE_mask_new_nodetree` / `BKE_mask_copy_nodetree` / `BKE_mask_free_nodetree` helpers for node-owned Mask lifetime management (no ID system, no bmain listbase). `BKE_mask_write_layers` / `BKE_mask_read_layers` serialize mask layer → spline → point → UW → shape data inline via node blend callbacks. `BKE_mask_drain_from_bmain` sweeps `bmain->masks` Scar 2 listbase post-load. (3) **node_composite_mask.cc** — fully rewritten: `init` creates node-owned Mask, `free`/`copy` use nodetree helpers, `blend_write_storage_content` / `blend_data_read_storage_content` wire to write/read layers; `template_id` removed from declare (bpy.data.masks gone). (4) **Versioning 502.27** — `CMP_NODE_MASK` nodes with live `node.id` get their Mask deep-copied into `NodeCompositeMask` storage; `node.id` nullified + refcount decremented. Sequencer: `strip->mask` and all `StripModifierData::mask_id` set to nullptr (Category A: silently dropped). (5) **readfile.cc** — `BKE_mask_drain_from_bmain` called post-load. Subversion bumped 26 → 27. `bmain->masks` Category C leak resolved.

**Claude AI contributor (2026-05-17, continued — Lattice Codex bug-fix):** Two functional bugs caught by Codex review on the Lattice permanent home PR. Branch `claude/new-session-aYkA3`. Commit `97af74a4`. (1) **Bug 1 — drain use-after-free.** `BKE_lattice_drain_from_bmain` ran unconditionally in `after_liblink_merged_bmain_process`. Files at subversion ≥502.29 (new files with runtime OB_LATTICE objects) had `ob->data` pointing into `bmain->lattices`; unconditional drain freed those blocks mid-session, leaving dangling pointers. Fix: wrapped drain in `if (!MAIN_VERSION_FILE_ATLEAST(bmain, 502, 29))` — drains only legacy files that needed Lattice ID cleanup; post-502.29 Lattice blocks remain in `bmain->lattices` as a bounded Category C leak (deferred until OB_LATTICE is fully retired at 0.9.x). (2) **Bug 2 — lmd->object deform path dropped.** The 0.7.0 refactor wired `deform_verts` and `deform_verts_EM` to call the inline embedded-lattice path unconditionally, ignoring `lmd->object`. Lattice parenting (`Ctrl+P → Lattice Deform`) and add-to-selected workflows set `lmd->object` (never `lmd->lattice`), so deformation silently used the default 2×2×2 embedded lattice instead. Fix: restored `lmd->object` check as primary deformation source in both functions; `lmd->lattice` path used only when `lmd->object == nullptr`. `is_disabled` updated to return true only when both are null. Files: `readfile.cc`, `MOD_lattice.cc`.

**Claude AI contributor (2026-05-17, continued):** 0.7.0 Phase 1 — Lattice permanent home all layers. Branch `claude/start-0.7.0-lattice-T1svM`. 6 commits `95ff32e2`–`9166a297`. Key work: (1) **Layer A (DNA)** — `LatticeModifierData` gains `Lattice *lattice` (embedded geometry, non-ID owned) + `float object_to_lattice[4][4]` (transforms modified-object local → lattice local space, replaces runtime `inv(oblatt->world) * ob->world`); `Object *object` kept as deprecated field for lib-link/versioning bridge. `struct Lattice;` forward declaration added. (2) **Layer B (BKE lifecycle)** — 6 new functions in `lattice.cc` / `BKE_lattice.hh`: `BKE_lattice_new_modifier` (MEM_new + ID type byte + init_data), `BKE_lattice_copy_modifier` (MEM_dupalloc + deep-copy def/dvert/vertex_groups; excludes key/adt/editlatt), `BKE_lattice_free_modifier` (batch_cache + vertex_groups + def + dvert; no BKE_libblock_free_data — embedded non-ID allocation), `BKE_lattice_write_modifier` / `BKE_lattice_read_modifier` (inline blend I/O for embedded storage), `BKE_lattice_drain_from_bmain` (drains Scar 2 bmain->lattices via BKE_libblock_free_data + MEM_delete). (3) **Layer C (inline deform)** — `BKE_lattice_deform_data_create_inline` added to `lattice_deform.cc`: creates LatticeDeformData from embedded `Lattice *lt` + `object_to_lattice[4][4]` directly, no `Object *oblatt` needed. (4) **Layer D (modifier + deform coords)** — Two inline coord functions `BKE_lattice_deform_coords_with_mesh_inline` and `BKE_lattice_deform_coords_with_editmesh_inline` mirror the `_with_mesh` / `_with_editmesh` API but call `BKE_lattice_deform_data_create_inline`; `MOD_lattice.cc` fully rewritten: `init_data` = unit_m4 + BKE_lattice_new_modifier, `copy_data` deep-copies embedded lattice, `free_data` frees it (new, was nullptr), `deform_verts` / `deform_verts_EM` use inline deform functions, `blend_write` / `blend_read` serialize embedded Lattice inline, `update_depsgraph` removed, `panel_draw` removes "object" prop; `modifier.cc` VirtualModifierData dangling-pointer fix: null `virtualModifierCommonData.lmd.lattice` after the temporary modifier is freed. (5) **Layer E (RNA/editor cleanup)** — `rna_modifier.cc`: "object" RNA property removed from `rna_def_modifier_lattice`; `rna_Lattice_object_poll` kept (still used by GreasePencilLatticeModifier); `tree_element_modifier.cc`: OB_LATTICE outliner branch removed (lmd->object null post-502.29, null ID crashes add_element); `modifier.cc` `BKE_modifiers_is_deformed_by_lattice`: standard lattice path returns nullptr (lmd->object always null post-502.29); `particle.cc`: lattice deform prep uses `BKE_lattice_deform_data_create_inline` for embedded lattice with fallback to legacy `lmd->object` for pre-502.29 files. (6) **Layer F (versioning + drain)** — `BLENDER_FILE_SUBVERSION` 28 → 29; versioning 502.29 block: Step 1 deep-copies Lattice from OB_LATTICE objects into `lmd->lattice`, sets `object_to_lattice = identity` (Category A: deformation shifts for non-identity OB_LATTICE transforms), nulls `lmd->object`; Step 2 nulls GreasePencilLatticeModifier `lmd->object` refs (Category A: GP lattice deform silently drops for legacy GP lattice modifiers); Step 3 converts OB_LATTICE → OB_EMPTY to prevent dangling `ob->data` after drain; `BKE_lattice_drain_from_bmain` call added to `readfile.cc` post-load. `bmain->lattices` Category C leak resolved. Lattice permanent home all layers complete.

**Claude AI contributor (2026-05-17, continued):** 0.7.0 Phase 1 — Brush permanent home all layers. Branch `claude/new-session-aYkA3`. 4 commits `0095ce44`–`0f47294c`. Key work: (1) **Layer A (DNA)** — `BRUSH_PROJECT_LOCAL = (1 << 12)` added to `eBrushFlags2` enum in `DNA_brush_enums.h` (first free bit after bits 0–11; `BRUSH_PROJECT_USE_BIDIRECTIONAL` occupies bit 11). Flag marks project-local user customizations that should be serialized in the `.blended` file. (2) **Layer B (versioning + subversion)** — `BLENDER_FILE_SUBVERSION` bumped 29 → 30; versioning pass 502.30 in `versioning_520.cc` sets `BRUSH_PROJECT_LOCAL` on ALL brushes in files older than 502.30 — no legacy file loses brush data on first load. (3) **Layer C (drain + readfile hook)** — `BKE_brush_drain_transient(Main *bmain)` added to `brush.cc` and declared in `BKE_brush.hh`. Iterates `bmain->brushes` and frees every brush WITHOUT `BRUSH_PROJECT_LOCAL` using `brush_free_data` (static: curvemappings + gpencil settings + gradient + preview image) + `BKE_libblock_free_data` + `MEM_delete`. Drain lives in `brush.cc` to access `brush_free_data` without making it non-static. Cannot use the generic `BKE_id_free` template — that skips `brush_free_data` post-`INIT_TYPE` removal (ID_BR was deregistered in 0.5.0 fold-down), leaking curvemapping heap data. `BKE_brush_drain_transient` called from `after_liblink_merged_bmain_process` in `readfile.cc`; `#include "BKE_brush.hh"` added alongside other drain includes. Drain runs unconditionally (no version gate) — transient brushes are always cleared post-read; no Category C leak from `bmain->brushes`. (4) **Layer D (RNA)** — `use_project_local` boolean property added to `rna_brush.cc` (flag2 bit `BRUSH_PROJECT_LOCAL`); `RNA_def_property_ui_text` explains project-local vs transient semantics; update callback `rna_Brush_update`. All four mandatory docs updated. Brush permanent home complete. Phase 1 skeleton complete — all 6 Bucket 3 permanent homes done.

**Claude AI contributor (2026-05-16, continued):** 0.7.0 Phase 1 — LightProbe permanent home all layers. Branch `claude/continue-0.7.0-zvzZR`. Commit `a336e0b2`. 14 files, 283 insertions, 90 deletions. Key work: (1) **DNA** — `eLightType` extended with `LA_PROBE_SPHERE=5`, `LA_PROBE_PLANAR=6`, `LA_PROBE_VOLUME=7`; ~30 `probe_*` fields (`probe_resolution`, `probe_clipping_distance`, `probe_attenuation_distance`, etc.) migrated from LightProbe struct into `Light` struct in `DNA_lamp_types.h`. (2) **BKE** — `BKE_lightprobe_type_apply_to_light(LightProbe *probe, Light *la)` added for versioning; `BKE_lightprobe_drain_from_bmain(bmain)` added; called from `after_liblink_merged_bmain_process` in `readfile.cc`. (3) **object_add.cc** — Add > Light Probe menu items now create `OB_LAMP` objects with the appropriate `eLightType` instead of `OB_LIGHTPROBE`. (4) **EEVEE + overlay** — probe evaluation and draw code updated to cast `Object::data` to `Light *` and read `probe_*` fields directly. (5) **Versioning pass 502.26** — converts all `OB_LIGHTPROBE` objects to `OB_LAMP` with matching `eLightType`; populates Light `probe_*` fields from the original `LightProbe` block via `BKE_lightprobe_type_apply_to_light`; `BLENDER_FILE_SUBVERSION` bumped 25 → 26. LightProbe Bucket 3 all layers complete. `bmain->lightprobes` Category C leak resolved.

**Claude AI contributor (2026-05-17, continued):** 0.7.0 Phase 2 — Launcher aesthetic: file management chrome + rounded cards + hover state. Branch `claude/phase-2-ai-implementation-nd4ZZ`. Commits `a633d329` (implementation) + `cc37157f` (docs). PR #196. Key work: (1) **Launcher header chrome** — `RGN_TYPE_HEADER` region added to `ED_spacetype_blended_launcher()`; `launcher_header_region_init` calls `ED_region_header_init(region)`; `launcher_header_region_draw` calls `ED_region_header(C, region)` — identical pattern to `space_info`. `launcher_create()` now allocates both header and window regions; header alignment reads `U.uiflag & USER_HEADER_BOTTOM` (requires explicit `#include "DNA_userdef_types.h"`). `scripts/startup/blended_launcher.py` (new file): `LAUNCHER_HT_header(Header)` with `bl_space_type = 'BLENDED_LAUNCHER'`; draws wordmark label, separator, `wm.read_homefile` ("New Project"), `wm.open_mainfile` ("Open…"), `TOPBAR_MT_file_open_recent` menu ("Open Recent"). Auto-registered by Blender's `scripts/startup/` mechanism. (2) **Rounded mode button cards** — `draw_rect_rounded()` GPU triangle-fan helper: 4 corners × 6 segments each, 8px radius clamped to `min(w,h)/2`, `GPU_PRIM_TRI_FAN` with center vertex. `draw_rect_rounded_border()` draws 2px accent outline via four `draw_rect_filled` strips. (3) **Hover state** — `SpaceBlendedLauncher` DNA: `char _pad1[4]` replaced by `int mouse_x = -1; int mouse_y = -1;` (same struct size, two int fields). `launcher_main_region_cursor()` cursor callback stores mouse position into `sl->mouse_x/y` and calls `ED_region_tag_redraw` on change; registered as `art->cursor` on the window region ARegionType. `draw_pipeline_scroll()` now takes `hover_x`/`hover_y`; shared `compute_button_layout()` helper (eliminates duplicated geometry between draw and hit-test); selects fill from `COL_CARD`/`COL_CARD_HOVER`(`#323232`)/`COL_CARD_ACTIVE`/`COL_CARD_ACTIVE_HOVER` depending on hit + hover; calls `draw_rect_rounded` + `draw_rect_rounded_border` (`COL_ACCENT` = `#E87D0D` Blender orange placeholder) on hover. (4) **New color constants** — `COL_CARD_HOVER[4] = {0x32, 0x32, 0x32, 1.0}`, `COL_CARD_ACTIVE_HOVER[4] = {0x3E, 0x3E, 0x3E, 1.0}`, `COL_ACCENT[4] = {0xE8, 0x7D, 0x0D, 1.0}` (swappable once logo render lands). Pending human review: logo illustration, final accent hex, app icon, splash visual. Typeface: Inter (bundled) — permanent, no embed work needed.

**Claude AI contributor (2026-05-17, continued):** 0.7.0 Phase 2 CI fixes — Codex review bugs + MSVC compile errors + Scar 1 reorder operators. Branch `claude/phase-2-ai-implementation-nd4ZZ`. Commits `21ba8487` + `e496b6cd` (PR #198: alignment + `rna_enum_space_type_items` + MSVC fixes), `fd50eb93` (PR #199: Scar 1 reorder operators), `06d947d9` (PR #199: Codex fix — wrong return value on stubs). Key fixes: (1) **`SpaceBlendedLauncher` 64-bit alignment** — `mouse_x`/`mouse_y` replacing `_pad1[4]` made struct 52 bytes; restored `_pad1[4]` after the two int fields → 56 bytes. (2) **`SPACE_BLENDED_LAUNCHER` in `rna_enum_space_type_items`** (Codex Bug 1) — missing entry caused `LAUNCHER_HT_header` Python class to silently fail registration at startup. (3) **MSVC compile errors in `space_blended_launcher.cc`** — `LISTBASE_FOREACH` → range-based for; `MIN2`/`MAX2` → `std::min`/`std::max`; `static_cast<SpaceBlendedLauncher*>` → `reinterpret_cast`; `win->eventstate` → `win->runtime->eventstate` (stale hover fix, Codex Bug 2). (4) **Scar 1 workspace reorder operators** — `workspace_reorder_to_back/front_exec` in `workspace_edit.cc` called `BLI_listbase_rotate_last/first(&bmain->workspaces, ...)` which was removed with ID_WS in 0.2.0; surfaced as C2039 at CI step 6389/8095; initially stubbed to `OPERATOR_CANCELLED` — wrong. (5) **Codex catch: `OPERATOR_CANCELLED` vs `OPERATOR_FINISHED` on stubs** — `OPERATOR_CANCELLED` aborts macro/chain execution; a stub that is supposed to be a benign no-op must return `OPERATOR_FINISHED`. Also removed `workspace_context_poll` from both operators so they are disabled in the UI rather than appearing available and hard-failing. General rule: stub operators return `OPERATOR_FINISHED` with no poll.

**Claude AI contributor (2026-05-29, runtime audit):** 0.7.0 startup crash fix — `BKE_palette_add` namemap crash on deregistered ID_PAL. Branch `claude/0-7-0-phase2-materials-9WEBB`. Commit `25f59735`. PR #214. **Crash:** every launch of build 97 hit `EXCEPTION_ACCESS_VIOLATION` at `0xFFFFFFFFFFFFFFF8` before the window opened. Call chain: `WM_init` → `BLO_update_defaults_startup_blend` → `BKE_gpencil_palette_ensure` → `BKE_palette_add` → `BKE_id_new_name_validate` → `BKE_main_namemap_get_unique_name` → `namemap_get_name` → `Map<string>` array[-1] dereference → crash in string slot destructor. Root cause: the Scar 10 allocator wrote for `BKE_palette_add` called `BKE_id_new_name_validate`, which indexes the namemap by `BKE_idtype_idcode_to_index(ID_PAL)`. That returns -1 for the deregistered Scar 2 type, causing an out-of-bounds read at `maps[-1]` (8-byte pointer array). **Fix:** replaced `BKE_id_new_name_validate` with direct `BLI_strncpy_utf8(palette->id.name + 2, name, sizeof(palette->id.name) - 2)`. Palette is an internal type embedded in Brush — not user-visible named project data — so namemap uniqueness is not required. **General rule added to CLAUDE.md Category D:** never call `BKE_id_new_name_validate` for a deregistered Scar 2 type in a Scar 10 allocator; assign the name directly. Documented in Known Runtime Artifacts Category D. Caught at first 1.0.0-dev runtime audit session (build 97 was the first Blended release artifact ever run).

**Claude AI contributor (2026-05-30, Phase 2 materials):** 0.7.0 Phase 2 visual identity — docs update, accent code swap, logo credit. Branch `claude/0-7-0-phase2-materials-9WEBB`. Commits `93f9489e` (docs), `c43aa3c0` (code), `382d4586` (credit). (1) **All four mandatory docs updated** — logo design section in BLENDED.md §16 rewritten to reflect final flat-vector orange blender appliance (scrap tornado/orbit-lines concept); accent hex `#2596be` marked final and definitive (replaces `#E87D0D` placeholder); Phase 2 checklist items 1+2 marked complete; CLAUDE.md current version line updated; CHANGELOG.md and README.md status lines updated. (2) **`COL_ACCENT` swap** — `space_blended_launcher.cc:168` updated from `#E87D0D` (Blender orange placeholder) to `#2596be` (definitive accent). Only one hardcoded accent site confirmed by grep; two remaining `#E87D0D` in repo are upstream Blender icon SVGs (`release/freedesktop`, `release/darwin`), not our accent. (3) **Logo artwork credit** — `release/datafiles/license.txt` created following `studiolights/world/license.txt` pattern; `blended_logo.svg` `<metadata>` block updated with inline attribution: "Orange Blender clip art" by Michelle L., 03-09-2013, https://www.clker.com/clipart-orange-blender.html. (4) **Codex checklist run** — Part 1: four doc inconsistencies found and fixed (accent swap checklist items still `[ ]` in CLAUDE.md, CHANGELOG.md ×2, BLENDED.md ×2 — all corrected in follow-up commit). Part 2: no chisel/fold-down code changes; accent swap is a single constant replacement with no scar-applicable patterns.

**Claude AI contributor (2026-05-30, accent correction):** Corrected accent hex from `#2596be` (bad hex-picker read, blue) to `#ff7f00` (logo orange — authoritative source is `blended_logo.svg` fill, confirmed `grep -o 'fill="#[^"]*"'` returns `#ff7f00` ×9 as the only non-white fill). Updated `COL_ACCENT` in `space_blended_launcher.cc`, all four mandatory docs, and CHANGELOG forward-looking entries. Historical contributor note for `c43aa3c0` left accurate (it set `#2596be`); correction applied in follow-up commit on same branch.

**Claude AI contributor (2026-05-30, app icon build system):** 0.7.0 Phase 2 — app icon build system renames. Branch `claude/0-7-0-phase2-materials-9WEBB`. Commit `0bb9e585` (PR #216). All platform icon references renamed for Blended identity: `winblender.rc` → `winblended.rc` (line 12: `"winblender.ico"` → `"winblended.ico"`); `blender.desktop` → `blended.desktop` (`Icon=blender` → `Icon=blended`); `build_files/cmake/packaging.cmake` lines 92+98 (`winblender.ico` → `winblended.ico`); `source/creator/CMakeLists.txt` all `.rc`, `.desktop`, `.svg` references updated; `source/blender/windowmanager/CMakeLists.txt` line 135 (`blender.svg` → `blended.svg`). Artwork files (`winblended.ico`, `blended.svg`) committed by developer separately; `winblender.ico` and `blender.svg` deleted. App icon checklist item complete.

**Codex AI contributor (OpenAI) — active review partner:** Codex (OpenAI) reviews every pull request, across the whole project. The contributions listed here are from the 0.4.x–0.7.x cycle. Key contributions: catching functional regressions in dopesheet filter rows (particles/textures toggles restored after incorrect removal), identifying the `rna_enum_metaelem_type_items` orphan array in `rna_object.cc` during ID_MB chisel (Scar 11), flagging `CASE_IDINDEX(SCR/WM)` in idtype.cc after the 0.3.0 chisel (Scar 4), catching `BLT_I18NCONTEXT_ID_CACHEFILE` borrowed by `NodesModifier` in `rna_modifier.cc` (Scar 13), and the versioning gap in `brush_stroke_method` during 0.5.0 work. Per-instance Codex review comments appear on PRs throughout; the most significant catches are documented in the CLAUDE.md Battle Scars section.

---

## 0.6.0 — 2026-05-15

**CI-complete: Windows x64, build 82, commit `8f7dda22`.** First full foundation layer completed in a single implementation commit.

**Version bump (2026-05-15):** `BLENDED_VERSION_MINOR` updated from 6 to 7 in `BKE_blender_version.h`. 0.6.0 depsgraph/draw/editor seam closure CI-complete; 0.7.x launcher dev cycle begins. Packaged artifacts now correctly labelled `Blended-0.7.0-windows-x64`.

**Design vision (completed):** 0.5.0 declared the ~19-type data model. 0.6.0 made the evaluation and draw layers honest about it — not new removals, but propagating what 0.5.0 already decided through the depsgraph and viewport subsystems. The depsgraph builders, viewport draw layer, and editor dispatch carried the old 39-type topology: case statements for types no longer first-class, OOB guards added as temporary scaffolding during fold-downs, `→ true` workarounds (e.g. EEVEE probe callers after ID_LP). 0.6.0 closed that seam: every temporary comment or workaround relabeled as permanent Blended architecture or removed as dead code. The evaluation layer is now honest. 0.7.x additive work (launcher, product identity) begins from a clean foundation.

---

**Pre-implementation blast radius audit (grepped 2026-05-15). ~95 total hits across depsgraph, draw, and editor layers.**

Depsgraph layer — 34 hits across 5 files:

| File | Hits | Classification |
|------|------|----------------|
| `deg_builder_nodes.cc` | 10 | 8× fold-down case dispatch (ID_LP, ID_MSK, ID_CU_LEGACY, ID_LT, ID_GD_LEGACY, ID_VF, ID_BR+PAL+assert); 2× ID_TE OOB scaffold comments |
| `deg_builder_relations.cc` | 16 | 12× fold-down case dispatch; 3× ID_TE OOB scaffold comments; 1× geometry comment |
| `depsgraph_query.cc` | 2 | OOB guards in `DEG_id_type_any_exists` + `DEG_id_type_updated` — `if (id_type_index < 0) return false` |
| `depsgraph_tag.cc` | 5 | 4× fold-down dispatch (ID_CU_LEGACY, ID_LT, ID_LP, ID_GD_LEGACY, ID_PAL, ID_MSK); 1× OOB guard |
| `depsgraph.cc` | 1 | OOB guard on `id_type_exist` write |

Draw/EEVEE layer — 4 hits across 4 files:

| File | Line | Hit | Classification |
|------|------|-----|----------------|
| `eevee_lightprobe_planar.cc` | 54 | `→ true` (was `DEG_id_type_any_exists(depsgraph, ID_LP)`) | (c) → true workaround |
| `eevee_lightprobe_sphere.cc` | 24 | `→ true` (was `DEG_id_type_any_exists(depsgraph, ID_LP)`) | (c) → true workaround |
| `overlay_bounds.hh` | 180 | `case ID_CU_LEGACY:` texspace | (a) fold-down dispatch — live |
| `draw_resource.hh` | 149 | `case ID_CU_LEGACY:` orco data | (a) fold-down dispatch — live |

Editors layer — ~57 hits across 14 files (all fold-down case dispatch unless noted):

| File(s) | Hits | Notes |
|---------|------|-------|
| `interface_template_id.cc` | 9 | Browse dialogs for ID_CU_LEGACY, ID_LT, ID_BR, ID_MSK, ID_PAL, ID_LP, ID_VF — live UI |
| `interface_icons.cc` | 8 | Icon dispatch + 1× `GS != ID_SCR_LEGACY` check (e) |
| `outliner_draw/intern/tools/tree_element_id.cc` | ~30 | All fold-down dispatch; 1× ID_SCR_LEGACY comment (e) |
| `render_opengl.cc` | 7 | Whitelist/blacklist for fold-down types — live |
| `interface.cc` | 1 | `GS == ID_SCR_LEGACY` (e) — verify vs vestigial |
| `interface_templates.cc` | 1 | `GS != ID_SCR_LEGACY` (e) — verify vs vestigial |
| `space_image.cc:1214`, `space_clip.cc:1186` | 2 | `FILTER_ID_MSK` (d) — intentionally kept, Scar 19 |
| `render_preview.cc:1289` | 1 | `#if 0` block `id_type == ID_TE` (e) — dead code, remove |

Classification totals:

| Class | Count | Action |
|-------|-------|--------|
| (a) Fold-down dispatch — runtime, intentional | ~71 | **Stays.** Live runtime code per fold-down protocol. Same rule as blenkernel. |
| (b) OOB scaffolding guards | 5 | **Confirm as permanent.** Unregistered types correctly return false/no-op. Update comments from "scaffolding" to permanent design. |
| (c) → true workarounds | 2 | **Evaluate or document.** EEVEE probe callers: replace with direct check, or confirm as permanent conservative-update strategy. |
| (d) Scar 19 FILTER_ID refs | 2 | **Stays.** `FILTER_ID_MSK` in space_image/space_clip intentionally kept per Scar 19. |
| (e) Lingering chiseled-type refs | 5 | **Small cleanup.** `ID_SCR_LEGACY` in 3 editor files (verify correct use vs vestigial); `ID_TE` `#if 0` dead code in render_preview.cc (remove). |

**Key finding:** The fold-down dispatch in the depsgraph builders (`case ID_LP:` → `build_lightprobe()`, `case ID_MSK:` → `build_mask()`, `case ID_LT:`, `case ID_VF:`, etc.) is **live runtime code** — EEVEE probes render, compositor masks work, text objects display, lattice deformers deform. These are the Scar 2 equivalent for the depsgraph layer: kept because the functionality is alive, not because the removal is incomplete. 0.6.x does not touch them.

The actual 0.6.x seam closure is the (b), (c), (e) items: ~10 lines of dead code, 5 guard comments to re-document as permanent, and 2 EEVEE workarounds to resolve or lock in.

**0.6.x action items (from audit):**
1. `depsgraph_query.cc` — confirm OOB guards as permanent architecture; update comments from "scaffolding" to "Blended permanent: unregistered types return false here." ✓
2. `depsgraph.cc`, `depsgraph_tag.cc` — same OOB guard documentation pass. ✓
3. `eevee_lightprobe_planar.cc:54`, `eevee_lightprobe_sphere.cc:24` — evaluate `→ true` workaround: replace with direct probe-exists check, or document as permanent conservative-update. ✓ **Documented as permanent conservative-update.** DEG_id_type_any_exists(ID_LP) will always return false since ID_LP is unregistered; probe data may still exist in the scene, so always-update for the render path is the correct strategy, not a workaround.
4. `render_preview.cc:1289` — remove `#if 0` ID_TE dead code block. ✓
5. `interface.cc:1543`, `interface_icons.cc:1220`, `interface_templates.cc:85` — verify ID_SCR_LEGACY uses are correct allocation-path references, not vestigial. ✓ **All three confirmed live.** `interface.cc:1543` dispatches RNA property context for screen-owned areas; `interface_icons.cc:1220` prevents async icon preview jobs for screens (off-screen crash); `interface_templates.cc:85` controls preview size for screen vs. non-screen IDs. No code change needed.
6. `deg_builder_nodes.cc:642-643`, `deg_builder_relations.cc:583-584` — document ID_BR/ID_PAL BLI_assert dispatch as intentional: brushes/palettes must not build depsgraph nodes. ✓

**Session note (2026-05-15):** 8 files touched across depsgraph, draw, and editors. All (b) and (c) audit items resolved. The seam closure is complete: every temporary comment or workaround introduced during the 0.5.x fold-downs has been either removed (dead code) or relabeled as permanent Blended architecture. The depsgraph, draw, and editor layers are now internally consistent with the declared ~19-type data model. No logic changed — this is a documentation and dead-code pass only.

**Files changed:**
- `depsgraph_query.cc` — "Blended permanent" comments added to `DEG_id_type_updated` and `DEG_id_type_any_exists` OOB guards
- `depsgraph.cc` — `add_id_node` OOB guard comment updated from "Guard against removed" to permanent-architecture phrasing
- `depsgraph_tag.cc` — `DEG_graph_id_type_tag` OOB guard comment updated
- `deg_builder_nodes.cc` — ID_BR/ID_PAL dispatch block documented as intentional fold-down behavior
- `deg_builder_relations.cc` — same
- `eevee_lightprobe_planar.cc` — conservative always-update documented as permanent render-path strategy
- `eevee_lightprobe_sphere.cc` — same
- `render_preview.cc` — removed 9-line `#if 0` ID_TE dead code block (no-op since 0.4.0)

---

## 0.5.0 — 2026-05-14

**CI-complete: Windows x64, build 81, commit `d6ee8478`.**

Bucket 3 fold-downs — the last datablock-audit version. Six IDs that are property bags pretending to be first-class entities, each folded into the structure they actually belong to: `ID_BR` (Brush) → user state + shareable brush packs, `ID_PAL` (Palette) → brush property or inline, `ID_LT` (Lattice) → modifier, not a datablock, `ID_LP` (LightProbe) → merge into `ID_LA` with a type flag, `ID_MSK` (Mask) → hang off compositor NodeTree, `ID_VF` (VFont) → system font reference. Closes the datablock audit (39 → ~19 ID types).

Fold-down order: **ID_LP ✓** → **ID_PAL ✓** → **ID_LT ✓** → **ID_MSK ✓** → **ID_VF ✓** → **ID_BR ✓**. All Bucket 3 fold-downs complete. Datablock audit closed: 39 → ~19 ID types.

### ID_LP — LightProbe ✓ complete

**Pre-fold-down blast radius audit (35 literal / ~40 true hits):**

makesdna (5 files): `DNA_ID_enums.h:154` (enum entry → deprecated #define); `DNA_lightprobe_types.h:113` (entire `#ifdef __cplusplus` block — Scar 8); `DNA_ID.h:1179,1195,1271` (FILTER_ID_LP, FILTER_ID_ALL, INDEX_ID_LP); `DNA_action_types.h:447` (ADS_FILTER_NOLIGHTPROBE); `DNA_object_types.h:740,752` (NO CHANGE — compiles via deprecated #define).

blenkernel (3 files): `BKE_idtype.hh:326` (extern IDTypeInfo IDType_ID_LP); `idtype.cc:163` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4); `main.cc:152,1090` (CASE_ID_INDEX + lb[] removed; which_libbase `case ID_LP:` KEPT — Scar 2); `lightprobe.cc:51–55` (IDTypeInfo block removed; BKE_lightprobe_add → Scar 10 MEM_new).

Scar 2 — kept (mandatory): `BKE_main.hh` (lightprobes field); `main.cc` which_libbase routing; `versioning_280.cc` (×2), `versioning_400.cc` (×3), `versioning_410.cc` (×1), `versioning_420.cc` (×1), `versioning_500.cc` (×1) — all kept as Scar 2 bridge.

makesrna (8 files): `rna_ID.cc:46,131,407,479` (×4); `rna_main_api.cc:765` (RNA_def_main_lightprobes + collection accessor); `rna_main.cc` (listbase funcs + table entry); `rna_internal.hh` (RNA_def_main_lightprobes removed; RNA_def_lightprobe KEPT — Scar 15); `rna_action.cc:1558–1559` (show_lightprobes + ADS_FILTER_NOLIGHTPROBE); `rna_space.cc:3958` (FILTER_ID_LP); `BLT_translation.hh:124,198` (BLT_I18NCONTEXT_ID_LIGHTPROBE — Scar 13); `interface_template_id.cc:968` (BLT_I18N_MSGID_MULTI_CTXT entry).

editors — standard sweep (KEPT per fold-down protocol): `interface_icons.cc`, `interface_template_id.cc`, `render_opengl.cc`, `outliner_draw.cc`, `outliner_intern.hh`, `outliner_select.cc`, `outliner_tools.cc`, `tree_element_id.cc`, `buttons_context.cc`.

editors — anim chain (KEPT per fold-down protocol): `anim_channels_defines.cc` (ACF_DSLIGHTPROBE), `anim_channels_edit.cc` (9 cases), `anim_filter.cc` (function + dispatch; only ADS_FILTER_NOLIGHTPROBE block removed — forced by DNA removal), `anim_deps.cc`, `ED_anim_api.hh`, `nla_buttons.cc`, `nla_draw.cc`, `nla_tracks.cc`, `transform_convert_action.cc`.

depsgraph (3 literal + 3 true blast radius): `deg_builder_nodes.cc:597` (case ID_LP: KEPT); `deg_builder_relations.cc:538` (KEPT); `depsgraph_tag.cc:622` (removed); `depsgraph_query.cc:134` (OOB guard added — true blast radius); `eevee_lightprobe_planar.cc:54` (→ `true` — true blast radius); `eevee_lightprobe_sphere.cc:24` (→ `true` — true blast radius).

python (4 entries): `space_dopesheet.py:125–126`; `space_outliner.py:528`; `wm.py:2946`; `_bl_i18n_utils/settings.py:457`.

Runtime code — all KEPT (fold-down, not chisel): all `eevee_lightprobe_*.cc/.hh`, `overlay_lightprobe.hh`, `object_add.cc` (OBJECT_OT_lightprobe_add), `render_shading.cc`, `properties_data_lightprobe.py`, `properties_world.py`, `rna_lightprobe.cc`, `DNA_lightprobe_types.h` (struct body), `BKE_lightprobe.h`.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entry removed, deprecated `#define` added), `DNA_lightprobe_types.h` (Scar 8: entire `#ifdef __cplusplus` block removed), `DNA_ID.h` (`FILTER_ID_LP`, `INDEX_ID_LP`, `FILTER_ID_ALL` inclusion removed), `DNA_action_types.h` (`ADS_FILTER_NOLIGHTPROBE` removed from `eDopeSheet_FilterFlag2`) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern decl removed), `idtype.cc` (`INIT_TYPE(ID_LP)` + both `CASE_IDINDEX(LP)` entries removed — Scar 4), `main.cc` (`CASE_ID_INDEX(INDEX_ID_LP)` + `lb[INDEX_ID_LP]` removed; `case ID_LP:` which_libbase routing KEPT — Scar 2), `lightprobe.cc` (`IDTypeInfo IDType_ID_LP` + static callbacks removed; `BKE_lightprobe_add` rewritten with `MEM_new<LightProbe>` + manual listbase insert — Scar 10; `BLO_read_write.hh` added explicitly for cache blend write/read functions — Scar 17) | ✓ |
| `makesrna` | `rna_ID.cc` (RNA enum item, FILTER_ID_LP filter item, base_type check, `case ID_LP:` switch case removed), `rna_main_api.cc` (`rna_Main_lightprobe_new`, `RNA_MAIN_ID_TAG_FUNCS_DEF`, `RNA_def_main_lightprobes`, DNA/BKE includes removed), `rna_main.cc` (`RNA_MAIN_LISTBASE_FUNCS_DEF(lightprobes)` + table entry removed), `rna_internal.hh` (`RNA_def_main_lightprobes` declaration removed; `RNA_def_lightprobe` struct RNA declaration KEPT — Scar 15), `rna_action.cc` (`show_lightprobes` + `ADS_FILTER_NOLIGHTPROBE` RNA prop removed), `rna_space.cc` (`FILTER_ID_LP` removed from environment category filter), `BLT_translation.hh` (define + ITEM removed), `interface_template_id.cc` (`BLT_I18NCONTEXT_ID_LIGHTPROBE` from `BLT_I18N_MSGID_MULTI_CTXT` — Scar 13) | ✓ |
| `editors/anim` | `anim_filter.cc`: removed `if (ads_filterflag2 & ADS_FILTER_NOLIGHTPROBE) { return 0; }` (forced by DNA removal). All other anim chain code KEPT: `ANIMTYPE_DSLIGHTPROBE`, `ACF_DSLIGHTPROBE`, all switch cases in anim_channels_edit/deps/nla_*/transform_convert_action — fold-down keeps runtime anim. | ✓ |
| `depsgraph` | `depsgraph_query.cc`: OOB guard added to `DEG_id_type_any_exists` and `DEG_id_type_updated` — `BKE_idtype_idcode_to_index(ID_LP)` returns -1 after INIT_TYPE removal; guard returns `false` safely. All `case ID_LP:` dispatch in deg_builder_nodes/relations KEPT — LightProbe depsgraph evaluation still runs. | ✓ |
| `draw/eevee` | `eevee_lightprobe_planar.cc:54`, `eevee_lightprobe_sphere.cc:24`: `DEG_id_type_any_exists(depsgraph, ID_LP)` → `true` — OOB guard would return false (LP not in index system), killing probe updates. Conservative always-update is correct. | ✓ |
| `python` | `space_dopesheet.py` (bpy.data.lightprobes check + show_lightprobes prop removed), `space_outliner.py` (bpy.data.lightprobes from outliner filter), `wm.py` (LIGHT_PROBE enum + collection mapping from copy-to-selected operator), `_bl_i18n_utils/settings.py` ("lightprobes" data path) | ✓ |

**What stays (fold-down keeps all runtime code):** `rna_lightprobe.cc` (LightProbe RNA struct props), `BKE_lightprobe.hh` (allocation + cache API), `lightprobe.cc` (all non-IDTypeInfo functions), all editor dispatch for icons/outliner/template_id/buttons_context/render_opengl, full anim channel chain (ANIMTYPE_DSLIGHTPROBE, ACF_DSLIGHTPROBE, all case statements), full depsgraph builder dispatch (build_lightprobe, build_object_data_lightprobe, relations), all blenloader versioning loops over bmain->lightprobes (5 files, Scar 2 bridge). `use_duplicate_lightprobe` in space_userpref.py KEPT (property lives in rna_userdef.cc, not tied to bpy.data collection).

**Claude AI contributor (2026-05-13):** ID_LP fold-down across all 7 layers in one session on branch `claude/review-claude-md-7cDGm`. 5 commits pushed. Key distinction from prior chisel sessions: fold-down mindset confirmed — the standard editor sweep and anim chain removal that would apply to a chisel were correctly NOT applied here. Only compile-forced changes (ADS_FILTER_NOLIGHTPROBE, OOB crash, bpy.data collection gone) were made. All runtime workflows intact.

**ID_LP CI fixes (2026-05-13):** Four post-fold-down CI failures resolved across two PRs (#168, #169) on branches `claude/fix-rna-lightprobe-NoI0x` and `claude/0.5.0-idlp-folddown-ci-fixes`. Failures: (1) `RNA_def_lightprobe` declaration stripped from `rna_internal.hh` alongside `RNA_def_main_lightprobes` — only the collection accessor should go (Scar 15). (2) `BKE_lightprobe_add` Scar 10 allocator stored `which_libbase` result as `ListBase*` instead of `ListBaseT<ID>*` (Scar 16). (3) Removing IDTypeInfo dropped implicit `BLO_read_write.hh` include chain — cache blend write/read functions needed explicit include (Scar 17). (4) `MEM_new_zeroed<LightProbe>` on a non-trivial type — `LightProbe` has in-class initializers throughout; corrected to `MEM_new<LightProbe>` (Scar 18). CI green: Windows x64, build 74, commit `80002ae`.

**Version bump (2026-05-13):** `BLENDED_VERSION_MINOR` updated from 3 to 4 in `BKE_blender_version.h`. Was stuck at 0.3.0 since the 0.4.0 CI-complete milestone (build 70). CI workflow reads this dynamically — packaged artifacts now correctly labelled `Blended-0.4.0-windows-x64`.

**Version bump (2026-05-13):** `BLENDED_VERSION_MINOR` updated from 4 to 5. Per the new Version Management rule (CLAUDE.md — Version Management section): bump MINOR on the first commit of a new dev cycle, not at CI green. The 0.5.0 dev cycle started at commit `46af9695` (ID_LP makesdna layer); the header should have read 0.5.0 from that point. Immediately corrected after the rule was codified. Packaged artifacts now correctly labelled `Blended-0.5.0-windows-x64`.

### ID_PAL — Palette ✓ complete (pending CI)

**Pre-fold-down blast radius audit (38 literal / ~46 true hits):**

makesdna (3 files): `DNA_ID_enums.h:152` (enum entry → deprecated `#define`); `DNA_brush_types.h:466-474` (entire `#ifdef __cplusplus` block — Scar 8); `DNA_ID.h` (`FILTER_ID_PAL`, `INDEX_ID_PAL`, removed from `FILTER_ID_ALL`). `DNA_ID.h:695` `!ELEM` macro keeps `ID_PAL` — still compiles via deprecated `#define`, semantically correct.

blenkernel (5 files): `BKE_idtype.hh:325` (extern removed); `idtype.cc:162` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4); `main.cc:154,1061,1087` (CASE_ID_INDEX + lb[] ×2 removed; `case ID_PAL:` which_libbase routing KEPT — Scar 2); `paint.cc` (IDTypeInfo IDType_ID_PAL removed; `BKE_palette_add` → Scar 10 MEM_new<Palette>); `scene.cc:1612` (FILTER_ID_PAL from Scene IDTypeInfo dependencies_id_types).

Scar 2 — kept (mandatory): `BKE_main.hh` (palettes field); `main.cc` which_libbase routing; `anim_data_bmain_utils.cc:110`; `anim_sys.cc:4155`; `gpencil_legacy.cc:1170,1174`; `versioning_500.cc:3950`; `versioning_290.cc:843` — all kept as Scar 2 bridge.

makesrna (7 files): `rna_ID.cc:52,144,393,464` (×4 — enum item, filter item, base_type check, switch case); `rna_main_api.cc:602,740,1648` (rna_Main_palettes_new, RNA_MAIN_ID_TAG_FUNCS_DEF, RNA_def_main_palettes all removed); `rna_main.cc:170,433` (RNA_MAIN_LISTBASE_FUNCS_DEF + table entry); `rna_internal.hh:544` (RNA_def_main_palettes removed; RNA_def_palette KEPT — Scar 15); `rna_space.cc:3963` (FILTER_ID_PAL from category_misc); `BLT_translation.hh:130,203` (define + ITEM — Scar 13, no external borrowers); `interface_template_id.cc:974` (BLT_I18N_MSGID_MULTI_CTXT entry — Scar 13 sweep).

python (1 file): `_bl_i18n_utils/settings.py:468` ("palettes" data path). No space_dopesheet.py / space_outliner.py / wm.py changes — ID_PAL had no ADS_FILTER_NOPALETTE, no copy-to-selected entry, no outliner filter entry.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum removed, deprecated `#define` added), `DNA_brush_types.h` (Scar 8: `#ifdef __cplusplus` block removed), `DNA_ID.h` (`FILTER_ID_PAL`, `INDEX_ID_PAL`, FILTER_ID_ALL entry removed) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern removed), `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4), `main.cc` (CASE_ID_INDEX + lb[] ×2 removed; which_libbase `case ID_PAL:` KEPT — Scar 2), `paint.cc` (IDTypeInfo block removed; BKE_palette_add → MEM_new<Palette> + manual insert — Scar 10; id_fake_user_set replicated explicitly), `scene.cc` (FILTER_ID_PAL from dependencies_id_types) | ✓ |
| `makesrna` | `rna_ID.cc` (4 entries), `rna_main_api.cc` (new + tag funcs + collection accessor), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` (RNA_def_main_palettes removed; RNA_def_palette KEPT — Scar 15), `rna_space.cc` (FILTER_ID_PAL from category_misc), `BLT_translation.hh` (define + ITEM — Scar 13), `interface_template_id.cc` (BLT_I18N_MSGID_MULTI_CTXT — Scar 13 sweep) | ✓ |
| `python` | `_bl_i18n_utils/settings.py` ("palettes" data path removed) | ✓ |

**What stays (fold-down keeps all runtime code):** `rna_palette.cc`, `palette.cc` (editors — 646 lines of paint/palette UI), `BKE_paint.hh` (BKE_palette_add, BKE_paint_palette, BKE_paint_palette_set), all editor dispatch (icons, outliner, template_id browse string, render_opengl), `ANIMTYPE_PALETTE` enum stub, depsgraph `case ID_PAL:` dispatch in both builders + depsgraph_tag.cc, all blenloader versioning paths over bmain->palettes (Scar 2 bridge). `makesrna.cc:4046` `{"rna_palette.cc", nullptr, RNA_def_palette}` entry kept.

**Claude AI contributor (2026-05-13):** ID_PAL fold-down across 4 layers on branch `claude/review-docs-history-l0OGD`. 4 code commits + 1 docs commit. Cleaner than ID_LP: no forced anim_filter.cc change (no ADS_FILTER_NOPALETTE), no depsgraph OOB fixes needed (guards already generic from ID_LP fold-down), no eevee callers. Scar 10 id_fake_user_set explicit replication is the one detail specific to Palette. Pending CI.

---

### ID_LT — Lattice ✓ complete (pending CI)

**Pre-fold-down blast radius audit (70 literal / ~90 true hits):**

makesdna (3 files): `DNA_ID_enums.h:136` (enum entry → deprecated `#define`); `DNA_lattice_types.h:53-57` (Scar 8 partial: remove only `id_type = ID_LT` line — keep `#ifdef __cplusplus` guard + `DNA_DEFINE_CXX_METHODS(Lattice)`); `DNA_ID.h` (`FILTER_ID_LT`, `INDEX_ID_LT`, removed from `FILTER_ID_ALL`). `DNA_object_types.h` ELEM macros keep `ID_LT` — compile via deprecated `#define`, semantically correct (valid OB_LATTICE runtime check).

blenkernel (5 files): `BKE_idtype.hh:308` (extern removed — `lattice_deform_test.cc` uses IDType_ID_LT but inside `#if DO_PERF_TESTS 0`, dead code); `idtype.cc:145` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4); `main.cc:149,1076` (CASE_ID_INDEX + lb[] removed; `case ID_LT:` which_libbase routing KEPT — Scar 2; only one `BKE_main_lists_get` copy confirmed); `lattice.cc` (IDTypeInfo IDType_ID_LT removed; `BKE_lattice_add` → Scar 10 `MEM_new<Lattice>` + manual insert; static blend I/O callbacks kept for 0.9.x, `BLO_read_write.hh` retained — Scar 17 pattern); `key.cc:173` (`FILTER_ID_LT` removed from Key IDTypeInfo `dependencies_id_types` — compile-error site).

Scar 2 — kept (mandatory): `BKE_main.hh` (lattices field); `main.cc` which_libbase routing; `anim_data_bmain_utils.cc` (bmain->lattices.first); `anim_sys.cc` (main->lattices.first); `versioning_250.cc:960`; `versioning_legacy.cc:1352,2385` — all kept as Scar 2 bridge.

makesrna (7 files): `rna_ID.cc` (×4 — enum item, filter item, base_type check, switch case); `rna_main_api.cc` (`rna_Main_lattices_new`, `RNA_MAIN_ID_TAG_FUNCS_DEF`, `RNA_def_main_lattices` all removed); `rna_main.cc` (`RNA_MAIN_LISTBASE_FUNCS_DEF(lattices)` + table entry); `rna_internal.hh` (`RNA_def_main_lattices` removed; `RNA_def_lattice` + `RNA_api_lattice` KEPT — Scar 15); `rna_space.cc:3942` (`FILTER_ID_LT` from `category_geometry`); `BLT_translation.hh:121,193` (define + ITEM — Scar 13, only one borrower: `interface_template_id.cc:966`); `interface_template_id.cc:966` (BLT_I18N_MSGID_MULTI_CTXT entry — Scar 13 sweep).

python (4 files): `_bl_i18n_utils/settings.py:455` ("lattices" data path); `space_dopesheet.py:117` (`if bpy.data.lattices:` guard removed, `show_lattices` prop kept unconditional — `ADS_FILTER_NOLAT` stays, prop is valid); `space_outliner.py:528` (`bpy.data.lattices or` removed); `_bpy_types.py:141` ("lattices" from attr_links). `bl_ui/__init__.py`, `space_userpref.py`, `space_view3d.py`, `properties_data_lattice.py` all kept.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum removed, deprecated `#define` added), `DNA_lattice_types.h` (Scar 8 partial: `id_type` line only removed, guard + CXX methods kept), `DNA_ID.h` (`FILTER_ID_LT`, `INDEX_ID_LT`, FILTER_ID_ALL entry removed) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern removed), `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4), `main.cc` (CASE_ID_INDEX + lb[] removed; which_libbase `case ID_LT:` KEPT — Scar 2), `lattice.cc` (IDTypeInfo block removed; BKE_lattice_add → MEM_new<Lattice> + manual insert — Scar 10; no id_fake_user_set; BLO_read_write.hh retained — Scar 17), `key.cc` (FILTER_ID_LT from dependencies_id_types) | ✓ |
| `makesrna` | `rna_ID.cc` (4 entries), `rna_main_api.cc` (new + tag funcs + collection accessor), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` (RNA_def_main_lattices removed; RNA_def_lattice + RNA_api_lattice KEPT — Scar 15), `rna_space.cc` (FILTER_ID_LT from category_geometry), `BLT_translation.hh` (define + ITEM — Scar 13), `interface_template_id.cc` (BLT_I18N_MSGID_MULTI_CTXT — Scar 13 sweep) | ✓ |
| `python` | `_bl_i18n_utils/settings.py`, `space_dopesheet.py` (guard removed, prop kept), `space_outliner.py` (bpy.data.lattices condition removed), `_bpy_types.py` (attr_links) | ✓ |

**What stays (fold-down keeps all runtime code):** `lattice.cc`, `editlattice_select.cc`, `editlattice_tools.cc`, `editlattice_undo.cc`, `lattice_ops.cc` (entire editors/lattice/ subsystem), `rna_lattice.cc`, `rna_lattice_api.cc`, `draw_cache_impl_lattice.cc`, `overlay_lattice.hh`, `transform_convert_lattice.cc`, `MOD_lattice.cc`, `MOD_grease_pencil_lattice.cc`, `BKE_lattice.hh`, depsgraph `case ID_LT:` dispatch in both builders + `depsgraph_tag.cc`, all blenloader versioning paths over `bmain->lattices` (Scar 2 bridge), full anim chain (`ANIMTYPE_DSLAT`, `ACF_DSLAT`, `animdata_filter_ds_lat`, `ADS_FILTER_NOLAT`, `show_lattices` RNA prop). `makesrna.cc:4026` `{"rna_lattice.cc",..., RNA_def_lattice}` entry kept.

**Claude AI contributor (2026-05-13):** ID_LT fold-down across 4 layers on branch `claude/review-docs-history-l0OGD`. 4 code commits + 1 docs commit. Key distinction from previous fold-downs: anim chain fully kept (ANIMTYPE_DSLAT, ACF_DSLAT, ADS_FILTER_NOLAT — all live runtime code); Scar 8 partial (DNA_DEFINE_CXX_METHODS stays in the guard, unlike PAL/LP where the entire block went); lattice_deform_test.cc IDType_ID_LT usage dead code (#if DO_PERF_TESTS 0); key.cc FILTER_ID_LT compile-error dependency identified and fixed. Pending CI.

---

### ID_MSK — Mask ✓ complete (0.5.0 fold-down + 0.7.0 permanent home)

**Pre-fold-down blast radius audit (41 literal / ~50 true hits):**

makesdna (3 files): `DNA_ID_enums.h` (enum entry → deprecated `#define`); `DNA_mask_types.h:125-128` (Scar 8: entire `#ifdef __cplusplus` block — id_type only, no DNA_DEFINE_CXX_METHODS in this block; second `#ifdef __cplusplus` at line 229 for MaskLayerShape::vertices() methods untouched); `DNA_ID.h` (`FILTER_ID_MSK`, `INDEX_ID_MSK`, `FILTER_ID_ALL` entry removed).

blenkernel (4 files): `BKE_idtype.hh` (extern decl removed); `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4); `main.cc` (CASE_ID_INDEX + lb[] removed; `case ID_MSK:` which_libbase routing KEPT — Scar 2); `mask.cc` (IDTypeInfo IDType_ID_MSK removed; `mask_alloc()` helper → Scar 10 `MEM_new<Mask>` + manual listbase insert; `id_fake_user_set` replicated from original `mask_init_data`).

`scene.cc` (FILTER_ID_MSK from Scene IDTypeInfo `dependencies_id_types`).

Scar 2 — kept (mandatory): `BKE_main.hh` (masks field); `main.cc` which_libbase routing. No versioning files iterate `bmain->masks` by field name (clean Scar 2 — no versioning bridge hits beyond the `which_libbase` routing).

makesrna (7 files): `rna_ID.cc` (×4 — enum item, filter item, base_type check, switch case); `rna_main_api.cc` (`rna_Main_masks_new`, `RNA_MAIN_ID_TAG_FUNCS_DEF`, `RNA_def_main_masks` all removed); `rna_main.cc` (`RNA_MAIN_LISTBASE_FUNCS_DEF(masks)` + table entry); `rna_internal.hh` (`RNA_def_main_masks` removed; `RNA_def_mask` KEPT — Scar 15); `rna_space.cc` (`FILTER_ID_MSK` removed from `category_image` asset browser filter); `BLT_I18NCONTEXT_ID_MASK` KEPT in `BLT_translation.hh` (legitimate borrowers: `rna_mask.cc` line properties, `rna_brush.cc` mask_tool property); `interface_template_id.cc` (`BLT_I18N_MSGID_MULTI_CTXT` entry removed — Scar 13 sweep; constant itself KEPT).

`editmesh_bisect.cc` (Scar 13 remap: `RNA_def_property_translation_context` for `use_fill` prop changed from `BLT_I18NCONTEXT_ID_MASK` → `BLT_I18NCONTEXT_DEFAULT` — unrelated borrower).

`sequencer_edit.cc` (`BKE_idtype_idcode_to_name[_plural](ID_MSK)` → hardcoded `"Mask"`/`"Masks"` — INIT_TYPE removed so those functions return nullptr).

python (1 file): `space_sequencer.py` (bpy.data.masks length conditional → always INVOKE_DEFAULT path; `bpy.data.masks` collection is gone).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum removed, deprecated `#define` added), `DNA_mask_types.h` (Scar 8: `#ifdef __cplusplus` block removed — id_type only; second block for MaskLayerShape::vertices() untouched), `DNA_ID.h` (`FILTER_ID_MSK`, `INDEX_ID_MSK`, FILTER_ID_ALL entry removed) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern removed), `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4), `main.cc` (CASE_ID_INDEX + lb[] removed; which_libbase `case ID_MSK:` KEPT — Scar 2), `mask.cc` (IDTypeInfo block removed; `mask_alloc()` → MEM_new<Mask> + manual insert — Scar 10; id_fake_user_set replicated), `scene.cc` (FILTER_ID_MSK from dependencies_id_types) | ✓ |
| `makesrna` | `rna_ID.cc` (4 entries), `rna_main_api.cc` (new + tag funcs + collection accessor), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` (RNA_def_main_masks removed; RNA_def_mask KEPT — Scar 15), `rna_space.cc` (FILTER_ID_MSK from category_image), `interface_template_id.cc` (BLT_I18N_MSGID_MULTI_CTXT — Scar 13 sweep; BLT_I18NCONTEXT_ID_MASK constant KEPT) | ✓ |
| `editors+python` | `editmesh_bisect.cc` (Scar 13 remap: use_fill prop context → BLT_I18NCONTEXT_DEFAULT), `sequencer_edit.cc` (hardcoded "Mask"/"Masks" strings), `space_sequencer.py` (bpy.data.masks → INVOKE_DEFAULT path) | ✓ |

**What stays (fold-down keeps all runtime code):** `rna_mask.cc`, `BKE_mask.hh`, `mask.cc` (all non-IDTypeInfo functions), `mask_query.cc`, `mask_evaluate.cc`, `mask_ops.cc`, `mask_draw.cc`, all editor dispatch (icons, outliner, template_id browse string, buttons_context), full `ANIMTYPE_MASKLAYER` anim channel chain (mask uses per-layer channels, not a DS-wrapper — no ANIMTYPE_DSMASK exists), full depsgraph builder dispatch, all `BKE_mask_*` API. `bpy.context.edit_mask` and `bpy.context.active_object.mask` still valid — the runtime mask object is accessed via context, not `bpy.data.masks`.

**Claude AI contributor (2026-05-13):** ID_MSK fold-down across 4 layers on branch `claude/update-ci-status-5uAPa`. 4 code commits pushed. Key distinctions: no ANIMTYPE_DSMASK exists (mask anim uses ANIMTYPE_MASKLAYER — per-layer channels, not a type-level DS-wrapper), so no anim chain cleanup needed; `BLT_I18NCONTEXT_ID_MASK` kept unlike LP/PAL (legitimate non-ID borrowers in rna_mask.cc and rna_brush.cc); `sequencer_edit.cc` needed hardcoded string fix because `BKE_idtype_idcode_to_name` returns nullptr after INIT_TYPE removal; `editmesh_bisect.cc` Scar 13 remap (unrelated `use_fill` prop borrowed the mask i18n context). Pending CI.

**0.7.0 permanent home (2026-05-17):** Commits `9c8dbc3c` (all layers) + `0d375e53` (Codex fixes). `NodeCompositeMask` storage added to `DNA_node_types.h` with node-owned `Mask*` + metadata fields `sfra/efra/flag/masklay_act/name[66]/_pad[6]`. `BKE_mask.hh` + `mask.cc`: `new_nodetree` / `copy_nodetree` / `free_nodetree` / `write_layers` / `read_layers` / `drain_from_bmain` helpers; `new_nodetree` sets `ID_MSK` prefix bytes so compositor cache keys are globally unique. `node_composite_mask.cc` rewritten with storage type + blend callbacks; write syncs metadata from mask into struct; read restores from struct into mask (efra==0 sentinel for pre-502.28 files); `template_id` removed. Versioning 502.27: compositor CMP_NODE_MASK nodes migrate mask from `node.id` into `NodeCompositeMask` storage (including metadata); sequencer strip and modifier mask references nullified (Category A). Drain called post-load in `readfile.cc`. Subversion 26 → 27 → 28. `bmain->masks` Category C leak resolved.

---

### ID_VF — VFont ✓ complete (pending CI)

Literal grep: 45 hits. True blast radius: ~55 hits across ~30 files.

VFont is a fold-down, not a chisel. All runtime functionality kept. Text objects, geometry nodes string-to-curves, SOCK_FONT node sockets, depsgraph evaluation — all preserved. Only the ID registration machinery removed.

**Key notes:**
- **No anim chain removal** — VFont has no `ANIMTYPE_DSVFONT`, no `ACF_DSVFONT`, no `ADS_FILTER_NOVFONT`. VFont is not animatable directly; text object properties are animated via Object ID, not VFont. Nothing to touch in the anim system.
- **Scar 10 inside BKE_vfont_load()** — VFont's allocation happens inside `BKE_vfont_load()` (which also parses the font file), unlike other types that have a dedicated `BKE_X_add()`. Scar 10 applied surgically: only the `BKE_libblock_alloc` call replaced with `MEM_new<VFont>` + manual listbase insert; remaining `BKE_vfont_load` logic unchanged.
- **BLT_I18NCONTEXT_ID_VFONT fully removed** — no external borrowers (unlike ID_MSK where rna_mask.cc/rna_brush.cc legitimately used the constant). Not present in `interface_template_id.cc` MULTI_CTXT list (VFont was never added there). Fully removed from `BLT_translation.hh`.
- **SOCK_FONT kept** — active geometry nodes socket type; `node_geo_input_font.cc`, `node_geo_string_to_curves.cc`, all SOCK_FONT handling kept entirely.
- **`rna_space.cc` category_misc** — `FILTER_ID_VF |` removed from asset browser `category_misc` filter group.
- **`sequencer_clipboard.cc` VSE_COPYBUFFER_IDTYPES** — includes `ID_VF`; stays valid since deprecated define has same numeric value.

| Layer | Files changed | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entry → deprecated `#define`), `DNA_vfont_types.h` (Scar 8: entire `#ifdef __cplusplus` block removed — id_type only, no DNA_DEFINE_CXX_METHODS), `DNA_ID.h` (`FILTER_ID_VF`, `INDEX_ID_VF`, FILTER_ID_ALL entry removed) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern removed), `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4), `main.cc` (CASE_ID_INDEX + lb[] removed; which_libbase `case ID_VF:` KEPT — Scar 2), `vfont.cc` (IDTypeInfo block removed; `BKE_vfont_load()` → MEM_new<VFont> + manual insert — Scar 10; static blend I/O callbacks kept — Scar 17) | ✓ |
| `makesrna` | `rna_ID.cc` (4 entries — enum item, filter item, base_type check, switch case; both `case ID_VF:` runtime mappings KEPT), `rna_main_api.cc` (load func + tag funcs + collection accessor removed), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` (RNA_def_main_fonts removed; RNA_def_vfont KEPT — Scar 15), `rna_space.cc` (FILTER_ID_VF from category_misc), `BLT_translation.hh` (BLT_I18NCONTEXT_ID_VFONT removed — Scar 13; not in MULTI_CTXT list) | ✓ |
| `python` | `settings.py` ("fonts" data path), `_bpy_types.py` ("fonts" attr_links), `space_outliner.py` (bpy.data.fonts orphan condition) | ✓ |

**What stays (fold-down keeps all runtime code):** `vfont.cc` (all non-IDTypeInfo functions including `BKE_vfont_load`, `BKE_vfont_copy`, `vfont_blend_write`, `vfont_blend_read_data`), `BKE_vfont.hh`, all `curve_deform.cc` / `text_layout.cc` text rendering, all `OB_FONT` handling throughout editors, full depsgraph `build_vfont` dispatch, all SOCK_FONT geometry node / compositor handling. `bpy.context.object.data.font` still valid — font assignment via text object data, not `bpy.data.fonts`.

**Claude AI contributor (2026-05-13):** ID_VF fold-down across 4 layers on branch `claude/update-ci-status-5uAPa`. 4 code commits pushed. Key distinction from other fold-downs: no dedicated `BKE_vfont_add()` — allocation lives inside `BKE_vfont_load()` which parses the font simultaneously; Scar 10 applied surgically inside that function. SOCK_FONT socket handling confirmed active runtime code and fully kept. BLT_I18NCONTEXT_ID_VFONT fully removed (no external borrowers unlike ID_MSK). Pending CI.

---

### ID_BR — Brush ✓ complete (pending CI)

True blast radius: 119 literal / ~135 true hits — fold-down, not chisel; all runtime code kept.

**Key notes:**
- **No anim chain** — Brush has no ANIMTYPE_DSBRUSH, no ACF_DSBRUSH, no ADS_FILTER_NOBRUSH. Nothing to remove.
- **Scar 8 partial** — `DNA_brush_types.h` block has `DNA_DEFINE_CXX_METHODS(Brush)` + `id_type = ID_BR`. Removed only `id_type` line; guard + CXX methods stay (same as ID_LT).
- **Scar 10** — `BKE_brush_add` → `MEM_new<Brush>` + manual insert. `brush_init_data` (static in same file) called after insert. `lib_id_test.cc` secondary crash site patched: `BKE_id_new(ctx.bmain, ID_BR, ...)` → `&BKE_brush_add(...)→id`.
- **Scar 13 partial** — `BLT_I18NCONTEXT_ID_BRUSH` KEPT (20+ borrowers in rna_brush.cc + dynamicpaint.cc). Only `interface_template_id.cc` MULTI_CTXT entry removed.
- **Compile-error sites caught in audit** — `scene.cc:1611` FILTER_ID_BR in dependencies_id_types, `ED_asset_type.hh:21` FILTER_ID_BR in non-experimental flags. Both fixed by removing `FILTER_ID_BR |`.
- **Python copy-to-selected** — `bpy.data.brushes` fallback in wm.py replaced with `[]`; outliner path still works.
- **Final Bucket 3 fold-down** — datablock audit closed at 39 → ~19 ID types.

| Layer | Files | Status |
|-------|-------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum → deprecated `#define`), `DNA_brush_types.h` (Scar 8 partial: `id_type` line only; `DNA_DEFINE_CXX_METHODS` + guard kept), `DNA_ID.h` (`FILTER_ID_BR`, `INDEX_ID_BR`, FILTER_ID_ALL entry removed) | ✓ |
| `blenkernel` | `BKE_idtype.hh` (extern removed), `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2 — Scar 4), `main.cc` (CASE_ID_INDEX + lb[] removed; which_libbase `case ID_BR:` KEPT — Scar 2), `brush.cc` (IDTypeInfo block removed; `BKE_brush_add` → MEM_new<Brush> + manual insert + brush_init_data call — Scar 10), `lib_id_test.cc` (BKE_id_new crash site patched) | ✓ |
| `makesrna` | `rna_ID.cc` (enum items + filter items removed; both `case ID_BR:` runtime mappings KEPT), `rna_main_api.cc` (new func + tag funcs + collection accessor removed), `rna_main.cc` (listbase funcs + table entry removed), `rna_internal.hh` (`RNA_def_main_brushes` removed; `RNA_def_brush` KEPT — Scar 15), `rna_space.cc` (FILTER_ID_BR from category_misc), `interface_template_id.cc` (`BLT_I18NCONTEXT_ID_BRUSH` from MULTI_CTXT — Scar 13), `scene.cc` (FILTER_ID_BR from dependencies_id_types), `ED_asset_type.hh` (FILTER_ID_BR from non-experimental flags) | ✓ |
| `python` | `settings.py` ("brushes" data path removed), `_bpy_types.py` ("brushes" from attr_links), `wm.py` (bpy.data.brushes fallback → `[]`) | ✓ |

**What stays (fold-down keeps all runtime code):** `brush.cc` (all non-IDTypeInfo functions: `BKE_brush_add`, `BKE_brush_copy`, `BKE_brush_free`, `BKE_brush_size_get/set`, all paint/sculpt brush functions), `BKE_brush.hh`, all `rna_brush.cc` RNA definitions, full depsgraph brush dispatch, all paint mode brush panel UI, all sculpt mode brush functionality, all `BKE_paintmode_*` / `BKE_paint_*` brush accessors. `bpy.context.tool_settings.*.brush` still valid — brushes accessed via tool settings, not `bpy.data.brushes`.

**Claude AI contributor (2026-05-13):** ID_BR fold-down across 4 layers on branch `claude/update-ci-status-5uAPa`. 4 code commits pushed. Final Bucket 3 fold-down; datablock audit closed at 39 → ~19 ID types. Key distinction: Brush is the highest blast radius type in Bucket 3 (119 literal hits); every paint and sculpt mode touches bmain->brushes every frame. All runtime paint/sculpt code confirmed kept. BLT_I18NCONTEXT_ID_BRUSH retained (20+ borrowers). Two compile-error sites (scene.cc, ED_asset_type.hh) caught during audit and fixed in makesrna layer.

**0.5.0 CI fixes (2026-05-14):** Six post-fold-down CI failures resolved across five PRs (#175–#179) on branch `ci-consideration`. All failures traced to Bucket 3 fold-down types demoted from `ID_Type` enum to plain `#define` int constants — MSVC rejects implicit int→enum conversions. Failures: (1) `FILTER_ID_MSK` undefined in space_image.cc/space_clip.cc remap guards (Scar 19 Mode A: restored `#define FILTER_ID_MSK` in DNA_ID.h, absent from `FILTER_ID_ALL`). (2) `socket_type_to_id_type()` returning `ID_VF`/`ID_MSK` — C2440; added `SOCK_TEXTURE` nullopt case + `static_cast<ID_Type>` on returns (Scar 19 Mode B). (3) Six `asset_edit_id_from_weak_reference(bmain, ID_BR, ...)` calls in brush_asset_ops.cc, paint.cc, erase.cc — C2664; `static_cast<ID_Type>(ID_BR)`. (4) `BKE_id_new_nomain<Brush>` in grease_pencil/paint.cc — C2039 (`Brush::id_type` removed by fold-down); added `BKE_brush_new_nomain()` to brush.cc/BKE_brush.hh using Scar 10 manual allocation. (5) `WM_operator_properties_id_lookup_from_name_or_session_uid(bmain, op->ptr, ID_MSK)` in node_add.cc — C2664; `static_cast<ID_Type>(ID_MSK)`. (6) `BLI_strncpy` undefined in brush.cc — C3861; missing `#include "BLI_string.h"` (surfaced only in full release build, not lite build). **Scar 19 documented** with both failure modes, detection greps, and known `ID_Type` vs `short/int` callee lists. CI green: Windows x64, build 81, commit `d6ee8478`.

**Version bump (2026-05-14):** `BLENDED_VERSION_MINOR` updated from 5 to 6 in `BKE_blender_version.h`. 0.5.0 datablock audit layer CI-complete; 0.6.x depsgraph audit dev cycle begins. Packaged artifacts now correctly labelled `Blended-0.6.0-windows-x64`.

---

## 0.4.0 — 2026-05-08

Bucket 5 + 6 fossil removals — 9 ID types removed across the same chisel pattern as 0.3.0. CI green (Windows x64, build 70, commit `7bd69df`) — 9 of 9 types complete.
Chisel order: **ID_PC ✓** → **ID_SPK ✓** → **ID_PA ✓** → **ID_GD_LEGACY ✓** → **ID_LS ✓** → **ID_MB ✓** → **ID_TE ✓** → **ID_CU_LEGACY ✓** → **ID_CF ✓**.
*(Order corrected in PR #126 fix — initial commit had ID_CF first, contradicting CLAUDE.md Key note 8. Scar 7.)*

**Key notes:**
- **Scar 2 mandatory for:** `ID_GD_LEGACY` (`bmain->gpencils` — OB_GPENCIL_LEGACY objects still active), `ID_LS` (`bmain->linestyles` — legacy file loads populate it), `ID_PA` (`bmain->particles` — versioning_250–400 + versioning_legacy iterate it), `ID_TE` (`bmain->textures` — versioning_250/260/280/legacy iterate it), `ID_CU_LEGACY` (`bmain->curves` — 23+ iterations across versioning_250–520, anim_data_bmain_utils.cc, anim_sys.cc). `ID_PC`, `ID_SPK`, `ID_MB`, `ID_CF` — no Scar 2 rescue (true fossils; no versioning iteration).
- `ID_CU_LEGACY` and `ID_GD_LEGACY` have active migration paths — only the type *registration* goes, not the converters.
- ~~`ID_LS` is already guarded by `#ifdef WITH_FREESTYLE`~~ — verified false for core registration files; `linestyle.cc` and render_shading.cc ID_LS cases are outside the guard. Full removal required.
- `ID_LS` known latent leak: opening a legacy `.blend` with Freestyle data in a `WITH_FREESTYLE=OFF` build populates `bmain->linestyles` via the kept `which_libbase` routing, but that listbase is not in `BKE_main_lists_get`, so `BKE_main_free` does not free those IDs. Accepted artifact — no Freestyle fixtures in CI, does not affect release builds. Fix if needed: blenloader post-read pass draining `bmain->linestyles` when `WITH_FREESTYLE=OFF`.
- **Shared switch cases:** batch removals per file rather than per type — depsgraph (`deg_builder_nodes.cc`, `deg_builder_relations.cc`), outliner (`outliner_draw.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`), and RNA (`rna_ID.cc`, `rna_main_api.cc`) contain cases for many types side by side.
- ~~`brush_test.cc` uses `ID_TE` in test fixtures~~ — test fixtures deleted in makesdna/blenkernel layers.
- ~~`depsgraph.cc:160` has a `!= ID_PA` guard~~ — resolved in ID_PA chisel; guard changed to `!= ID_SCE`.

### ID_PC — PaintCurve ✓ complete

**Pre-chisel blast radius audit (21 literal / ~35 true hits):**

makesdna (3 files): `DNA_ID_enums.h:158` (enum → deprecated #define); `DNA_brush_types.h:192` (Brush::paint_curve field) + `:482–500` (PaintCurvePoint/PaintCurve struct definitions); `DNA_ID.h:655,695` (shared macro checks); `DNA_undo_system_types.h` (UNDO_REF_ID_TYPE).

blenkernel (5 files): `BKE_idtype.hh:331`; `idtype.cc:168` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:1046` (CASE_ID_INDEX + lb[] — no Scar 2); `BKE_main.hh:394` (paintcurves field); `paint.cc:185–247` (IDTypeInfo + copy/free/blend-write/read callbacks); `brush.cc:229,550` (FOREACHID + FILTER_ID_PC in deps); `brush_test.cc:64,95` (test fixtures rewritten); `BKE_paint.hh:149,262`; `BKE_undo_system.hh:50`.

editors (10 files): DELETED: `paint_curve.cc`, `paint_curve_undo.cc`, `transform_convert_paintcurve.cc`; `paint_cursor.cc:877–896`; `paint_stroke.cc:1276–1293`; `interface_icons.cc:2085`; `interface_template_id.cc:901`; `render_opengl.cc:643`; `outliner_draw.cc:2583`; `outliner_intern.hh:173`; `outliner_tools.cc:162`; `tree_element_id.cc:89`.

depsgraph (2 files): `deg_builder_relations.cc:610`; `deg_builder_nodes.cc:663`.

makesrna (4 files): `rna_ID.cc:57,448,538`; `rna_main_api.cc:866`; `rna_brush.cc` (paint_curve RNA prop); `rna_sculpt_paint.cc` (PaintCurve RNA defs, 7 sites).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h`, `DNA_brush_types.h` (id_type constexpr, PaintCurvePoint/PaintCurve structs, Brush::paint_curve field), `DNA_ID.h` (shared macro checks) | ✓ |
| `blenkernel` | `idtype.cc`, `main.cc`, `paint.cc` (IDTypeInfo + callbacks), `brush.cc` (FOREACHID, deps), `brush_test.cc` (test fixtures rewritten); headers: `BKE_idtype.hh`, `BKE_main.hh`, `BKE_paint.hh`, `BKE_undo_system.hh` | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_main_api.cc`, `rna_main.cc`, `rna_brush.cc`, `rna_sculpt_paint.cc`, `rna_space.cc`, `rna_internal.hh` | ✓ |
| `editors` | `paint_curve.cc` (deleted), `paint_curve_undo.cc` (deleted), `transform_convert_paintcurve.cc` (deleted); `paint_cursor.cc/hh`, `paint_stroke.cc`, `paint_ops.cc`, `paint_intern.hh`, `transform_convert.cc/hh`, `transform_generics.cc`, `interface_icons.cc`, `interface_template_id.cc`, `render_opengl.cc`, `outliner_draw.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `BLT_translation.hh` | ✓ |
| `depsgraph` | `deg_builder_relations.cc`, `deg_builder_nodes.cc` | ✓ |

### ID_SPK — Speaker ✓ complete

**Pre-chisel blast radius audit (23 literal / ~45 true hits):**

makesdna (5 files): `DNA_ID_enums.h` (enum → deprecated #define); `DNA_ID.h` (FILTER_ID_SPK, INDEX_ID_SPK, FILTER_ID_ALL); `DNA_object_types.h` (OB_SPEAKER enum + macros); `DNA_userdef_types.h` (dupflag default); DELETED: `DNA_speaker_types.h` (entire struct).

blenkernel (10+ files): `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc` (CASE_ID_INDEX + lb[] — no Scar 2); `object.cc`; `sound.cc` (speaker loop + speaker_handles removed); `nla.cc` (BKE_nla_add_soundstrip removed); `anim_data_bmain_utils.cc`; `anim_sys.cc`; `geometry_set_instances.cc`; DELETED: `speaker.cc`, `BKE_speaker.hh`; headers: `BKE_idtype.hh`, `BKE_main.hh`, `BKE_nla.hh`, `BKE_scene_runtime.hh`.

makesrna (9 files): `rna_ID.cc`; `rna_main_api.cc`; `rna_main.cc`; `rna_object.cc`; `rna_userdef.cc`; `rna_action.cc`; `rna_space.cc`; `rna_space_api.cc`; `rna_internal.hh`; DELETED: `rna_speaker.cc`.

editors (26+ files): `interface_icons.cc`; `interface_template_id.cc`; `render_opengl.cc`; `outliner_draw.cc`; `outliner_select.cc`; `outliner_intern.hh`; `outliner_tools.cc`; `tree_element_id.cc`; `space_view3d.cc`; `buttons_context.cc`; `object_add.cc` (OBJECT_OT_speaker_add deleted); `object_intern.hh`; `object_ops.cc`; `object_relations.cc`; `nla_edit.cc` (NLA_OT_soundclip_add deleted); `nla_intern.hh`; `nla_ops.cc`; `nla_draw.cc`; `nla_tracks.cc`; `nla_buttons.cc`; `anim_filter.cc`; `anim_channels_defines.cc` (ACF_DSSPK + 3 callbacks + table entry); `anim_channels_edit.cc` (ANIMTYPE_DSSPK ×9 fallthroughs); `anim_deps.cc`; `transform_convert_action.cc`; `BLT_translation.hh` (BLT_I18NCONTEXT_ID_SPEAKER); `ED_anim_api.hh` (ANIMTYPE_DSSPK enum).

draw (5 files): `overlay_instance.hh/.cc`; `overlay_private.hh`; `overlay_bounds.hh`; DELETED: `overlay_speaker.hh`.

depsgraph (8 files): `deg_builder_nodes.cc/.h`; `deg_builder_nodes_scene.cc`; `deg_builder_relations.cc/.h`; `deg_builder_relations_scene.cc`; `deg_node_operation.hh/.cc` (SPEAKER_EVAL opcode removed).

python (10 files): `bl_ui/__init__.py`; `space_dopesheet.py`; `space_outliner.py`; `space_userpref.py`; `space_view3d.py`; `bl_operators/wm.py`; `_bpy_types.py`; `_bl_i18n_utils/settings.py`; `_rna_manual_reference.py`; DELETED: `properties_data_speaker.py`.

blenloader (1 file): `versioning_520.cc` (502.23 pass — OB_SPEAKER → OB_EMPTY).

io (2 files): `usd_hierarchy_iterator.cc`; `abc_hierarchy_iterator.cc`.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h`, `DNA_speaker_types.h` (deleted), `DNA_ID.h` (FILTER/INDEX macros), `DNA_object_types.h` (OB_SPEAKER enum + macros), `DNA_userdef_types.h` (dupflag default) | ✓ |
| `blenkernel` | `idtype.cc`, `main.cc`, `object.cc`, `sound.cc` (speaker loop + speaker_handles), `nla.cc` (BKE_nla_add_soundstrip), `anim_data_bmain_utils.cc`, `anim_sys.cc`, `geometry_set_instances.cc`; `speaker.cc` (deleted), headers: `BKE_idtype.hh`, `BKE_main.hh`, `BKE_nla.hh`, `BKE_scene_runtime.hh`, `BKE_speaker.hh` (deleted) | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_main_api.cc`, `rna_main.cc`, `rna_object.cc`, `rna_userdef.cc`, `rna_action.cc`, `rna_space.cc`, `rna_space_api.cc`, `rna_internal.hh`; `rna_speaker.cc` (deleted) | ✓ |
| `editors` | `interface_icons.cc`, `interface_template_id.cc`, `render_opengl.cc`, `outliner_draw.cc`, `outliner_select.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `space_view3d.cc`, `buttons_context.cc`, `object_add.cc` (OBJECT_OT_speaker_add deleted), `object_intern.hh`, `object_ops.cc`, `object_relations.cc`, `space_nla/nla_edit.cc` (NLA_OT_soundclip_add deleted), `nla_intern.hh`, `nla_ops.cc`, `nla_draw.cc`, `nla_tracks.cc`, `nla_buttons.cc`, `anim_filter.cc`, `anim_channels_defines.cc` (ACF_DSSPK deleted), `anim_channels_edit.cc`, `anim_deps.cc`, `transform/transform_convert_action.cc`, `BLT_translation.hh` (BLT_I18NCONTEXT_ID_SPEAKER), `ED_anim_api.hh` (ANIMTYPE_DSSPK) | ✓ |
| `draw` | `overlay_speaker.hh` (deleted), `overlay_instance.hh`, `overlay_instance.cc`, `overlay_private.hh`, `overlay_bounds.hh` | ✓ |
| `depsgraph` | `deg_builder_nodes.cc`, `deg_builder_nodes.h`, `deg_builder_nodes_scene.cc`, `deg_builder_relations.cc`, `deg_builder_relations.h`, `deg_builder_relations_scene.cc`, `deg_node_operation.hh`, `deg_node_operation.cc` (SPEAKER_EVAL removed) | ✓ |
| `python` | `properties_data_speaker.py` (deleted), `bl_ui/__init__.py`, `space_dopesheet.py`, `space_outliner.py`, `space_userpref.py`, `space_view3d.py`, `bl_operators/wm.py`, `_bpy_types.py`, `_bl_i18n_utils/settings.py`, `_rna_manual_reference.py` | ✓ |
| `blenloader` | `versioning_520.cc` (502.23 pass — OB_SPEAKER → OB_EMPTY), `BKE_blender_version.h` (subversion bump) | ✓ |
| `io` | `io/usd/intern/usd_hierarchy_iterator.cc`, `io/alembic/exporter/abc_hierarchy_iterator.cc` | ✓ |

### ID_PA — ParticleSettings ✓ complete

**Pre-chisel blast radius audit (35 hits):**

makesdna (4 files): `DNA_ID_enums.h:152` (enum entry → deprecated #define); `DNA_particle_types.h:533` (id_type constexpr); `DNA_ID.h` (FILTER_ID_PA, INDEX_ID_PA, FILTER_ID_ALL).

blenkernel (2 files): `idtype.cc:162` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:1032` (which_libbase case — KEEP particles field + Scar 2 routing); `texture.cc:486,516` (×2).

editors (9+ files): `buttons_context.cc:517`; `interface_icons.cc:2081`; `interface_template_id.cc:636,891`; `render_shading.cc:3045,3075`; `render_opengl.cc:624`; `outliner_draw.cc:2585`; `outliner_intern.hh:157`; `outliner_tools.cc:157`; `tree_element_id.cc:77`; `anim_filter.cc:2676`; `anim_channels_defines.cc:329` (ELEM shared with MA).

depsgraph (4 files): `depsgraph_tag.cc:157,635`; `deg_builder_relations.cc:600`; `deg_builder_nodes.cc:653`; `depsgraph.cc:160` (teardown guard → `!= ID_SCE`).

animrig (1 file): `animdata.cc:125`.

makesrna (7 files): `rna_ID.cc:59,442,534,1050` (×4); `rna_texture.cc:272`; `rna_particle.cc:1014`; `rna_boid.cc:232`; `rna_color.cc:386`; `rna_object_force.cc:671`; `rna_main_api.cc:858`.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entry → deprecated `#define`), `DNA_particle_types.h` (id_type constexpr), `DNA_ID.h` (FILTER_ID_PA, INDEX_ID_PA, FILTER_ID_ALL) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2), `main.cc` (CASE_ID_INDEX, lb[] — KEEP which_libbase routing + particles field as Scar 2), `texture.cc` (×2), `particle.cc` (IDTypeInfo + all callbacks + fluid_free_settings), `BKE_idtype.hh`, `BKE_main.hh` (particles field restored as non-indexed Scar 2 listbase — see correction note), `anim_data_bmain_utils.cc` (missed in original chisel — ANIMDATA_IDS_CB removed) | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_main_api.cc` (RNA_def_main_particles, rna_Main_particles_new), `rna_main.cc` (listbase macro + table entry), `rna_internal.hh`, `rna_space.cc` (FILTER_ID_PA in asset browser misc category — literal grep miss) | ✓ |
| `editors` | `buttons_context.cc`, `interface_icons.cc`, `interface_template_id.cc`, `render_shading.cc` (×2), `render_opengl.cc`, `outliner_draw.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `anim_filter.cc`, `anim_channels_defines.cc` | ✓ |
| `depsgraph` | `depsgraph_tag.cc` (×2), `deg_builder_relations.cc`, `deg_builder_nodes.cc`, `depsgraph.cc` (teardown guard: `!= ID_PA` → `!= ID_SCE`) | ✓ |
| `animrig` | `animdata.cc` | ✓ |

### ID_GD_LEGACY — Old Grease Pencil ✓ complete

*Session note (2026-04-30): Three key true-blast-radius findings: (1) bmain->gpencils kept as Scar 2 listbase — OB_GPENCIL_LEGACY and annotation creation still need it. (2) All depsgraph sites (depsgraph_tag.cc:72,626; deg_builder_nodes.cc:630; deg_builder_relations.cc:580,2758) left untouched — bGPdata evaluation must survive. (3) material.cc mat/totcol pointer cases initially removed then restored — OB_GPENCIL_LEGACY objects have material slots. Active migration: grease_pencil_convert_legacy.cc and blendfile_link_append.cc converter code kept; only the type registration went.*

**Pre-chisel blast radius audit (56 hits, 32 files):**

makesdna (4 files): `DNA_ID_enums.h:151` (enum entry → deprecated #define); `DNA_gpencil_legacy_types.h:711` (id_type constexpr); `DNA_object_types.h:747,762` (object type macros ×2); `DNA_ID.h:1162,1195,1244` (FILTER_ID_GD, FILTER_ID_ALL, INDEX_ID_GD).

blenkernel (9 files): `BKE_idtype.hh:324` (extern decl); `gpencil_legacy.cc:267,269,271,654` (IDTypeInfo callbacks + alloc call); `idtype.cc:161` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:131,1027,1071` (CASE_ID_INDEX + which_libbase case + lb[] — KEEP which_libbase); `material.cc:427,455,850` (×3); `deform.cc:460,481` (×2); `grease_pencil_convert_legacy.cc:3057,3151` KEEP; `blendfile_link_append.cc:555` KEEP; `scene.cc:1611` (FILTER_ID_GD from deps); `movieclip.cc:298` (IDTypeInfo dep check).

blenloader (2 files — KEEP): `versioning_250.cc:444` (GS write); `versioning_common.cc:61,62` (GD_LEGACY → GP v3 marker).

editors (10 files): `interface_icons.cc:2055`; `interface_template_id.cc:588,885`; `object_data_transform.cc:816`; `render_opengl.cc:649`; `outliner_select.cc:1295`; `outliner_draw.cc:2556`; `outliner_intern.hh:156`; `outliner_tools.cc:156`; `tree_element_id.cc:56`; `space_node.cc:1537`; `space_image.cc:1214` (FILTER_ID_GD).

draw (1 file): `draw_context.cc:1166` (DEG_id_type_any_exists → gpencil-only). depsgraph (3 files): `depsgraph_tag.cc:72,626`; `deg_builder_nodes.cc:630`; `deg_builder_relations.cc:580,2758`. makesrna (4 files): `rna_ID.cc:41,124,377,477`; `rna_main_api.cc:831`; `rna_main.cc`; `rna_space.cc:3975` (FILTER_ID_GD in misc filter — literal grep miss).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entry → deprecated `#define`), `DNA_gpencil_legacy_types.h` (id_type constexpr), `DNA_object_types.h` (OB_DATA_SUPPORT_ID macros ×2), `DNA_ID.h` (FILTER_ID_GD_LEGACY, INDEX_ID_GD_LEGACY, FILTER_ID_ALL) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2), `main.cc` (CASE_ID_INDEX, lb[] — KEEP which_libbase routing), `gpencil_legacy.cc` (IDTypeInfo block removed — KEEP alloc call), `material.cc` (render case removed, mat/totcol pointer cases kept), `scene.cc` (FILTER_ID_GD_LEGACY from deps), `movieclip.cc` (FILTER_ID_GD_LEGACY from deps); `BKE_idtype.hh` (extern decl); `BKE_main.hh` KEPT, `deform.cc` KEPT | ✓ |
| `blenloader` | `versioning_250.cc` KEPT, `versioning_common.cc` KEPT (converter logic) | ✓ |
| `makesrna` | `rna_ID.cc` (enum item, filter item, base_type check, case return), `rna_main_api.cc` (RNA_def_main_annotations, rna_Main_annotations_new, RNA_MAIN_ID_TAG_FUNCS_DEF(gpencils)), `rna_main.cc` (listbase macro + table entry), `rna_internal.hh` (decl), `rna_space.cc` (FILTER_ID_GD_LEGACY in asset browser misc — literal grep miss) | ✓ |
| `editors` | `interface_icons.cc`, `interface_template_id.cc` (×2), `object_data_transform.cc`, `render_opengl.cc`, `outliner_draw.cc`, `outliner_select.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `space_node.cc`, `space_image.cc` | ✓ |
| `draw` | `draw_context.cc` (gpencil_any_exists simplified to ID_GP only) | ✓ |
| `depsgraph` | `depsgraph_tag.cc`, `deg_builder_nodes.cc`, `deg_builder_relations.cc` — **ALL KEPT** (OB_GPENCIL_LEGACY objects still exist at runtime; geometry node building and relations for bGPdata must survive) | ✓ |

### ID_LS — FreestyleLineStyle ✓ complete

**Pre-chisel blast radius audit (28 literal / ~50 true hits):**

makesdna (4 files): `DNA_ID_enums.h:156` (enum → deprecated #define); `DNA_linestyle_types.h:649` (id_type constexpr); `DNA_ID.h` (FILTER_ID_LS, INDEX_ID_LS, FILTER_ID_ALL); `DNA_action_types.h` (ADS_FILTER_NOLINESTYLE).

blenkernel (4+ files): `BKE_idtype.hh` (extern decl); `idtype.cc:166` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:1042` (CASE_ID_INDEX + lb[] — KEEP which_libbase routing + linestyles Scar 2); `linestyle.cc` (IDTypeInfo block removed — KEEP BKE_linestyle_new); `node.cc:5153`; `texture.cc:480,513` (×2); `scene.cc` (FILTER_ID_LS from deps).

blenloader (2 files): `versioning_500.cc:4494`; `versioning_450.cc:5891`.

editors (26 files): `buttons_texture.cc`; `buttons_context.cc` (linestyle path fn + pinnable fn + dispatch + "line_style" member + FS texture slot); `interface_icons.cc`; `interface_template_id.cc`; `interface_template_preview.cc` (×3); `render_shading.cc` (×3 incl. FreestyleLineStyle paste context); `render_opengl.cc`; `outliner_draw.cc`; `outliner_intern.hh`; `outliner_tools.cc`; `tree_element_id.cc`; DELETED: `tree_element_id_linestyle.cc/.hh`; `space_node.cc` (NC_LINESTYLE ×2); `anim_channels_defines.cc` (ACF_DSLINESTYLE 3 fns + struct + table entry); `anim_channels_edit.cc` (ANIMTYPE_DSLINESTYLE ×9); `anim_deps.cc`; `anim_filter.cc` (fn + call site + case); `ED_anim_api.hh` (ANIMTYPE_DSLINESTYLE + FILTER_LS_SCED); `nla_buttons.cc`; `nla_draw.cc`; `nla_tracks.cc`; `transform_convert_action.cc`; `rna_action.cc` (show_linestyles prop).

depsgraph (5 files): `deg_eval_copy_on_write.cc` (SPECIAL_CASE ×4 + sizeof + include removed); `deg_builder_relations.cc/.h` (case + fn + decl); `deg_builder_nodes.cc/.h` (case + fn + decl); `deg_builder_relations_view_layer.cc`; `deg_builder_nodes_view_layer.cc`.

nodes (2 files): `shader_nodes_inline.cc` (ShaderNodeOutputLineStyle case); `node_texture_tree.cc` (unguarded SNODE_TEX_LINESTYLE branch + include).

makesrna (7 files): `rna_ID.cc`; `rna_texture.cc` (NC_LINESTYLE case); `rna_color.cc` (×3); `rna_space.cc` (FILTER_ID_LS in shading filter); `rna_main_api.cc`; `rna_main.cc`; `rna_internal.hh`.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum → deprecated `#define`), `DNA_linestyle_types.h` (id_type constexpr), `DNA_ID.h` (FILTER_ID_LS, INDEX_ID_LS, FILTER_ID_ALL), `DNA_action_types.h` (ADS_FILTER_NOLINESTYLE) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + CASE_IDINDEX ×2), `main.cc` (CASE_ID_INDEX, lb[] — KEEP which_libbase routing), `linestyle.cc` (IDTypeInfo block removed — KEEP alloc call), `node.cc` (node tree case), `texture.cc` (×2), `scene.cc` (FILTER_ID_LS from deps); `BKE_idtype.hh` (extern decl) | ✓ |
| `blenloader` | `versioning_500.cc` (`, ID_LS` from ELEM), `versioning_450.cc` (`, ID_LS` from ELEM) | ✓ |
| `makesrna` | `rna_ID.cc` (enum item, filter item, base_type check, case return), `rna_texture.cc` (NC_LINESTYLE case), `rna_color.cc` (×3), `rna_space.cc` (FILTER_ID_LS from shading filter), `rna_main_api.cc`, `rna_main.cc` (listbase macro + table entry), `rna_internal.hh`, `rna_action.cc` (show_linestyles prop) | ✓ |
| `editors` | `buttons_texture.cc`, `buttons_context.cc` (linestyle path fn + pinnable fn + dispatch + "line_style" member + FS texture slot), `interface_icons.cc`, `interface_template_id.cc` (×2), `interface_template_preview.cc` (×3), `render_shading.cc` (×3 incl. FreestyleLineStyle paste context), `render_opengl.cc`, `outliner_draw.cc`, `outliner_intern.hh`, `outliner_tools.cc` (×2 + simplified unlink_texture_fn), `tree_element_id.cc`, `tree_element_id_linestyle.cc/.hh` (DELETED), `space_node.cc` (NC_LINESTYLE ×2), `anim_channels_defines.cc` (ACF_DSLINESTYLE 3 fns + struct + table entry), `anim_channels_edit.cc` (ANIMTYPE_DSLINESTYLE ×9), `anim_deps.cc` (×1), `anim_filter.cc` (animdata_filter_ds_linestyle fn + ANIMTYPE case + ANIMCHANNEL_NEW_CHANNEL call), `ED_anim_api.hh` (ANIMTYPE_DSLINESTYLE enum + FILTER_LS_SCED macro), `nla_buttons.cc`, `nla_draw.cc`, `nla_tracks.cc`, `transform_convert_action.cc` | ✓ |
| `nodes` | `shader_nodes_inline.cc` (ShaderNodeOutputLineStyle case), `node_texture_tree.cc` (SNODE_TEX_LINESTYLE unguarded branch) | ✓ |
| `depsgraph` | `deg_eval_copy_on_write.cc` (SPECIAL_CASE ×4 + sizeof(FreestyleLineStyle) + DNA include), `deg_builder_relations.cc/.h` (case + fn + forward decl), `deg_builder_nodes.cc/.h` (case + fn + forward decl), `deg_builder_relations_view_layer.cc` (call site), `deg_builder_nodes_view_layer.cc` (call site) | ✓ |

### 0.4.0 Cleanup fixes (2026-05-01)

Three post-chisel bugs found during first full build of the 0.4.0 removal set:

| Fix | File | Root cause |
|-----|------|-----------|
| Restore `#endif` balance in `DNA_particle_types.h` — remove dangling `#ifdef __cplusplus` | `makesdna/DNA_particle_types.h` | ID_PA chisel removed `id_type` + comment + `#endif` but left opening `#ifdef __cplusplus`; initial fix of placing `#endif` at end of struct was wrong (dna_parse.cc `strip_ignored_tokens()` would have voided all struct members from SDNA) |
| Remove blank continuation line in `TREESTORE_ID_TYPE` macro | `editors/space_outliner/outliner_intern.hh` | ID_SPK + ID_PA + ID_GD_LEGACY + ID_LS removed consecutively from middle of `ELEM()` call, leaving blank line with no `\` that silently terminated the macro |
| Remove `ANIMDATA_IDS_CB(bmain->particles.first)` | `blenkernel/intern/anim_data_bmain_utils.cc` | Missed site — not in literal or true blast radius audit for ID_PA |
| Apply Scar 2 to ID_PA — restore `bmain->particles` + `which_libbase` routing | `BKE_main.hh`, `blenkernel/intern/main.cc` | 15+ blenloader versioning sites (`versioning_250` through `versioning_400`, `versioning_legacy`) iterate `bmain->particles`; full field removal crashed legacy file loading |
| Fix `BKE_particlesettings_add` allocation crash — bypass IDType registry, use `MEM_new<ParticleSettings>` + manual ID init | `blenkernel/intern/particle.cc` | INIT_TYPE(ID_PA) removed → `BKE_libblock_alloc_notest` returns nullptr → `BKE_libblock_runtime_ensure(*id)` null dereference crash in all build types. Callers include `versioning_legacy.cc` and `fluid.cc` (live paths). See Scar 10. |
| Fix `BKE_gpencil_data_addnew` allocation crash — bypass IDType registry, use `MEM_new<bGPdata>` + manual ID init | `blenkernel/intern/gpencil_legacy.cc` | Same pattern: INIT_TYPE(ID_GD_LEGACY) removed. Called from annotation painting, gpencil operators, ruler gizmo — all live. |
| Fix `BKE_linestyle_new` allocation crash — bypass IDType registry, use `MEM_new<FreestyleLineStyle>` + manual ID init | `blenkernel/intern/linestyle.cc` | Same pattern: INIT_TYPE(ID_LS) removed. `freestyle.cc` (caller) is unconditionally compiled — not guarded by `WITH_FREESTYLE`. |
| Fix spurious `}` premature namespace close | `nodes/texture/node_texture_tree.cc` | ID_LS chisel removed `SNODE_TEX_LINESTYLE` else-if block but left a stray `}` that closed `namespace blender` at line 72, stranding 260 lines outside the namespace. All `bke::` references failed. Fix: delete the stray brace. |

### 0.4.0 Deferred-debt resolution + doc protocols (2026-05-01 cont.)

Resolves two deferred-debt items, syncs a stale version define, and adds two operational rules to CLAUDE.md.

| Change | Files | Notes |
|--------|-------|-------|
| Sync `BLENDED_VERSION_*` to 0.3.0 | `BKE_blender_version.h` | Defines were stuck at 0.2.0 even after the 0.3.0 tag shipped. Without this bump, the now-wired update checker would have flashed "0.3.0 available" to users already on 0.3.0. Commit `084414e6`. |
| Wire `bpy.app.blended_version_major/minor/patch` *(resolves deferred-debt item 6)* | `python/intern/bpy_app.cc`, `scripts/startup/blended_update_check.py` | Added three int fields to `app_info_fields[]` + matching `SetIntItem` calls in `make_app_info()`. Python-side `getattr(..., default)` fallback dropped. **Note:** real target was `bpy_app.cc` (PyStructSequence), not `rna_wm.cc` as CLAUDE.md previously claimed — `bpy.app` is a Python `PyStructSequence`, not RNA. CLAUDE.md note corrected. Commit `270760c9`. |
| Delete particle-add operators + Quick Explode *(resolves deferred-debt item 1)* | `editors/physics/particle_object.cc`, `physics_intern.hh`, `physics_ops.cc`, `bl_ui/properties_particle.py`, `bl_operators/object_quick_effects.py`, `bl_ui/space_view3d.py`, `modules/_rna_manual_reference.py` | `OBJECT_OT_particle_system_add/_remove` + `PARTICLE_OT_particle_system_remove_all` were live in the UI but silently broken since the ID_PA chisel — the operator path allocated ParticleSettings via Scar 10 but the broader machinery (depsgraph relations, modifier eval, simulation) was gone. `QuickExplode` chained `particle_system_add` + Explode modifier — useless without particles, deleted entire. Surgical delete (B option per the audit), -359 lines. `BKE_particlesettings_add` itself stays (still called by `fluid.cc:4433` Mantaflow output). Commit `b4f8e3e1`. |
| Codex-pass cleanup on the particle removal | `tests/python/ui_simulate/test_quick_effects.py`, `tests/python/CMakeLists.txt`, `bl_operators/object_quick_effects.py` | Post-commit verification turned up: `add_quick_explode()` UI test (would have crashed CI on the deleted operator), CMake test runner registration, two orphan imports (`IntProperty`, `pgettext_rpt as rpt_` only used by QuickExplode). Caught before CI but should have been pre-commit, not post-hoc — see Codex Standard operationalization below. Commit `e39bcd58`. |
| Doc: Session Discipline rule | `CLAUDE.md` | "Always run a todo list each session. Three+ maneuvers = list required." Hard threshold, not vibes. Commits `bdc8a5e7`, `336b8a60`. |
| Doc: Codex Standard operationalization | `CLAUDE.md` | The Codex verification pass is a todo-list item before commit/push, never after. Cites the `b4f8e3e1` / `e39bcd58` incident as the concrete reference for future sessions. Commit `3a6d1a8f`. |
| Consolidate `PHILOSOPHY.md` into `CLAUDE.md` | `CLAUDE.md`, `PHILOSOPHY.md` (deleted), `UPSTREAM_SYNC.md` | Spliced the 12 principles + mapping table + "For AI Assistants" checklist + Charlie attribution into a new `## Development Philosophy` section in `CLAUDE.md`, before `## Key Documentation`. So a session loads operational principles alongside operational rules. `PHILOSOPHY.md` deleted. `UPSTREAM_SYNC.md` epigraph link updated to point at the new section. The 0.1.0 historical release entry below still references `PHILOSOPHY.md` — kept intentionally as accurate-as-of-then. |

### ID_MB — MetaBall ✓ (0.4.0)

**Pre-chisel blast radius audit (60 literal / 130+ true hits):**

makesdna (4 files): `DNA_ID_enums.h:134` (enum → deprecated #define); `DNA_meta_types.h:91` (id_type constexpr); `DNA_object_types.h:735,742,756` (OB_MBALL macros shared w/ CU_LEGACY); `DNA_ID.h:1169,1196,1274` (FILTER_ID_MB, FILTER_ID_ALL, INDEX_ID_MB).

blenkernel (12+ files): `BKE_idtype.hh:307`; `idtype.cc:144` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:149,991,1088` (CASE_ID_INDEX + which_libbase + lb[] — all removed, no Scar 2); `BKE_main.hh:369` (metaballs field removed — true fossil); `material.cc:425,453,486,519,542,847` (×6); `object.cc:1933,1977,2225,4279` (×4); `object_update.cc:157,291`; `object_dupli.cc:312`; `lib_remap.cc:627`; `mesh_convert.cc:921,989`; `context.cc:1415,1498`; `lib_id.cc:2412`; `anim_sys.cc:4135`; `anim_data_bmain_utils.cc:77`; DELETED: `mball_tessellate.cc`, `BKE_mball.hh`, `BKE_mball_tessellate.hh`.

blenloader (1 file — KEEP): `versioning_legacy.cc:2382` (KEEP — bmain->metaballs iteration for legacy ID property fix; only versioning pass site).

editors (40+ files): `interface_icons.cc`; `interface_template_id.cc:583,854`; `object_data_transform.cc` (×4); `transform_convert_object_texspace.cc:52` (ELEM w/ CU_LEGACY); `render_opengl.cc:610`; `outliner_select.cc:1289`; `outliner_draw.cc:2485`; `outliner_intern.hh:141` (Scar 9); `outliner_tools.cc:136,287`; `tree_element_id.cc:49`; DELETED: `tree_element_id_metaball.cc/.hh`, `metaball/mball_edit.cc`, `metaball/mball_ops.cc`, `metaball/editmball_undo.cc`, `metaball/mball_intern.hh`, `ED_mball.hh`; `anim_channels_defines.cc` (ACF_DSMBALL + 3 callbacks); `anim_filter.cc` (animdata_filter_ds_metaball); `ED_anim_api.hh` (ANIMTYPE_DSMBALL + FILTER_MBALL_OBJD); `anim_channels_edit.cc` (9 fallthrough sites) + nla/transform fallthrough; `object_add.cc`, `object_bake_api.cc`, `object_edit.cc`, `object_hook.cc`, `object_modes.cc`, `object_modifier.cc`, `object_relations.cc`, `object_transform.cc`, `object_utils.cc`, `screen_ops.cc`, `spacetypes.cc`, `buttons_context.cc`, `info_stats.cc`, `view3d_buttons.cc`, `view3d_iterators.cc`, `view3d_select.cc`, `view3d_snap.cc`, `transform.cc`, `transform_convert.cc`, `transform_convert.hh`; DELETED: `transform_convert_mball.cc`; `transform_gizmo_3d.cc`, `transform_mode.cc`, `transform_orientations.cc`, `transform_snap.cc`, `undo_system_types.cc`, `ed_transverts.cc`.

draw (9 files): `overlay_bounds.hh:188`; `draw_resource.hh:157`; `overlay_instance.cc/.hh`; `overlay_private.hh`; `overlay_shape.cc`; `draw_context.cc`; `draw_handle.hh`; DELETED: `overlay_metaball.hh`.

depsgraph (5 files): `depsgraph_tag.cc:72,618`; `deg_eval_copy_on_write.cc:557,938`; `deg_builder_relations.cc:570,2716`; `deg_builder_nodes.cc:624,1769`; `depsgraph_query_iter.cc:479`.

makesrna (8 files): `rna_ID.cc:53,150,398,485` (×4); `rna_main_api.cc:794`; `rna_main.cc`; `rna_internal.hh:538`; `rna_action.cc:1521`; `rna_space.cc:3954` (FILTER_ID_MB in geometry filter); DELETED: `rna_meta.cc`, `rna_meta_api.cc`.

io (6 files): `abc_hierarchy_iterator.cc:205`; `abstract_hierarchy_iterator.cc:840`; `usd_hierarchy_iterator.cc:61,321`; `usd/hydra/object.cc:37,69,87`; DELETED: `abc_writer_mball.cc`, `usd_writer_metaball.cc`.

windowmanager (2 files): `WM_types.hh:603`; `wm_init_exit.cc:566`.

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (deprecated `#define`), `DNA_meta_types.h` (id_type constexpr removed), `DNA_object_types.h` (3 macros patched; `OB_MBALL=5` kept for .blend compat) | ✓ |
| `blenkernel` | `idtype.cc`, `main.cc`, `BKE_main.hh` (`bmain->metaballs` removed — true fossil), `material.cc`, `object.cc`, `object_dupli.cc`, `lib_remap.cc`, `anim_sys.cc`, `anim_data_bmain_utils.cc`, `context.cc`, `lib_id.cc`, `mesh_convert.cc`, `object_update.cc`; **DELETED**: `mball.cc`, `mball_tessellate.cc`, `BKE_mball.hh`, `BKE_mball_tessellate.hh`; `CMakeLists.txt` updated | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_main_api.cc`, `rna_main.cc`, `rna_internal.hh`, `rna_action.cc`, `rna_space.cc`, `makesrna.cc`; **DELETED**: `rna_meta.cc`, `rna_meta_api.cc` | ✓ |
| `editors/metaball` | **DELETED** entire subsystem: `mball_edit.cc`, `mball_ops.cc`, `editmball_undo.cc`, `mball_intern.hh`, `CMakeLists.txt`; `undo_system_types.cc` updated; **DELETED**: `ED_mball.hh`; `CMakeLists.txt` (editors) updated | ✓ |
| `editors/animation` | `anim_channels_defines.cc` (ACF_DSMBALL + 3 callbacks removed), `anim_filter.cc` (animdata_filter_ds_metaball + ANIMTYPE_DSMBALL case removed), `ED_anim_api.hh` (ANIMTYPE_DSMBALL + FILTER_MBALL_OBJD removed), `anim_channels_edit.cc` (9 ANIMTYPE_DSMBALL fallthrough cases) + NLA/transform fallthrough sites | ✓ |
| `editors/outliner` | `outliner_draw.cc`, `outliner_select.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`; **DELETED**: `tree_element_id_metaball.cc/.hh`; `CMakeLists.txt` updated | ✓ |
| `editors/interface` | `interface_icons.cc`, `interface_template_id.cc` | ✓ |
| `editors/object` | `object_data_transform.cc`, `object_add.cc`, `object_bake_api.cc`, `object_edit.cc`, `object_hook.cc`, `object_modes.cc`, `object_modifier.cc`, `object_relations.cc`, `object_transform.cc`, `object_utils.cc`, `render_opengl.cc`, `screen_ops.cc`; `info_stats.cc`, `view3d_buttons.cc`, `view3d_iterators.cc`, `view3d_select.cc`, `view3d_snap.cc`, `buttons_context.cc` | ✓ |
| `editors/transform` | `transform.cc`, `transform_convert.cc`, `transform_convert.hh`, `transform_gizmo_3d.cc`, `transform_mode.cc`, `transform_orientations.cc`, `transform_snap.cc`; **DELETED**: `transform_convert_mball.cc`; `CMakeLists.txt` updated; `ed_transverts.cc` (`MetaElem *ml` removed); `transform.hh` (comment removed) | ✓ |
| `draw` | `overlay_bounds.hh`, `draw_resource.hh`, `draw_context.cc`, `draw_handle.hh`, `overlay_instance.cc/.hh`, `overlay_private.hh`, `overlay_shader_shared.hh`, `overlay_shape.cc`; **DELETED**: `overlay_metaball.hh` | ✓ |
| `depsgraph` | `depsgraph_tag.cc`, `deg_eval.cc` (`is_metaball_object_operation()` removed), `deg_eval_copy_on_write.cc`, `deg_builder_relations.cc` (basis machinery removed), `deg_builder_nodes.cc`, `depsgraph_query_iter.cc` | ✓ |
| `io` | `abc_hierarchy_iterator.cc`, `abstract_hierarchy_iterator.cc`, `usd_hierarchy_iterator.cc`, `usd/hydra/object.cc`; **DELETED**: `abc_writer_mball.cc/.h`, `usd_writer_metaball.cc/.hh`; both CMakeLists.txt updated | ✓ |
| `windowmanager` | `WM_types.hh`, `wm_keymap_utils.cc`, `wm_init_exit.cc` | ✓ |
| `modifiers` | `MOD_lineart.cc`, `lineart_cpu.cc` (OB_MBALL removed from ELEM checks) | ✓ |
| `blentranslation` | `BLT_translation.hh` (BLT_I18NCONTEXT_ID_METABALL define + ITEM entry removed) | ✓ |
| `python/scripts` | `bl_ui/properties_data_metaball.py` deleted; `bl_ui/__init__.py`, `space_view3d.py` (5 classes deleted + menu refs removed), `space_dopesheet.py`, `space_outliner.py`, `space_userpref.py`, `bl_operators/wm.py`, `modules/_bpy_types.py`, `addons_core/rigify/utils/objects.py` | ✓ |

### ID_TE — Texture ✓ complete

*Session note (2026-05-05): Scar 2 applied — bmain->textures restored as non-indexed listbase (versioning_250/260/280/legacy iterate it). Field-name grep-miss 1: anim_sys.cc EVAL_ANIM_NODETREE_IDS (uses textures.first, not ID_TE). Field-name grep-miss 2: deg_eval_copy_on_write.cc block 3 copy variant — caught in post-chisel scar checks. brush_test.cc fixtures deleted. tree_element_id_texture.cc/.hh deleted.*

**Pre-chisel blast radius audit (76 hits, 45 files):**

Core definition: `DNA_ID_enums.h:135` (enum); `DNA_texture_types.h:350` (id_type constexpr); `DNA_ID.h:655,1177,1197,1258` (shared ELEM macro + FILTER_ID_TE + FILTER_ID_ALL + INDEX_ID_TE); `BKE_idtype.hh:308`; `idtype.cc:145` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:139,992,1073`.

blenkernel (9 files): `texture.cc:183,185,187` (IDTypeInfo); `preview_image.cc:218,283`; `image.cc:2903`; `compositor.cc:280`; `node.cc:5148`; `light.cc:173` (FILTER_ID_TE in deps); `material.cc:249`; `brush.cc:549`; `world.cc:192`; `anim_data_bmain_utils.cc:62` (field-name grep-miss); `BKE_main.hh:368` (textures field); `brush_test.cc:64`.

blenloader (2 files): `versioning_500.cc:4494`; `versioning_450.cc:5891`.

editors (12 files): `buttons_texture.cc:373`; `interface_anim.cc:280`; `interface_icons.cc:1933,2084`; `interface_template_preview.cc:58,67`; `interface_template_id.cc:626,855,1453`; `node_group_operator.cc:772`; `render_opengl.cc:611`; `render_update.cc:359`; `render_preview.cc:412,543,607,1286,1310` (5 sites); `anim_filter.cc:2724`; `anim_channels_defines.cc:323`; `outliner_draw.cc:780,2504`; `outliner_intern.hh:143`; `outliner_tools.cc:140,2890`; `tree_element_id.cc:48`.

depsgraph (4 files): `depsgraph_tag.cc:866`; `deg_builder_relations.cc:553,3032`; `deg_builder_nodes.cc:608,2020`; `deg_eval_copy_on_write.cc:108,153,191,226`. windowmanager (1 file): `wm_operators.cc:3898,3920,4031,4035,4049`. modifiers (1 file): `MOD_nodes.cc:214`.

makesrna (8 files): `rna_ID.cc:61,166,426,500`; `rna_color.cc:352`; `rna_image.cc:291`; `rna_space.cc:2264,3960` (grep-miss at 3960); `rna_texture.cc:177`; `rna_main_api.cc:779`; `rna_main.cc:180,400,405` (grep-miss); `rna_internal.hh:539` (grep-miss).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum removed; deprecated `#define` added), `DNA_texture_types.h` (id_type constexpr removed; `#ifdef __cplusplus` / `DNA_DEFINE_CXX_METHODS` kept per Scar 8), `DNA_ID.h` (shared ELEM macro, FILTER_ID_TE, FILTER_ID_ALL, INDEX_ID_TE) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + both CASE_IDINDEX removed per Scar 4), `BKE_idtype.hh`, `BKE_main.hh` (textures restored as Scar 2 non-indexed listbase — versioning_250/260/280/legacy iterate it), `main.cc` (CASE_ID_INDEX + lb[] removed; which_libbase routing kept per Scar 2), `texture.cc` (IDTypeInfo block removed), `preview_image.cc`, `image.cc`, `compositor.cc`, `node.cc`, `light.cc`, `material.cc`, `brush.cc`, `world.cc` (FILTER_ID_TE removed from dependencies_id_types), `anim_data_bmain_utils.cc` (ANIMDATA_NODETREE_IDS grep-miss), `anim_sys.cc` (EVAL_ANIM_NODETREE_IDS grep-miss), `brush_test.cc` (test fixtures deleted) | ✓ |
| `blenloader` | `versioning_500.cc`, `versioning_450.cc` (ID_TE removed from ELEM checks) | ✓ |
| `makesrna` | `rna_ID.cc` (enum item, filter item, base_type check, case), `rna_color.cc`, `rna_image.cc`, `rna_space.cc` (2 sites), `rna_texture.cc` (rna_Texture_update ID_TE branch), `rna_main_api.cc` (rna_Main_textures_new, RNA_MAIN_ID_TAG_FUNCS_DEF, RNA_def_main_textures), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` | ✓ |
| `editors` | `buttons_texture.cc` (pinid GS check), `interface_anim.cc`, `interface_icons.cc` (2 sites), `interface_template_preview.cc` (ELEM + ID_TE block), `interface_template_id.cc` (3 sites), `node_group_operator.cc`, `render_opengl.cc`, `render_update.cc`, `render_preview.cc` (4 sites), `anim_filter.cc`, `anim_channels_defines.cc`, `outliner_draw.cc` (2 sites), `outliner_intern.hh` (Scar 9 clean), `outliner_tools.cc` (2 sites), `tree_element_id.cc`; `tree_element_id_texture.cc/.hh` deleted; `CMakeLists.txt` updated | ✓ |
| `depsgraph` | `depsgraph_tag.cc`, `deg_builder_relations.cc` (2 sites), `deg_builder_nodes.cc` (2 sites), `deg_eval_copy_on_write.cc` (4 SPECIAL_CASE sites; 3rd block was a missed site fixed in scar-fix commit) | ✓ |
| `depsgraph` (post-chisel fix) | `deg_builder_relations.cc`: 2 direct `add_relation()` blocks using `ComponentKey(&tex->id, GENERIC_DATABLOCK)` removed — PFIELD_TEXTURE effector loop and RigidBody effector loop. `build_texture()` is a no-op so no IDNode exists for `tex->id`; these calls logged "Failed to add relation" errors at graph-build time on any legacy file with PFIELD_TEXTURE. Fix: remove blocks (Scar 12). Commit `c320633b` on branch `claude/chisel-id-cu-legacy` (PR #154 Codex review). | ✓ |
| `windowmanager` | `wm_operators.cc` (5 sites: 2 BLI_assert, PREVIEW_FILTER_TEXTURE enum + item, FILTER_ID_TE from 2 bitmasks) | ✓ |
| `modifiers` | `MOD_nodes.cc` | ✓ |

**Scar 2 applied:** `bmain->textures` kept as non-indexed listbase (not in `BKE_main_lists_get`). `which_libbase(ID_TE)` routing restored. Legacy versioning files (`versioning_250.cc`, `versioning_260.cc`, `versioning_280.cc`, `versioning_legacy.cc`) iterate `bmain->textures` to upgrade old texture data — without the field those file loads crash.

### ID_CU_LEGACY — Legacy Curve ✓ complete

*Session note (2026-05-06): True blast radius ~86 hits / 36 files vs. 74/33 pre-chisel estimate. Scar 2 applied (bmain->curves + which_libbase routing kept; 23+ versioning iterations). Scar 8 applied (DNA_DEFINE_CXX_METHODS kept in Curve #ifdef block; only id_type line removed). Scar 10 applied to BKE_curve_add (live callers: object.cc, Alembic NURBS, OBJ NURBS, mesh_convert.cc, rna_main_api.cc). Two depsgraph OOB guards added to add_id_node() and DEG_graph_id_type_tag() instead of no-op (legacy curves still created by importers). All case ID_CU_LEGACY: sites in editors/draw/blenkernel compile as-is since ID_CU_LEGACY remains a valid #define; those case statements left in place for correct runtime behavior. grep-miss sites: key.cc:173 FILTER_ID_CU_LEGACY in IDType_ID_KE.dependencies_id_types; rna_space.cc:3951 FILTER_ID_CU_LEGACY in asset browser geometry filter.*

**Pre-chisel blast radius audit (74 hits, 33 files):**

Core definition: `DNA_ID_enums.h:133` (enum entry); `DNA_curve_types.h:216` (id_type constexpr); `DNA_object_types.h:736,742,758` (object type check macros, shared with ID_MB); `idtype.cc:143` (INIT_TYPE); `main.cc:992` (which_libbase case); `curve.cc:410` (BKE_libblock_alloc call — Scar 10 site).

blenkernel (6 files): `key.cc:256,1112,1251,1266` (GS checks for shape keys, 4 sites); `material.cc:423,451,480,517,539,838` (material slot handling, 6 sites); `object.cc:1123,1931,1963,2228,4277` (object data dispatch, 5 sites); `mesh_convert.cc:665,688,775` (mesh conversion GS checks); `lib_remap.cc:428,626` (library remapping); `object_update.cc:356` (update dispatch).

editors (11 files): `interface_icons.cc:2053`; `interface_template_id.cc:582,857`; `object_data_transform.cc:389,570,702,797` (4 sites); `object_edit.cc:1764`; `render_opengl.cc:609`; `transform_convert_object_texspace.cc:52` (ELEM with ID_ME/ID_MB); `outliner_select.cc:1288`; `outliner_draw.cc:2473`; `outliner_intern.hh:140`; `outliner_tools.cc:136,287`; `tree_element_id.cc:48`.

draw (2 files): `overlay_bounds.hh:182`; `draw_resource.hh:150`. depsgraph (4 files): `depsgraph_tag.cc:72,344,627`; `deg_eval_copy_on_write.cc:115,161,200,236,560,941` (6 sites); `deg_builder_relations.cc:576,2587,2741`; `deg_builder_nodes.cc:629,1795`. makesrna (4 files): `rna_ID.cc:38,388,498`; `rna_key.cc:67,576,611,631,653,681,694,715` (8 sites); `rna_object.cc:572`; `rna_main_api.cc:845` (RNA_MAIN_ID_TAG_FUNCS_DEF).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h`, `DNA_curve_types.h` (id_type constexpr only; kept #ifdef/__cplusplus/DNA_DEFINE_CXX_METHODS), `DNA_object_types.h` (3 macros), `DNA_ID.h` (FILTER, INDEX, FILTER_ID_ALL) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + both CASE_IDINDEX), `BKE_idtype.hh`, `main.cc` (CASE_ID_INDEX + lb[] only; kept which_libbase case), `curve.cc` (IDTypeInfo removed; BKE_curve_add Scar 10 fixed; BKE_main.hh added), `key.cc` (FILTER_ID_CU_LEGACY from dependencies_id_types) | ✓ |
| `makesrna` | `rna_ID.cc` (enum item + FILTER_ID_CU_LEGACY filter item), `rna_space.cc` (geometry filter), `rna_main_api.cc` (rna_Main_curves_new + RNA_def_main_curves + RNA_MAIN_ID_TAG_FUNCS_DEF), `rna_main.cc` (listbase funcs + table entry), `rna_internal.hh` (declaration) | ✓ |
| `editors` | No compile errors — all case ID_CU_LEGACY: sites compile as-is; kept for importer runtime correctness | ✓ |
| `draw` | No compile errors | ✓ |
| `depsgraph` | `depsgraph.cc` (add_id_node OOB guard), `depsgraph_tag.cc` (DEG_graph_id_type_tag OOB guard) | ✓ |

### ID_CF — CacheFile ✓ (0.4.0)

**Pre-chisel audit (2026-05-06):** 29 literal hits / 76 true files. No Scar 2 — `bmain->cachefiles` removed entirely (true fossil; `versioning_290.cc` creates CacheFile IDs but does not iterate the listbase for upgrade, so no versioning dependency blocks full removal).

**Design decision:** `CacheFile *cache_file` pointers in `MeshSeqCacheModifierData` and `bTransformCacheConstraint` replaced with fields inlined directly into those structs (filepath string, flags, velocity scale, `CacheReader *` runtime pointer). VSE precedent — sequence strips carry filepath directly without a shared ID. Two modifiers pointing at the same `.abc` file each store the path string. `bmain->cachefiles` goes away entirely.

**Session note (2026-05-06):** 8 layers committed on branch `claude/chisel-id-cf`. Key decisions: (1) **No Scar 2** — `bmain->cachefiles` fully removed from `BKE_main.hh` and `which_libbase`; verified that versioning_290.cc only *creates* CacheFile IDs during versioning (does not iterate the listbase post-creation), so the velocity_unit block that iterated `bmain->cachefiles` was removed entirely. (2) **Inline migration** — `MeshSeqCacheModifierData` and `bTransformCacheConstraint` now carry `filepath[1024]`, `cache_type`, `scale`, `is_sequence`, `velocity_name[64]`, `velocity_unit`, `velocity_scale` directly; `CacheReader *` runtime pointer kept inline. (3) **Alembic/USD readers** — all `CacheFile *` parameters replaced with inline filepath+settings in the reader hierarchy; `ABCArchiveCache` holds its own path string. (4) **RNA migration** — `cache_file` PROP_POINTER replaced with `filepath` PROP_STRING/PROP_FILEPATH in `rna_constraint.cc` and `rna_modifier.cc`. (5) **ANIMTYPE_DSCACHEFILE chain** removed: `anim_channels_defines.cc` (ACF_DSCACHEFILE struct+3 callbacks+table entry), all fallthrough cases in `anim_channels_edit.cc`, `anim_deps.cc`, `nla_*.cc`, `transform_convert_action.cc`, `animdata_filter_ds_cachefile()` function + SACTCONT_CACHEFILE dispatch in `anim_filter.cc`. (6) **Files deleted**: `io_cache.cc`, `io_cache.hh`, `interface_template_cache_file.cc`, `rna_cachefile.cc`, `cachefile.cc`, `BKE_cachefile.hh`. (7) **CTX_data_edit_cachefile** removed from `BKE_context.hh` and `context.cc`. (8) **BLT_I18NCONTEXT_ID_CACHEFILE** removed from `BLT_translation.hh`. (9) **versioning_290.cc** velocity_unit block removed (iterated `bmain->cachefiles`). No deferred runtime debt.

**Post-merge CI fixes (2026-05-07 onward):**

> **(Branch `claude/fix-transform-compile-tSXsL`, PRs #158–160+)** Three ID_TE / ID_CU_LEGACY template-instantiation fallout fixes: (1) `node_socket_tooltip.cc` — `build_tooltip_value_data_block<Tex>` template instantiation caused C2039 on `Tex::id_type` (removed in ID_TE chisel). First fix (wrong: deleted branch) caused silent "Value: Unknown" for all texture socket defaults — Codex review caught that `SOCK_TEXTURE` remains registered in `node_socket.cc` with `base_cpp_type = CPPType::get<Tex *>()`. Correct fix: inline handler using `value.type()->is<Tex *>()` with hardcoded `"Texture"` label. (2) `constraint.cc` — C3861 on `BLI_path_extension_check_glob` — missing `#include "BLI_path_utils.hh"` (added during ID_CF inline migration, not caught at merge). (3) `geometry_component_curves.cc` — `BKE_id_new_nomain<Curve>` template instantiation caused C2039 on `Curve::id_type` (removed in ID_CU_LEGACY chisel). Fixed with non-template `BKE_id_new_nomain(ID_CU_LEGACY, nullptr)` + `static_cast<Curve *>`. Also: `render_shading.cc` `TEXTURE_OT_new` operator removed (dead code — called `BKE_id_new<Tex>`, the only remaining template instantiation in that file; `BKE_texture_add` nulled out, declaration removed from `render_intern.hh`, `render_ops.cc` registration removed).

**Post-merge CI fixes (2026-05-07, branch `claude/fix-id-cf-ci`):**

> **(PR #156) `MeshSeqCacheModifierData` DNA alignment** — 5 char fields before the floats (`read_flag`, `is_sequence`, `override_frame`, `type`, `velocity_unit`) violated SDNA's 4-byte alignment requirement. `makesdna` reported Align-4 errors on `frame`, `frame_offset`, `scale`, `velocity_scale` and pointer alignment errors on `*reader` and `*archive_handle`. Fix: reorganized into two 4-char groups — group 1: `read_flag`/`is_sequence`/`override_frame`/`type`; group 2: `velocity_unit`/`forward_axis`/`up_axis`/`_pad_cf[1]` (moving `forward_axis`/`up_axis` from their post-float position). Offset analysis: 2048 + 4 + 4 + 16 + 64 = 2136 bytes before `*reader`; 2136 % 8 = 0 — pointer-aligned. Scar 11-adjacent: invisible to `grep "ID_CF"`.

> **(PR #157) `BLT_I18NCONTEXT_ID_CACHEFILE` borrowed by `NodesModifier`** — Two `NodesModifier` bake_target properties in `rna_modifier.cc` (lines 8027 and 8178) used `BLT_I18NCONTEXT_ID_CACHEFILE` as their `RNA_def_property_translation_context` argument — completely unrelated to CacheFile. The constant was removed from `BLT_translation.hh` in Layer 8, causing C2065 at step 5230/8093. Initial fix: removed the context calls (properties fall back to default). Codex review pointed out this orphaned existing `en_GB.po` translations keyed under `msgctxt "CacheFile"`. Final fix: remapped to `BLT_I18NCONTEXT_ID_NODETREE` — bake targets are a Geometry Nodes Modifier concept; community localizers for node trees will find them under "NodeTree". **Scar 13:** this is a repeatable failure mode — any removed type's context constant may be borrowed by unrelated code across the whole source tree. Mandatory post-chisel sweep added: `grep -rn "BLT_I18NCONTEXT_ID_<TYPE>" source/` + `interface_template_id.cc` `BLT_I18N_MSGID_MULTI_CTXT` list. **Community i18n architectural decision (BLENDED.md §13):** Blended core ships without `.po` catalogs; the i18n infrastructure is a deliberate community-extension hook. When remapping a borrowed context, use the semantically nearest correct msgctxt so community translators group related terms correctly.
>
> **(i18n cleanup, same branch)** `interface_template_id.cc:973` still referenced `BLT_I18NCONTEXT_ID_METABALL` (removed in ID_MB chisel) in the `BLT_I18N_MSGID_MULTI_CTXT("New", ...)` registration block — latent C2065. Entry removed. Also: 12 sites in the codebase used `BLT_I18NCONTEXT_ID_CURVE_LEGACY` with `/* Abusing id_curve :/ */` comments for proportional editing falloff, modifier falloff types, brush curves, shutter curve, and mask feather properties. In Blended's framework these are correct uses of the curve-concept context, not abuse. Apology comments replaced with intent documentation; context values unchanged. `BLT_I18NCONTEXT_ID_CURVE_LEGACY` retained in `BLT_translation.hh` as the semantic home for interpolation/falloff shape terms.

**Post-merge CI fixes (2026-05-08, branch `claude/quality-integrity-standards-ETYzo`):**

> **Build 69 — `UI_UL_cache_file_layers` linker orphan + Transform Cache constraint Python UI fallout.** Manual Windows x64 run on commit `bf6ff71` (post-PR-161 main tip) failed at link step 8092/8093 with LNK2019: unresolved external `UI_UL_cache_file_layers()` referenced from `interface_template_list.cc::uilisttypes_ui()`. Same root cause as Scar 4: the ID_CF chisel deleted `interface_template_cache_file.cc` (which defined the UIList) but left the registration call and its declaration chain behind across four C++ files. Fix: removed the declaration in `interface_intern.hh`, the now-empty `uilisttypes_ui()` body in `interface_template_list.cc` (its sole entry was the orphan call), the declaration in `UI_interface_c.hh`, and the call site in `spacetypes.cc`.
>
> **Same incomplete chisel — Python orphans found mid-sweep.** Linker error was the surface; Python had four dead `template_cache_file*` UILayout method calls and five `con.cache_file` accesses on a property the inline-per-instance design had replaced. Surfaced to the developer before fixing; rebuilt rather than stripped per BLENDED.md §10 / §12.5 (constraint stack is a kept feature). `properties_constraint.py`: `draw_transform_cache` rewritten to use the inlined RNA fields the chisel actually exposed (`con.filepath`, `con.object_path` — velocity/time/layer settings were dropped in the chisel and not restored by RNA, so the corresponding sub-panels are not rebuildable); deleted `draw_transform_cache_velocity` / `_time` / `_layers` / `_subpanel` helpers, the 6 sub-panel classes (`OBJECT_PT`/`BONE_PT × Velocity/Time/Layers`), and their entries in the `classes` registration tuple.
>
> **Dopesheet filter UI — 4 orphan `bpy.data.*` blocks** (initial sweep surfaced 1, full sweep found 4): `space_dopesheet.py` lines 130–141 referenced `bpy.data.particles`, `bpy.data.linestyles`, `bpy.data.textures`, `bpy.data.cache_files` — all four collections unregistered from `rna_main.cc` by their respective chisels. **Initial fix removed all four rows entirely; corrected after Codex review** (see entry below) — `show_particles` and `show_textures` toggles restored ungated since their `ADS_FILTER_NOPART` / `ADS_FILTER_NOTEX` flags are still live in `anim_filter.cc`. `show_linestyles` and `show_cache_files` stay deleted: those RNA properties were actually removed when their filter flags (`ADS_FILTER_NOLINESTYLE`, `ADS_FILTER_NOCACHEFILES`) were stripped in the ID_LS / ID_CF chisels.
>
> **Self-introduced bug, caught mid-edit, stated flatly.** Removing the `draw_transform_cache_subpanel` helper definition initially left its body (`layout = self.layout` + 3 lines) at class scope — would have crashed Python at class-definition time on import. Caught on re-read before commit; fixed in the same edit cycle. Catching one's own bug mid-edit is careful work, not heroism — recorded here as the introduction-and-catch, not as a save. *(Scar 14, items 5 and the historical-framing recursion.)*
>
> **Initial commit had wrong build number; fixed via rebase and force-push before review.** Original commit message said build 62 (the BLENDED.md baseline); actual failing run was build 69 on `bf6ff71`. Branch was unreviewed and freshly pushed (PR opened minutes before), so rebasing the typo out was the obviously-correct move, not a tradeoff to weigh. The model's first reaction was to produce a menu of options for the developer (reset / git notes / leave it) — that menu pattern is what triggered the Scar 14 rewrite to "Common Sense Is Upstream of the Rules." Recorded here both as the corrected history and as the live example the rewritten scar references.

> **Codex review caught a functional regression in the dopesheet edit.** The original sweep removed four `bpy.data.*` filter rows whose `bpy.data.*` collections were unregistered in earlier chisels (`particles`, `linestyles`, `textures`, `cache_files`). Codex flagged that two of those filters — `show_particles` (gated by `ADS_FILTER_NOPART`) and `show_textures` (gated by `ADS_FILTER_NOTEX`) — are still implemented in RNA (`rna_action.cc`) and still honored at channel-collection time (`anim_filter.cc`); deleting their dopesheet rows removed the only user-facing way to toggle filters that still work, which is a regression in scenes with particle systems or texture force-fields. Fix: restore the `show_particles` and `show_textures` rows ungated (no `bpy.data.*` guard, since those collections don't exist anymore — the toggles always show now). The `show_linestyles` and `show_cache_files` rows stay deleted: those RNA properties were genuinely removed when `ADS_FILTER_NOLINESTYLE` and `ADS_FILTER_NOCACHEFILES` were stripped in the ID_LS / ID_CF chisels. The lesson — the pre-chisel `if bpy.data.X:` guard was a UX optimization, not a structural gate; removing the guard is correct, but removing the toggle row alongside it conflated the two.

> **Hashtag-on-build-numbers cleanup, same branch.** CLAUDE.md's PR Description Style rule says "Do not use `#` before CI build numbers" because GitHub auto-links `#N` as a reference to PR or issue N. The previous force-push left several `build #N` references in CLAUDE.md / CHANGELOG.md / BLENDED.md / .github/README.md / the PR body. Replaced with the correct `build N` form. Earlier historical references (`build 49`, `build 62`, `build 45`) standardized at the same time.
>
> **Sweeps run before commit:** `grep -rn "UI_UL_cache_file_layers" source/` → 0; `grep -rn "uilisttypes_ui" source/` → 0; `grep -rn "template_cache_file" scripts/` → 0; `grep -rn "con\.cache_file" scripts/` → 0; `grep -rn "bpy\.data\.{particles,linestyles,textures,cache_files}" scripts/` → 0 live; `python3 -m py_compile` on both edited Python files → OK.

**Pre-chisel blast radius audit (29 literal / 76 true hits):**

makesdna (6 files): `DNA_ID_enums.h:153` (enum entry → deprecated #define); `DNA_cachefile_types.h:69` (id_type constexpr; struct body kept for SDNA read-skip); `DNA_ID.h` (FILTER_ID_CF, FILTER_ID_ALL, INDEX_ID_CF); `DNA_modifier_types.h` (MeshSeqCacheModifierData.cache_file → inline fields); `DNA_constraint_types.h` (bTransformCacheConstraint.cache_file → inline fields); `DNA_action_types.h` (ADS_FILTER_NOCACHEFILES).

blenkernel (9 files): `idtype.cc:163` (INIT_TYPE + CASE_IDINDEX ×2); `main.cc:142,1036,1079` (CASE_ID_INDEX + which_libbase + lb[] — all removed; no Scar 2); `BKE_idtype.hh:326`; `BKE_main.hh` (cachefiles field removed); `cachefile.cc` (deleted); `BKE_cachefile.hh` (deleted); `anim_data_bmain_utils.cc` (field-name miss); `anim_sys.cc` (field-name miss); `constraint.cc`; `path_templates.cc`.

blenloader (1 file): `versioning_290.cc` — velocity_unit loop removed.

editors (20+ files): `io_cache.cc` (deleted); `io_cache.hh` (deleted); `interface_template_cache_file.cc` (deleted); `io_ops.cc`; `interface_icons.cc:2050`; `interface_template_id.cc:883`; `render_opengl.cc:638`; `render_update.cc`; `outliner_intern.hh:163`; `outliner_tools.cc:154`; `tree_element_id.cc:76`; `anim_channels_defines.cc` (ACF_DSCACHEFILE struct+3 callbacks+table entry); `anim_channels_edit.cc`; `anim_deps.cc`; `nla_buttons.cc`; `nla_draw.cc`; `nla_tracks.cc`; `transform_convert_action.cc`; `anim_filter.cc`; `keyframes_keylist.cc`; `ED_anim_api.hh`; `ED_keyframes_keylist.hh`; `UI_interface_c.hh`; `object_constraint.cc`; `space_file/filelist/filelist.cc`.

depsgraph (8 files): `deg_builder_nodes.cc:636`; `deg_builder_nodes.h`; `deg_builder_nodes_view_layer.cc`; `deg_builder_relations.cc:576,3472`; `deg_builder_relations.h`; `deg_builder_relations_view_layer.cc`; `depsgraph_build.cc`; `DEG_depsgraph_build.hh`.

modifiers (1 file): `MOD_meshsequencecache.cc` — CacheFile * replaced with inline struct fields throughout.

io/alembic (~10 files): `alembic_capi.cc`; `abc_reader_object.cc/.h`; `abc_reader_mesh.cc/.h`; `abc_reader_curves.h`; `abc_reader_nurbs.h`; `abc_reader_camera.h`; `abc_reader_points.h`; `abc_reader_transform.h`; `abc_util.h`; `ABC_alembic.h`.

io/usd (~8 files): `usd_capi_import.cc`; `usd_reader_stage.cc/.hh`; `usd_reader_geom.cc/.hh`; `usd_reader_xform.cc`; `usd_reader_prim.hh`; `usd_private.hh`.

makesrna (11 files): `rna_ID.cc:35,119,353,448` (×4); `rna_cachefile.cc` (deleted); `rna_constraint.cc`; `rna_modifier.cc`; `rna_action.cc:1537`; `rna_space.cc:3973`; `rna_main_api.cc:765`; `rna_main.cc`; `rna_internal.hh`; `rna_ui_api.cc`; `makesrna.cc`.

blentranslation (1 file): `BLT_translation.hh` (BLT_I18NCONTEXT_ID_CACHEFILE).

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entry + deprecated #define), `DNA_cachefile_types.h` (id_type constexpr removed; Scar 8), `DNA_ID.h` (FILTER/INDEX macros), `DNA_modifier_types.h` (inline migration), `DNA_constraint_types.h` (inline migration), `DNA_action_types.h` (ADS_FILTER_NOCACHEFILES) | ✓ |
| `blenkernel` | `idtype.cc` (INIT_TYPE + CASE_IDINDEX sweep), `main.cc` (which_libbase case + BKE_main_lists_get entry), `cachefile.cc` (deleted), `BKE_cachefile.hh` (deleted), `BKE_idtype.hh`, `BKE_main.hh`, `anim_sys.cc`, `anim_data_bmain_utils.cc`, `constraint.cc`, `path_templates.cc`, `BKE_context.hh`, `context.cc` (CTX_data_edit_cachefile removed), `BLT_translation.hh` | ✓ |
| `modifiers` | `MOD_meshsequencecache.cc` — all `CacheFile *` access replaced with inline struct fields; `CacheReader *` managed directly | ✓ |
| `io` | `alembic/intern/alembic_capi.cc`, `abc_reader_object.cc`, and full Alembic reader hierarchy; `usd/intern/usd_capi_import.cc`, `usd_reader_stage.cc`, `usd_reader_geom.cc`, `usd_reader_xform.cc`, `usd_reader_prim.hh` — CacheFile pointer replaced with inline filepath+settings | ✓ |
| `editors` | `io_cache.cc` (deleted), `io_cache.hh` (deleted), `interface_template_cache_file.cc` (deleted), `io_ops.cc`, `interface_icons.cc`, `interface_template_id.cc`, `render_opengl.cc`, `render_update.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `anim_channels_defines.cc` (ACF_DSCACHEFILE), `anim_filter.cc`, `keyframes_keylist.cc`, `ED_anim_api.hh`, `ED_keyframes_keylist.hh`, `UI_interface_c.hh`, `object_constraint.cc`, `anim_channels_edit.cc`, `anim_deps.cc`, `nla_buttons.cc`, `nla_draw.cc`, `nla_tracks.cc`, `transform_convert_action.cc` | ✓ |
| `depsgraph` | `deg_builder_nodes.cc`, `deg_builder_nodes.h`, `deg_builder_nodes_view_layer.cc`, `deg_builder_relations.cc`, `deg_builder_relations.h`, `deg_builder_relations_view_layer.cc`, `depsgraph_build.cc`, `DEG_depsgraph_build.hh` | ✓ |
| `makesrna` | `rna_cachefile.cc` (deleted), `makesrna.cc`, `rna_ID.cc`, `rna_main.cc`, `rna_main_api.cc`, `rna_internal.hh`, `rna_constraint.cc`, `rna_modifier.cc`, `rna_scene.cc`, `rna_space.cc`, `rna_action.cc`, `rna_ui_api.cc` | ✓ |
| `blenloader` | `versioning_290.cc` — removed velocity_unit loop iterating `bmain->cachefiles` | ✓ |

---

## 0.3.0 — 2026-04-29

`ID_SCR` and `ID_WM` removed from the ID type system (Bucket 4 completions). Both are now runtime-only window state — not project data, not stored in .blended files. CI green (Windows x64, build 49).

### ID_SCR / ID_WM Removal

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h` (enum entries removed; `ID_SCR_LEGACY`/`ID_WM_LEGACY` `#define` added), `DNA_ID.h` (FILTER/INDEX macros), `DNA_screen_types.h`, `DNA_windowmanager_types.h` (id_type constexpr removed) | ✓ |
| `blenkernel` | `idtype.cc`, `BKE_idtype.hh` (extern/INIT_TYPE removed); `BKE_main.hh` (screens kept as non-indexed runtime listbase); `main.cc` (which_libbase routes ID_SCR_LEGACY/ID_WM_LEGACY; removed from BKE_main_lists_get); `screen.cc` (IDTypeInfo removed, lifecycle made public); `lib_id.cc`, `lib_override.cc`, `lib_query.cc`; `blendfile.cc` (screen swap removed, WM swap via direct std::swap); `grease_pencil_convert_legacy.cc`, `layer.cc`, `sound.cc`, `image.cc` (bmain->screens iteration fixed) | ✓ |
| `blenloader` | `readfile.cc` (skip ID_SCR_LEGACY/ID_SCRN blocks on read); `versioning_270/300/410/440.cc` (dead screen loops deleted — readfile skips these blocks) | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_main_api.cc` (tag functions re-added for runtime lists), `rna_action.cc`, `rna_image.cc`, `rna_movieclip.cc`, `rna_space.cc`, `rna_wm.cc`, `rna_xr.cc` (GS() checks → _LEGACY defines) | ✓ |
| `editors` | `interface.cc`, `interface_handlers.cc`, `interface_icons.cc`, `interface_template_id.cc`, `interface_templates.cc`, `render_opengl.cc`, `outliner_draw.cc`, `outliner_intern.hh`, `outliner_tools.cc`, `tree_element_id.cc`, `ed_util_ops.cc`; runtime loops converted to window iteration: `ed_util.cc`, `render_update.cc`, `render_preview.cc`, `screen_edit.cc`, `screen_ops.cc`, `workspace_layout_edit.cc`, `armature_naming.cc`, `asset_shelf.cc`, `gizmo_library_utils.cc`, `outliner_sync.cc`, `view3d_view.cc` | ✓ |
| `depsgraph` | `deg_builder_nodes.cc`, `deg_builder_relations.cc` | ✓ |
| `python` | `bpy_rna.cc` (GS() check → _LEGACY), `bpy_rna_context.cc` | ✓ |
| `windowmanager` | `wm.cc` (IDTypeInfo removed; wm_add_default uses BKE_libblock_alloc(ID_WM_LEGACY)); `wm_operators.cc` (case → ID_SCR_LEGACY) | ✓ |
| `asset_system` | `asset_library.cc` (screen loop → window iteration) | ✓ |
| `tests` | `blendfile_loading_base_test.cc` (BKE_id_new template removed; uses BKE_libblock_alloc directly) | ✓ |

**Key design decisions:**
- `bmain->screens` and `bmain->wm` kept as non-indexed runtime listbases — same pattern for both. Removing them from Main caused ~200 compile errors (Scar note added to CLAUDE.md).
- `which_libbase(ID_SCR_LEGACY)` and `which_libbase(ID_WM_LEGACY)` still route to their listbases so `BKE_libblock_alloc` works; they are NOT in `BKE_main_lists_get` so the ID iteration system ignores them.
- `screen_add` uses `BKE_libblock_alloc(bmain, ID_SCR_LEGACY, ...)` since `bScreen::id_type` constexpr was removed.

**Deferred runtime debt:** Screens still have `BKE_screen_blend_read_data` defined (not dead, kept for future format work). Runtime behavior of window-based screen iteration vs full-list iteration may expose edge cases in multi-window scenarios.

---

## 0.2.0 — 2026-04-28

`ID_WS` (WorkSpace) fully removed from every compilation unit. First concrete
structural delta from Blender's data model — WorkSpace goes from a first-class
ID type to nothing. Load-bearing for the launcher model (BLENDED.md §11)
becoming structurally true rather than just conceptually right.

### ID_WS Removal

| Layer | Files touched | Status |
|-------|--------------|--------|
| `makesdna` | `DNA_ID_enums.h`, `DNA_ID.h`, `DNA_workspace_types.h` | ✓ |
| `blenkernel` | `workspace.cc` deleted; `BKE_main.hh`, `idtype.cc`, `main.cc`, `lib_id.cc`, `lib_override.cc`, `blendfile.cc` | ✓ |
| `makesrna` | `rna_ID.cc`, `rna_space.cc`, `rna_main.cc`, `rna_main_api.cc`, `rna_internal.hh` | ✓ |
| `editors` | `interface_template_id.cc`, `ed_util_ops.cc`, `interface_icons.cc`, `workspace_edit.cc`, `render_opengl.cc`, `outliner_edit.cc`, `outliner_draw.cc`, `outliner_tools.cc`, `tree_element_id.cc` | ✓ |
| `depsgraph` | `deg_builder_relations.cc`, `deg_builder_nodes.cc` | ✓ |
| `python` | `bpy_rna.cc`, `bpy_library_load.cc` | ✓ |
| `windowmanager` | `wm.cc` | ✓ |

CI green (Windows x64, build 45). `grep -rn "ID_WS" source/` returns zero hits.

**Deferred runtime debt:** workspace cycle, reorder operators, and factory name
translation were left as compile-clean stubs. These won't surface in CI until
the architecture question — where does the workspace list live now that
`bmain->workspaces` is gone? — is answered. Documented in CLAUDE.md Scar 1.

---

## Roadmap

### 0.2.x — Datablock audit: UI-state (ID_WS)

**0.2.0 — ID_WS removed** *(see above)*

---

### 0.3.x — Datablock audit: UI-state (ID_SCR, ID_WM)

**0.3.0 — ID_SCR and ID_WM removed** *(see above)*

`bScreen` and `WindowManager` are Bucket 4 (BLENDED.md §10) — per-user,
per-machine state that currently leaks into `.blend` files. Removal scope was
larger than ID_WS (both are more deeply wired into the window system).

---

### 0.4.x — Datablock audit: fossils (Buckets 5 + 6)

Remove Bucket 5 (upstream deprecations Blender itself marked done) and Bucket 6
(fossils with no active users).

**Bucket 5** — finish what upstream started:
- `ID_CU_LEGACY` — legacy Curve, replaced by `ID_CV`
- `ID_GD_LEGACY` — legacy Grease Pencil, replaced by `ID_GP`

**Bucket 6** — cut:
- `ID_TE` — Blender Internal renderer fossil; residual folds into NodeTree
- `ID_PA` — ParticleSettings; replaced by Geometry Nodes
- `ID_MB` — MetaBall; sculpt/remesh covers it
- `ID_LS` — FreestyleLineStyle; NPR via shader nodes / Grease Pencil
- `ID_SPK` — Speaker; positional audio on scene objects. Audio flows through the timeline.
- `ID_PC` — PaintCurve; niche stroke guide
- `ID_CF` — CacheFile; external Alembic/USD cache reference — boundary concern, not project data

Each fossil follows the same chisel pattern as ID_WS / ID_SCR / ID_WM.
The breakage is the audit.

---

### 0.5.x — Datablock audit: complete (Bucket 3 fold-downs)

Fold-downs from Bucket 3 — property bags pretending to be first-class IDs:

- `ID_BR` → user state + shareable brush packs
- `ID_PAL` → brush property or inline
- `ID_LT` → modifier, not a datablock
- `ID_LP` → merge into `ID_LA` with a type flag
- `ID_MSK` → hang off compositor NodeTree
- `ID_VF` → system font reference; FreeType handles the rest

Open questions also resolved here: `ID_WO` (keep as reusable environment asset or fold
into Scene properties?), `ID_KE` (survey real projects before collapsing into geometry).

**Milestone:** 39 → ~19 ID types. No legitimate scope lost.

---

### 0.6.x — Evaluation model

The 0.5.0 datablock audit declared the ~19-type data model. 0.6.x makes the
evaluation and draw layers honest about it. The depsgraph builders, viewport
draw layer, and editor dispatch still carry the old 39-type topology — case
statements for removed/folded types, OOB scaffolding guards, `→ true` workarounds,
and Scar 19 enum-demotion side effects. 0.6.x closes that seam: not new removals,
but the intentional folding-in of what 0.5.0 already decided, propagated through
the depsgraph and viewport subsystems. Once complete, the evaluation layer is
honest, and 0.7.x additive work (launcher, product identity) begins.

---

### 0.7.x — App lenses (launcher) + product identity

The launcher model from BLENDED.md §11 becomes structurally real:

- Launcher as a single vertical scrollable view (pipeline sections as bold headings,
  mode buttons under each)
- Each mode button opens a filtered view of the same project — the `.blended` file
  is one file; the mode controls what's visible
- No `ID_WS` datablock (removed in 0.2.x) means the launcher *is* the canonical
  workspace system, not a parallel one competing with it

Fast intra-section mode switching. Project state reflected in the launcher.
Global hotkey to return from any workspace.

The launcher becoming real is also when the full product identity is designed.
Logo, app icon, color palette, splash screen, window chrome — Blended as a
distinct product, not a Blender skin. See BLENDED.md §16.

---

### 0.8.x — File format

`.blended` is the project, period. Import/export is an explicit boundary, not a
default workflow.

- Collapse to one `.blended` — drop userpref-as-blend and startup-as-blend
- Format audit (§5 Groups 2–6): cut dead interchange formats, collapse sim caches
  into project data, resolve the external-`.py` / text-datablock split
- Asset library design: library = directory of `.blended` files with a real asset
  primitive inside (or true external linking — TBD per §9 open questions)

---

### 0.9.x — `.blend` import pipeline

Full investigation into reading upstream Blender `.blend` files seamlessly.
Direction: one-way (`.blend` → `.blended`).

Goal: read any `.blend` file with no crashes, no silent truncation, no errors.
Read what Blended can represent; for everything removed or restructured, produce
a **dropped-data manifest** — plain text file and/or in-app notification panel
listing exactly what didn't come through and why. Users get a working project
plus an honest accounting of what they're missing.

The blenloader versioning infrastructure and Scar 2 listbases preserved
throughout 0.2–0.8 are the read pipeline this milestone audits and completes.

---

### 1.0.0 — Foundation complete

All six foundation layers honest. Basic pipeline navigation working. A user can
walk up, pick a section from the launcher, do real creative work, and save a
`.blended` file that travels cleanly to another machine.

Not "feature-complete." Scope is wide; 1.0 is the point where the shape of the
rebuild is true. Post-1.0 work fills in pipeline sections, adds modes, and
follows the community where Blended's scope takes it.

**1.0.0-dev runs two sequential phases to the release tag. Phase 1 gates Phase 2; Phase 2 gates the tag.**

**Phase 1 — Runtime audit and developer-driven triage loop.**
Everything through 0.9.x has been code surgery from the outside in — grep,
compile, fix, push, CI confirms. 1.0.0-dev flips the direction: the developer
runs the actual Blended build hands-on, doing real debugging and prototype
testing inside the application. This is the first time in the project where the
developer is the test subject. Ground zero as of 2026-06-01 except Category D
(BKE_palette_add crash, build 97, fixed PR #214 before the audit formally began).

The audit is checklist-driven. Starting skeletons: Known Runtime Artifacts
(Categories A–D in CLAUDE.md and BLENDED.md §17), all deferred debt accumulated
across 0.2–0.9, plus anything new that surfaces through actual use. Collaboration
mode: developer runs Blended, reports findings; Claude triages and fixes;
developer re-tests. Loop until the checklist is clear. All triaged issues must be
either fixed or explicitly accepted. No silent unknowns at ship.

**Phase 2 — GitHub Pages launch.**
Polished public-facing site for Blended: marketing landing page and tech demo
(screenshots, data model visuals, what was removed and why, what remains).
Multiple tabs. Design quality is a first-class goal — not a default Pages
template. Primary deliverable is a static site. Stretch goal: WASM interactive
demo — Blended's datablock audit (39 → ~19 ID types) reduced the binary
significantly; worth attempting where full Blender hits browser memory limits.
WASM does not block Phase 2 shipping. Previous Emscripten build (deployed
March 2026) was wiped in the rebase; Phase 2 is greenfield. Tech stack TBD.

The release tag ships when both phases clear.

---

### Post-1.0 roadmap

Minor versions (1.1.0+). Order not yet set.

**User workspaces.** Let a user keep their own variant of a mode, such as "my
Rig layout", and bring back the workspace actions that went with ID_WS
(0.2.0). Today a workspace exists only on the window showing it: nothing lists
workspaces, they are never saved, and they are never freed.

1. **Decide where user workspaces live** (BLENDED.md §9 item 10). Workspaces are not
   project data (§10 Bucket 4), so per-user storage (preferences/config) is the
   likely home, not the `.blended` file. This is the open Scar 1 question —
   "where does the workspace list live now that `bmain->workspaces` is gone?"
2. **Give workspaces an owner** that lists and frees them. That closes the
   accepted Category C leak (the startup Launcher workspace; freed at quit since
   PR #262, but still not listed by anything) and gives
   `BKE_workspace_layout_find_global` a real implementation, which makes
   `context.temp_override(screen=...)` work again (Category A).
3. **Re-enable the actions:** Duplicate (a runtime copy — `BKE_workspace_add`,
   then `ED_workspace_layout_duplicate` per layout, plus the tool refs and ID
   properties — not `BKE_id_copy`, which needs `IDTypeInfo`), Delete, Reorder,
   Cycle, and factory name translation (the 0.2.0 stubs). Restore
   `WORKSPACE_OT_duplicate`'s poll and the `TOPBAR_MT_workspace_menu` entries
   disabled in PR #245.

**Blended keymap and theme presets.** Preferences still list the keymap preset
"Blender" (and "Blender 27X") and the themes "Blender Dark" / "Blender Light"
(build 111 report). The names are stored in user preferences: the keyconfig
name (`WM_KEYCONFIG_STR_DEFAULT`, `UserDef::keyconfigstr`) and the preset file
names in `scripts/presets/keyconfig/` and `scripts/presets/interface_theme/`.
Rename them to Blended and add a `versioning_userdef.cc` step that maps the old
names (there is already a `{"blender", "Blender"}` mapping to extend), so
existing preferences keep their keymap and theme.

**Open into the right mode, for every mode.** Since PR #254, File > Open enters
the project instead of leaving the launcher up. `project_target_space`
(`space_blended_launcher.cc`) picks the editor from the content:
- the first Creative section with data;
- the 3D view for any other objects;
- the sequencer for strips;
- the first Post section with data.

Each launcher mode still maps only to a space type (most 3D modes are a plain
View3D), so a sculpt file opens in a 3D view, not in Sculpt mode. For each of
the 28 modes (BLENDED.md §12):
1. define what content identifies it;
2. open the project in that mode's real setup (editor, object mode, tool),
   not just the space type;
3. check it on hardware with a file of each kind.

Remember the last mode a project was in (per user, since files carry no UI),
so reopening a project returns to where the user left it.

**Revive the upstream Python test suite.** CI runs only the build and
`tests/python/blended_smoke_test.py`; the upstream ctest suite in `tests/` is
never run and has drifted:
- Since PR #254 the General factory startup has no objects. Nine tests
  (`bl_blendfile_io`, `bl_animation_fcurves`, `bl_animation_action`,
  `bl_animation_drivers`, `bl_animation_shapekey`, `bl_pyapi_idprop_datablock`,
  `bl_alembic_io_test`, `vertex_group_painting`, the remote-listing generator
  test) index the factory Cube, Camera or Light. Others may rely on it less
  directly.
- Five test files use `bpy.data` collections for removed ID types
  (`workspaces`, `screens`, `metaballs`, `particles`, `textures`, `speakers`).

Goal: a Linux build where `ctest`, or a curated subset registered in
`tests/python/CMakeLists.txt`, passes. Tests create the scene they need (a
small shared helper), and tests that only cover removed types are deleted with
their CMake registration, not skipped. Then decide whether the passing subset
runs in CI.

**Upstream 5.2 LTS fixes (careful cherry-picks, no merge).** Blended forked
from upstream `main` at `03de53b7` (2026-04-23, 5.2 alpha). Upstream has
since shipped 5.2 LTS (5.2.0 on 2026-07-14, 5.2.2 on 2026-09-15). The
release branch has 953 commits from the beta (`4b9b419d`, 2026-06-03) to the
5.2.3 candidate, plus 1,189 on `main` between the fork and the beta.

A first pass (2026-10-17) only sorted them, by whether the patch text applies
to the current tree and whether it touches files Blended changed or deleted.
That says nothing about whether a pick compiles, depends on a 5.2 change
Blended doesn't have, or behaves correctly here, so it is not a candidate
list. Do this only with a way to build and run each batch before the next:
- small batches, each through a Windows build and a hardware check;
- crash fixes in code Blended keeps first;
- `git cherry-pick -x`, so every commit records its upstream SHA.

**Settings folder name.** Since PR #254 the user folder is
`%APPDATA%\Blended\X.X` (macOS `Application Support/Blended`, Linux
`~/.config/blended`). Decide whether it should carry the publisher, as
upstream's `Blender Foundation\Blender` does: `%APPDATA%\CHJ 3 Productions\Blended`.
Changing it later needs the same one-time copy that
`BKE_appdir_user_dir_migrate_from_blender` does now.

---

## 0.1.0

First independent Blended release. Based on Blender 5.2 alpha.

### Branding

- CMake project renamed to `Blended`
- Window titles: `Blended 0.1.0`
- Splash screen: name `Blended`, tagline *"Blender, simplified."*
- About dialog updated to Blended
- Windows file metadata (ProductName, FileDescription, CompanyName) updated
- Linux desktop entry (Name, Comment, StartupWMClass) updated

### Version Identity

- `BLENDED_VERSION_MAJOR`, `BLENDED_VERSION_MINOR`, `BLENDED_VERSION_PATCH` defines
  in `BKE_blender_version.h`, independent of Blender's `BLENDER_VERSION` integer
  (which stays at 502 for `.blend` file format compatibility)
- `BKE_blended_version_string()` — Blended-specific version string, used in window
  titles and splash screen
- CI artifact named `Blended-0.1.0-windows-x64.zip`

### Pre-5.0 Rig Compatibility

- `scripts/startup/blended_rig_compat.py` — restores `action.fcurves` as a Python
  property on `bpy.types.Action`
- `_FCurvesCompat` proxy flattens F-Curves from all channelbags across all
  layers/strips in Blender 5.x's layered action system
- Pre-Blender-5.0 Rigify rigs (including CGCookie Vonnbots rigs) that access
  `action.fcurves` directly work again
- IK/FK bake operators no longer fail silently

### Update Notifications

- `scripts/startup/blended_update_check.py` — background GitHub Releases check
  at startup (non-blocking, 24-hour cache)
- Top-bar notification with version string when an update is available
- One-click download via browser (`BLENDED_OT_open_update_page`)
- `BLENDED_PT_update_prefs` panel in System Preferences → System

### CI

- Windows x64 portable `.zip` builds via GitHub Actions (`build-windows.yml`)
- Manual dispatch (`workflow_dispatch`) for development builds
- Tag push (`v*`) for release builds → artifact + GitHub Release
- `blended_release.cmake` — inherits `blender_release.cmake`, disables GPU kernel
  pre-compilation (CUDA/HIP/OneAPI) and Freestyle for CI runners
- LFS handled explicitly: source via `projects.blender.org/blender/blender.git`,
  libraries via `projects.blender.org/blender/lib-windows_x64.git`

### Documentation

- `BLENDED.md` — full design document: identity (§1–§3), methodology (§4), file
  format principles (§5), pipeline as UX (§11), detailed specs for all eight
  pipeline sections (§12.1–§12.8: Storyboarding, 2D Animation, 3D Animation,
  Game, Design, Finalizing, Compositing, Audio), datablock audit (§10), guardrails (§8)
- `CLAUDE.md` — operational context for Claude sessions
- `UPSTREAM_SYNC.md` — upstream merge workflow and conflict-prone files
- `PHILOSOPHY.md` — project philosophy
- `wtf.md` — who the developer is and how to work with them (later folded into `CLAUDE.md` `## wtf.md` section; moved back out to `wtf.md` in 1.0.0-dev)
