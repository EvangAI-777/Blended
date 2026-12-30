---
paths:
  - "source/**/*.{c,cc,cpp,h,hh}"
  - "tests/**/*.{cc,hh}"
---

# ID types: deregistered types, allocation and Main listbases

Loaded when working on C/C++ sources. Moved verbatim from Scar 10 in PR #253; the story behind it is in `docs/scars.md` (Scars 2, 10, 25, 27).

## Deregistered ID types

These ID codes have no `IDTypeInfo`: `ID_SCR_LEGACY`, `ID_WM_LEGACY`, `ID_WS_LEGACY` (runtime UI), `ID_PA`, `ID_GD_LEGACY`, `ID_LS`, `ID_MB`, `ID_TE`, `ID_CU_LEGACY`, `ID_CF` (0.4.0 removals), `ID_LP`, `ID_PAL`, `ID_LT`, `ID_MSK`, `ID_VF`, `ID_BR` (0.5.0 fold-downs). The authority is `idtype.cc` (`INIT_TYPE`) against `DNA_ID_enums.h`; `tools/check_blended.py` derives the list the same way. Any generic ID API that goes through the type info fails for them: allocation (`BKE_libblock_alloc`, `BKE_id_new`, `BKE_id_new_nomain`), naming (`BKE_id_new_name_validate`, the namemap), copying (`BKE_id_copy`), freeing (`BKE_id_free` / `id_free`, except screens, which `id_free` routes to `id_free_runtime_screen`), relinking and remapping (`IDRemapper::add` asserts). Use a type-specific path instead, as `BKE_curve_new_nomain` / `BKE_curve_free_nomain` do. Since PR #262 naming, copying, freeing and remapping handle the eleven types of the next section on purpose; allocation still doesn't.

**Keep the `Main` listbase (Scar 2).** Removing an ID type removes it from the registration machinery (`IDTypeInfo`, `INIT_TYPE`, the `INDEX_ID_*` enum, `BKE_main_lists_get`), not the `Main` field. `which_libbase` keeps its `case ID_XX:` so runtime code and the allocators below still find the listbase.

## Types that are still in use (Scar 27)

The types stay chiseled out of the registry. What the program still uses of them has to work all the same, in every step. Eleven of them have a `DeregisteredIDType` (`BKE_idtype.hh`): the names, size, copy, free, ID pointer, path and color functions, written next to the type's own code (`curve.cc`, `lattice.cc`, `particle.cc` and so on). `DEREGISTERED_ID_CODES` lists them.

| Code | What it is | How it's made today |
|------|------------|---------------------|
| `ID_CU_LEGACY` | text, curve and surface objects | Add > Text, Curve, Surface; importers |
| `ID_LT` | lattice objects | Add > Lattice |
| `ID_VF` | fonts | text objects, Open Font |
| `ID_PA` | particle settings | the Particle System modifier, fluid |
| `ID_GD_LEGACY` | annotations | the Annotate tool, in the 3D view and in the image, clip, sequence and node editors |
| `ID_MSK` | masks | New Mask |
| `ID_PAL` | palettes | New Palette, sampling colors (nothing can use one yet) |
| `ID_BR`, `ID_LS`, `ID_LP`, `ID_TE` | brushes, line styles, light probes, textures | nothing, only code that can't be reached now |

`ID_SCR_LEGACY`, `ID_WM_LEGACY` and `ID_WS_LEGACY` are the running UI and have code of their own. `ID_MB` and `ID_CF` are gone.

**Check every type for every kind of issue, not piece by piece** (Charles, 2026-12-29). The table is a test: `tests/python/blended_id_types_test.py <blended>` runs every type that can be made through every step, each in a program of its own, and the Windows build runs it too. When something turns up in one cell, look at its whole row and column. A new step gets a `step_…` function there, a new type a branch in `make` and `get`.

| Step | Where |
|------|-------|
| Reach them all | `FOREACH_MAIN_ID_ALL_BEGIN`, `FOREACH_MAIN_LISTBASE_ALL_BEGIN`, `BKE_main_lists_all_get` (`BKE_main.hh`). The loops without `ALL` only reach registered types: right for reading, writing, linking and overrides, wrong for nearly everything else |
| Names in messages, `repr()` and tooltips | `BKE_idtype_idcode_to_name` and `_name_plural` (`idtype.cc`) |
| RNA type | `ID_code_to_RNA_type` (`rna_ID.cc`) |
| Evaluate | `deg_eval_copy_is_needed` (`deg_eval_copy_on_write.cc`): no copy, the original is evaluated in place. So these data-blocks point to original objects: use `DEG_get_evaluated` for them (bevel, taper) |
| Copy | `deregistered_id_copy` (`lib_id.cc`), called by `BKE_id_copy_in_lib` |
| Free | `BKE_libblock_free_datablock` (`lib_id_delete.cc`) |
| Visit ID pointers | `library_foreach_ID_link` (`lib_query.cc`) |
| Remap | `libblock_remap_data` (`lib_remap.cc`); `IDRemapper` counts every deregistered type as "any type" (`lib_id_remapper.cc`) |
| Delete several, purge | `id_delete`, `BKE_id_multi_tagged_delete` (`lib_id_delete.cc`), the unused-ID code in `lib_query.cc` |
| Editors that hold one | `WM_main_remap_editor_id_reference` (`wm_event_system.cc`) goes through every area of every screen, hidden editors too. Screens aren't in `BKE_main_lists_all_get`, so remap and delete reach them only this way: `BKE_libblock_remap_multiple_locked` (`lib_remap.cc`) calls it, `id_delete` as well |
| User counts after undo and loading | `BKE_main_id_refcount_recompute` (`lib_id.cc`), then `kept_ui_refcount_add` (`blendfile.cc`) for what only an editor uses |
| Unique names (all deregistered types) | `unique_name_ensure_unmapped` (`main_namemap.cc`) |
| Undo (all deregistered types) | `read_undo_reuse_noundo_local_ids` (`readfile.cc`) keeps their lists; `kept_ui_move_for_undo` (`blendfile.cc`) keeps the windows and screens |
| File paths | `BKE_bpath_foreach_path_id` (`bpath.cc`) |
| Working color space | `colormanagement.cc` |
| Outliner | `tree_element_id.cc`, `outliner_draw.cc` (icons), the Blender File and Orphan Data views |
| Quit | `BKE_main_clear` drains (`main.cc`) |
| Save | Not handled: `writefile.cc` only writes registered types (`docs/runtime-audit.md`, known gaps) |
| Append, link, paste | `after_liblink_merged_bmain_process` (`readfile.cc`) must not clean up the open file: the drains are only for a file being opened |
| Lists of ID codes | `ELEM(GS(id->name), …)`, `switch` cases, `ID_CHECK_UNDO`: a code that got a `_LEGACY` name has to stay in them, no compile error says so. Compare with the fork point (`docs/upstream-sync.md`) |

## Allocating a deregistered type

**The fix pattern:** Replace `BKE_libblock_alloc(bmain, ID_XX, name, 0)` with manual allocation in the add-new function itself:
```cpp
T *obj = MEM_new<T>("TypeName");
BKE_libblock_runtime_ensure(obj->id);
*(reinterpret_cast<short *>(obj->id.name)) = ID_XX;
obj->id.us = 1;
{
  ListBaseT<ID> *lb = which_libbase(bmain, ID_XX);  /* Scar 2 routing still intact */
  BKE_main_lock(bmain);
  BLI_addtail(lb, obj);
  BLI_strncpy_utf8(obj->id.name + 2, name, sizeof(obj->id.name) - 2);
  BLI_uniquename_cb(
      [&](const StringRef check_name) {
        for (const ID *id_iter = static_cast<const ID *>(lb->first); id_iter;
             id_iter = static_cast<const ID *>(id_iter->next)) {
          if (id_iter != &obj->id && id_iter->lib == obj->id.lib &&
              check_name == (id_iter->name + 2)) {
            return true;
          }
        }
        return false;
      },
      name, '.', obj->id.name + 2, sizeof(obj->id.name) - 2);
  id_sort_by_name(lb, &obj->id, nullptr);
  bmain->is_memfile_undo_written = false;
  BKE_main_unlock(bmain);
}
BKE_lib_libblock_session_uid_ensure(&obj->id);
```
Requires `BKE_lib_id.hh` (for `BKE_libblock_runtime_ensure`, `BKE_lib_libblock_session_uid_ensure`, `id_sort_by_name`), `BKE_main.hh` (for `which_libbase`, `BKE_main_lock/unlock`), `BLI_string_utf8.h` (for `BLI_strncpy_utf8`), and `BLI_string_utils.hh` (for `BLI_uniquename_cb`).

**Why not `BKE_id_new_name_validate`:** This function routes into `BKE_main_namemap_get_unique_name` → `namemap_get_name`, which indexes `maps[BKE_idtype_idcode_to_index(type)]`. For deregistered types, `BKE_idtype_idcode_to_index` returns -1, and `maps[-1]` is `0xFFFFFFFFFFFFFFF8` — reading garbage as a `Map<string>`, crashing in the string slot destructor. **Never call `BKE_id_new_name_validate` for a deregistered type.** (Since PR #262 that call is safe, `BKE_main_namemap_get_unique_name` handles these types; the allocators keep their own pattern.)

**Why `BLI_uniquename_cb` over `BLI_uniquename`:** `BLI_uniquename` has two gaps: (1) it doesn't call `id_sort_by_name` — the listbase is left unsorted; (2) it checks all IDs regardless of `id.lib` — a local "Foo" incorrectly gets renamed "Foo.001" if a linked library also has "Foo". `BKE_id_new_name_validate` scopes to `id.lib`; the lambda above preserves that behavior.

**Cannot restore INIT_TYPE as the fix:** `INDEX_ID_XX` was also removed from the `IDIndex` enum. `MainListsArray` is `std::array<ListBaseT<ID>*, INDEX_ID_MAX - 1>` — `BKE_main_free` dereferences every slot. An unset `lb[INDEX_ID_XX]` nullptr crashes there. Restoring `INDEX_ID_PA` would require also restoring `lb[INDEX_ID_PA]` in `BKE_main_lists_get`, which fully restores the type to the indexed system — undoing the chisel.


**Allocator decision tree:**
- Trivially constructible T (all POD fields, no in-class initializers): `MEM_new_zeroed<T>` (zero-init + no constructor)
- Non-trivial T (any in-class initializer, `DNA_DEFINE_CXX_METHODS`, std:: members): `MEM_new<T>` (runs constructor)
- Never `MEM_callocN` for C++ types with constructors

**Mandatory post-chisel greps (run after removing INIT_TYPE for any type):**

Grep 1 — catch `BKE_libblock_alloc` calls for the deregistered type:
```bash
grep -rn "BKE_libblock_alloc.*ID_XX" source/ --include="*.cc" --include="*.c"
```
Every hit is a potential crash. Each allocation function must be patched to the manual pattern above, or the caller must be removed entirely if the path is truly dead.

Grep 2 — catch `BKE_id_new_name_validate` calls in the same allocators:
```bash
grep -rn "BKE_id_new_name_validate" source/ --include="*.cc" --include="*.c"
```
Every hit in a deregistered-type allocator is a second-generation namemap crash. The Scar 10 template formerly showed `BKE_id_new_name_validate` as the correct fix — it is not. All calls in Scar 10 allocators must be replaced with the `BLI_strncpy_utf8` + `BLI_uniquename_cb` + `id_sort_by_name` pattern above.

**Retroactivity note (Scar 25):** When this rule was first written (2026-05-01, during 0.4.0 work), it was framed as going forward — run it after each future INIT_TYPE removal. It was not run retroactively against all previously deregistered types. `ID_WM_LEGACY` and `ID_SCR_LEGACY` were deregistered in 0.3.0; their `BKE_libblock_alloc` callers (`wm_add_default`, `screen_add`, test helper) shipped crashing in every build from 0.3.0 through 0.9.0. The Phase 1 audit found all three. **When this rule is first added (or re-read for the first time in a new session), run both full sweeps now:**
```bash
grep -rn "BKE_libblock_alloc\b" source/ --include="*.cc" --include="*.c" | grep -v "alloc_notest\|get_alloc_info\|alloc_in_lib" | grep "ID_"
grep -rn "BKE_id_new_name_validate" source/ --include="*.cc" --include="*.c"
```
Cross-reference every `ID_XX` in the first output against the `IDTypeInfo` registry. Any call using a deregistered type is a crash waiting to happen. For the second grep: any hit in a deregistered-type allocator (check against the registry) must be replaced with the correct pattern.

**Automated since 1.0.0-dev:** `tools/check_blended.py` runs the first sweep on every PR. It reads the deregistered types from `idtype.cc` and `DNA_ID_enums.h`, skips comments, and also covers `BKE_libblock_alloc_in_lib`, `BKE_id_new` and `BKE_id_new_nomain`. The grep above misses those three, and that gap hid the render-curve crash (`docs/runtime-audit.md`, "Found by `tools/check_blended.py`"). The `BKE_id_new_name_validate` sweep still has to be run by hand.
