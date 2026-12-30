# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

# Work in progress for the import PR: goes into blended_import_test.py. See docs/runtime-audit.md.

import sys, bpy
path, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=path)
def look(tag):
    s = bpy.context.scene
    bpy.context.evaluated_depsgraph_get(); s.frame_set(2); bpy.context.view_layer.update()
    for t in bpy.data.texts:
        if t.name.startswith("Blended Import"): print("RESULT", tag, t.name, "|", t.as_string().replace("\n", " / "))
    print("RESULT", tag, "objects", " ".join(f"{o.name}:{o.type}{'' if o.data or o.type=='EMPTY' else '!'}" for o in bpy.data.objects))
look("open")
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.wm.open_mainfile(filepath=out)
look("again")
