# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Runs Blended and a real Blender next to each other and lists what is different.

Both get the same questions (operators, types and their properties, lists in `bpy.data`, shortcuts) and the
same work (add every kind of object and modifier, save, open again). For `docs/upstream-sync.md`: what a new
Blender would bring, and what Blended does differently, before anything is merged.

Usage, with a Blender from https://download.blender.org/release/:
  python3 tools/compare_with_blender.py path/to/blender path/to/blended [--full]

Without `--full`, only the first names of long lists are shown.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

PROBE = r'''
import json, sys
import bpy
import addon_utils

out = {}


def attempt(function):
    try:
        return function()
    except Exception as ex:
        return "error: " + str(ex).strip().splitlines()[-1][:160]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def shape(ob):
    if not hasattr(ob, "evaluated_get"):
        return None
    bpy.context.view_layer.update()
    ob_eval = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ob_eval.to_mesh()
    if mesh is None:
        return None
    result = [len(mesh.vertices), len(mesh.polygons),
              [round(sum(v.co[i] for v in mesh.vertices) / max(1, len(mesh.vertices)), 3) + 0.0 for i in range(3)]]
    ob_eval.to_mesh_clear()
    return result


# What there is
out["operators"] = {
    module + "." + name: sorted(p.identifier for p in getattr(getattr(bpy.ops, module), name).get_rna_type().properties)
    for module in dir(bpy.ops) for name in dir(getattr(bpy.ops, module))}
types = {}
for name in dir(bpy.types):
    rna = getattr(getattr(bpy.types, name), "bl_rna", None)
    if rna is not None:
        types[name] = sorted(p.identifier for p in rna.properties)
out["types"] = types
out["bpy.data lists"] = {p.identifier: [] for p in bpy.data.bl_rna.properties if p.type == 'COLLECTION'}
out["add-ons"] = {module.__name__: [] for module in addon_utils.modules()}
out["shortcuts"] = {
    keymap.name + ": " + item.idname + " " + item.to_string(): []
    for keymap in bpy.context.window_manager.keyconfigs.default.keymaps for item in keymap.keymap_items
} if bpy.context.window_manager else {}

# What they do
work = {}
for item in bpy.types.Object.bl_rna.properties["type"].enum_items:
    kind = item.identifier

    def add():
        reset()
        bpy.ops.object.add(type=kind)
        ob = bpy.context.view_layer.objects.active
        before = [ob.type, ob.data is not None]
        path = sys.argv[-1] + "." + kind
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        ob = bpy.data.objects[0]
        return {"added": before, "after save and open": [ob.type, ob.data is not None]}
    work["object " + kind] = attempt(add)
for item in bpy.types.Modifier.bl_rna.properties["type"].enum_items:
    kind = item.identifier

    def modify():
        reset()
        bpy.ops.mesh.primitive_monkey_add()
        ob = bpy.context.view_layer.objects.active
        if ob.modifiers.new("Modifier", kind) is None:
            return "not for meshes"
        return shape(ob)
    work["modifier " + kind] = attempt(modify)
for name in dir(bpy.ops.mesh):
    if name.startswith("primitive_") and name.endswith("_add"):
        def primitive():
            reset()
            getattr(bpy.ops.mesh, name)()
            return shape(bpy.context.view_layer.objects.active)
        work["mesh." + name] = attempt(primitive)
out["work"] = work
out["version"] = bpy.app.version_string

with open(sys.argv[-1], "w", encoding="utf-8") as fh:
    json.dump(out, fh)
'''


def ask(executable, folder):
    os.makedirs(folder)
    script, answer = os.path.join(folder, "probe.py"), os.path.join(folder, "answer.json")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(PROBE)
    env = dict(os.environ, HOME=folder, APPDATA=folder, LOCALAPPDATA=folder)
    result = subprocess.run(
        [executable, "--background", "--factory-startup", "--python-exit-code", "1", "--python", script, "--", answer],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    if result.returncode or not os.path.isfile(answer):
        sys.exit("{} stopped with exit code {}:\n{}".format(executable, result.returncode, result.stdout[-3000:]))
    with open(answer, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blender")
    parser.add_argument("blended")
    parser.add_argument("--full", action="store_true", help="show every name")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as folder:
        blender = ask(args.blender, os.path.join(folder, "blender"))
        blended = ask(args.blended, os.path.join(folder, "blended"))

    def show(title, names):
        names = sorted(names)
        if names:
            shown = names if args.full else names[:12]
            more = "" if len(shown) == len(names) else " and {} more".format(len(names) - len(shown))
            print("  {} ({}): {}{}".format(title, len(names), ", ".join(shown), more))

    print("Blender {}, Blended (on Blender {})".format(blender["version"], blended["version"]))
    for part in ("bpy.data lists", "types", "operators", "add-ons", "shortcuts"):
        old, new = blender[part], blended[part]
        print("{}: {} in Blender, {} in Blended".format(part, len(old), len(new)))
        show("only in Blender", old.keys() - new.keys())
        show("only in Blended", new.keys() - old.keys())
        show("properties only in Blender", (
            name + "." + prop for name in old.keys() & new.keys() for prop in set(old[name]) - set(new[name])))
        show("properties only in Blended", (
            name + "." + prop for name in old.keys() & new.keys() for prop in set(new[name]) - set(old[name])))
    old, new = blender["work"], blended["work"]
    same = [name for name in old if new.get(name) == old[name]]
    print("work: {} of {} the same".format(len(same), len(old.keys() | new.keys())))
    for name in sorted(old.keys() | new.keys()):
        if name not in same:
            print("  {}\n    Blender: {}\n    Blended: {}".format(name, old.get(name, "-"), new.get(name, "-")))


if __name__ == "__main__":
    main()
