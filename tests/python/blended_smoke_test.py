# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Headless smoke test for a packaged Blended build, run by the Windows CI workflow.

A green compile has shipped builds that crashed at startup (docs/runtime-audit.md, Category D).
This script checks the runtime paths those crashes broke:

- startup completes and the startup scripts (`bl_ui`, `bl_operators`) import;
- Python operators register (the navigate gizmo needs `WM_OT_context_toggle`);
- the window manager refines to `WindowManager` in RNA (keymaps depend on it);
- a legacy `.blend` with UI data opens (File > Open with the kept window manager);
- the file saves as `.blended` with the `BLENDED` magic and opens again;
- the launcher keymap survives the Python keyconfig (build 110), Cycles loads, File > New gives
  an empty project and rendering it reports the missing camera (build 111);
- a project with a camera renders and writes an image, and the program then quits with exit code 0
  (build 113);
- text, lattice, curve and surface objects can be added, duplicated, edited, renamed and deleted, and undo
  and redo work (all of these crashed before PR #262). The workflow also checks the log for memory
  that is not freed at quit;
- a lattice modifier and the modifiers after it are still there after saving, and after undo (gone until
  PR #265);
- an SVG file imports as curves and Rigify makes a rig with a spline (both used `bpy.data.curves`,
  which Blended does not have);
- in CI (`BLENDED_SMOKE_CI=1`): the first-run copy from a seeded Blender folder, and a saved
  preference that `blended_prefs_check.py` reads back in a second run (build 111).

Usage:
  Blended.exe --background --factory-startup --python-exit-code 1 \\
      --python tests/python/blended_smoke_test.py -- <legacy.blend> <output-dir>

Any failed check raises, which `--python-exit-code 1` turns into exit code 1.
A crash exits with a non-zero code on its own.
"""

import os
import sys

import bpy


def check(condition, message):
    if not condition:
        raise RuntimeError("Smoke test failed: " + message)
    print("ok:", message)


def object_names():
    return sorted(ob.name for ob in bpy.data.objects)


def check_undo():
    before = object_names()
    bpy.ops.ed.undo_push(message="Smoke start")
    bpy.ops.mesh.primitive_cube_add()
    after = object_names()
    check(len(after) == len(before) + 1, "added a cube")
    bpy.ops.ed.undo_push(message="Smoke cube")
    check(bpy.ops.ed.undo() == {'FINISHED'} and object_names() == before, "undo removes the cube")
    check(bpy.ops.ed.redo() == {'FINISHED'} and object_names() == after, "redo brings it back")
    check(bpy.ops.ed.undo() == {'FINISHED'} and object_names() == before, "undo again")


def check_legacy_object(label, add, object_type):
    # The data of these objects has a deregistered ID type.
    before = object_names()
    bpy.ops.ed.undo_push(message="Smoke start")
    name = "Smoke Data " + label  # texts, curves and surfaces share one list of names
    check(add() == {'FINISHED'}, "added a " + label)
    bpy.context.view_layer.update()
    ob = bpy.context.object
    check(ob.type == object_type and ob.data is not None, label + " has its data")

    check(bpy.ops.object.editmode_toggle() == {'FINISHED'}, label + ": edit mode")
    check(bpy.ops.object.editmode_toggle() == {'FINISHED'}, label + ": back to object mode")

    check(bpy.ops.object.duplicate() == {'FINISHED'}, "duplicated the " + label)
    copy = bpy.context.object
    check(copy != ob and copy.data != ob.data, label + ": the copy has its own data")
    copy.data.name = name
    ob.data.name = name
    check(copy.data.name == name and ob.data.name == name + ".001", label + ": unique names")
    bpy.context.view_layer.update()
    check(bpy.ops.object.delete() == {'FINISHED'}, "deleted the copy")

    after = object_names()
    bpy.ops.ed.undo_push(message="Smoke " + label)
    check(bpy.ops.ed.undo() == {'FINISHED'} and object_names() == before, "undo removes the " + label)
    check(bpy.ops.ed.redo() == {'FINISHED'} and object_names() == after, "redo brings the " + label + " back")
    bpy.context.view_layer.update()
    check(all(o.data is not None for o in bpy.data.objects if o.type == object_type), label + " still has its data")


def check_lattice_modifier(output_dir):
    """The lattice lives in the modifier. Until PR #265 it was gone after saving, with every modifier after it."""
    bpy.ops.wm.read_homefile(app_template="")
    bpy.ops.mesh.primitive_cube_add()
    cube = bpy.context.object
    for kind in ('SUBSURF', 'LATTICE', 'BEVEL'):
        cube.modifiers.new(kind, kind)
    path = os.path.join(output_dir, "smoke_lattice.blended")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    cube = bpy.data.objects["Cube"]
    bpy.context.evaluated_depsgraph_get()
    kinds = [modifier.type for modifier in cube.modifiers]
    check(kinds == ['SUBSURF', 'LATTICE', 'BEVEL'], "a lattice modifier and the ones after it are saved (got {})".format(kinds))
    bpy.ops.ed.undo_push(message="Before")
    cube.modifiers.remove(cube.modifiers["SUBSURF"])
    bpy.ops.ed.undo_push(message="After")
    bpy.ops.ed.undo()
    kinds = [modifier.type for modifier in bpy.data.objects["Cube"].modifiers]
    check(kinds == ['SUBSURF', 'LATTICE', 'BEVEL'], "undo keeps them, too (got {})".format(kinds))


def check_fluid_flow_settings():
    """They lost their place in the interface for a while, along with the textures (PR #265)."""
    from types import SimpleNamespace

    class Layout:
        """Takes everything that a panel draws, and remembers the settings."""

        def __init__(self):
            self.drawn = set()

        def prop(self, _data, name, **_options):
            self.drawn.add(name)

        def __getattr__(self, _name):
            return lambda *_arguments, **_options: self

    bpy.ops.object.effector_add(type='FLUID')
    layout = Layout()
    bpy.types.PHYSICS_PT_field_settings.draw(SimpleNamespace(layout=layout), bpy.context)
    missing = {"strength", "flow", "source_object", "use_smoke_density"} - layout.drawn
    check(not missing, "a fluid flow field has all its settings (missing {})".format(sorted(missing)))


def check_curve_with_bevel_object():
    bpy.ops.curve.primitive_bezier_circle_add()
    bevel = bpy.context.object
    bpy.ops.curve.primitive_bezier_curve_add()
    ob = bpy.context.object
    material = bpy.data.materials.new("Smoke Material")
    ob.data.materials.append(material)
    ob.data.bevel_mode = 'OBJECT'
    ob.data.bevel_object = bevel
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ob_eval = ob.evaluated_get(depsgraph)
    check(len(ob_eval.to_mesh().vertices) > 0, "curve with a bevel object makes a mesh")
    ob_eval.to_mesh_clear()
    bpy.data.materials.remove(material)
    bpy.data.objects.remove(bevel)
    check(ob.data.bevel_object is None, "removing the bevel object clears it from the curve")
    check(ob.data.materials[0] is None, "removing the material clears it from the curve")
    bpy.context.view_layer.update()


def check_svg_import(output_dir):
    path = os.path.join(output_dir, "smoke.svg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
                 '<rect x="10" y="10" width="50" height="30" fill="#ff0000"/>'
                 '<circle cx="60" cy="60" r="20"/><path d="M10 80 L 50 80 L 70 90 Z"/></svg>')
    active = bpy.context.object
    before = object_names()
    check(bpy.ops.import_curve.svg(filepath=path) == {'FINISHED'}, "imported an SVG file")
    made = [ob for ob in bpy.data.objects if ob.name not in before]
    check([(ob.type, len(ob.data.splines)) for ob in made] == [('CURVE', 1)] * 3, "SVG: three shapes, one spline each")
    check(all(ob.dimensions.x > 0.0 and ob.dimensions.y > 0.0 for ob in made), "SVG: the shapes have a size")
    check(bpy.context.object == active, "SVG: the active object stays")


def check_rigify_spline():
    import addon_utils
    check(addon_utils.enable("rigify", default_set=True) is not None, "Rigify add-on is loaded")
    bpy.ops.object.armature_add()
    armature = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT')
    bones = armature.data.edit_bones
    parent = bones[0]
    for i in range(3):
        bone = bones.new("Tentacle")
        bone.head, bone.tail = parent.tail, (0.0, 0.0, 2.0 + i)
        bone.parent, bone.use_connect = parent, True
        parent = bone
    bpy.ops.object.mode_set(mode='OBJECT')
    collection = armature.data.collections_all[0]
    collection.rigify_ui_row = 1
    for bone in armature.data.bones:
        collection.assign(bone)
    bpy.ops.object.mode_set(mode='POSE')
    armature.pose.bones[0].rigify_type = "limbs.spline_tentacle"
    check(bpy.ops.pose.rigify_generate() == {'FINISHED'}, "Rigify generated a rig")
    check(any(ob.type == 'CURVE' and ob.name.startswith("RIG-") for ob in bpy.data.objects), "the rig has its spline")
    bpy.ops.object.mode_set(mode='OBJECT')


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) != 2:
        raise RuntimeError("expected arguments: <legacy.blend> <output-dir>")
    legacy_blend, output_dir = argv

    check("bl_ui" in sys.modules, "startup module bl_ui imported")
    check("bl_operators" in sys.modules, "startup module bl_operators imported")
    # Raises if the operator type is not registered.
    bpy.ops.wm.context_toggle.get_rna_type()
    check(True, "Python operator WM_OT_context_toggle registered")

    wm = bpy.context.window_manager
    check(wm is not None, "window manager exists")
    check(wm.bl_rna.identifier == "WindowManager", "window manager refines to WindowManager in RNA")
    check(hasattr(wm, "keyconfigs"), "window manager exposes keyconfigs")
    # Blended keeps its own user and cache folders, apart from Blender's (build 111 finding 5).
    user_dir = os.path.normpath(bpy.utils.resource_path('USER'))
    check(os.path.basename(os.path.dirname(user_dir)).lower() == "blended",
          "user folder is Blended's: " + user_dir)
    check("blender foundation" not in user_dir.lower(), "user folder is not under Blender Foundation")
    check("blended" in os.path.normpath(bpy.app.cachedir).lower(), "cache folder is Blended's: " + bpy.app.cachedir)
    # The General startup is an empty project: nothing behind the launcher (build 111).
    check(len(bpy.data.objects) == 0, "factory startup has no objects (got {})".format(len(bpy.data.objects)))

    # Background mode skips the Python keyconfig; load it the way a windowed start does. Its
    # refill wiped the launcher items added in C until they moved into blender_default.py (build 110).
    bpy.utils.keyconfig_init()
    launcher_km = wm.keyconfigs.default.keymaps.get("Blended Launcher")
    check(launcher_km is not None and len(launcher_km.keymap_items) > 0,
          "launcher keymap has items after the Python keyconfig")

    import addon_utils
    check(addon_utils.check("cycles")[1], "Cycles add-on is loaded")

    if os.environ.get("BLENDED_SMOKE_CI") == "1":
        # The workflow seeds the Blender user folder before the first run.
        bookmarks = os.path.join(user_dir, "config", "bookmarks.txt")
        check(os.path.isfile(bookmarks), "first run copied bookmarks from the Blender folder")
        with open(bookmarks, encoding="utf-8", errors="replace") as fh:
            check("blended-smoke-marker" in fh.read(), "copied bookmarks are the seeded ones")
        # Read back by blended_prefs_check.py in a second process.
        bpy.context.preferences.view.ui_scale = 1.25
        check(bpy.ops.wm.save_userpref() == {'FINISHED'}, "saved preferences")

    # blended_rig_compat adds Action.fcurves; unregistering it raised TypeError at quit (build 111).
    rig_compat = sys.modules.get("blended_rig_compat")
    check(rig_compat is not None, "startup module blended_rig_compat imported")
    check(hasattr(bpy.types.Action, "fcurves"), "rig compat adds Action.fcurves")
    rig_compat.unregister()
    check(not hasattr(bpy.types.Action, "fcurves"), "rig compat removes Action.fcurves")
    rig_compat.register()
    check(hasattr(bpy.types.Action, "fcurves"), "rig compat re-adds Action.fcurves")

    check(os.path.isfile(legacy_blend), "legacy .blend exists: " + legacy_blend)
    result = bpy.ops.wm.open_mainfile(filepath=legacy_blend)
    check(result == {'FINISHED'}, "opened legacy .blend")
    check(len(bpy.data.scenes) > 0, "legacy .blend has a scene")
    scene_names = sorted(scene.name for scene in bpy.data.scenes)

    os.makedirs(output_dir, exist_ok=True)
    blended_path = os.path.join(output_dir, "smoke_test.blended")
    result = bpy.ops.wm.save_as_mainfile(filepath=blended_path, compress=False)
    check(result == {'FINISHED'}, "saved .blended")
    with open(blended_path, "rb") as fh:
        magic = fh.read(7)
    check(magic == b"BLENDED", "saved file starts with BLENDED magic (got {!r})".format(magic))

    result = bpy.ops.wm.open_mainfile(filepath=blended_path)
    check(result == {'FINISHED'}, "reopened .blended")
    check(sorted(scene.name for scene in bpy.data.scenes) == scene_names, "scenes survive the round trip")

    check_undo()
    check_legacy_object("text", bpy.ops.object.text_add, 'FONT')
    check_legacy_object("lattice", lambda: bpy.ops.object.add(type='LATTICE'), 'LATTICE')
    check_legacy_object("curve", bpy.ops.curve.primitive_bezier_curve_add, 'CURVE')
    check_legacy_object("surface", bpy.ops.surface.primitive_nurbs_surface_surface_add, 'SURFACE')
    check_curve_with_bevel_object()
    check_lattice_modifier(output_dir)
    check_fluid_flow_settings()
    check_svg_import(output_dir)
    check_rigify_spline()

    # File > New > General passes an empty template name.
    check(bpy.ops.wm.read_homefile(app_template="") == {'FINISHED'}, "File > New > General")
    check(len(bpy.data.objects) == 0, "new General project has no objects (got {})".format(len(bpy.data.objects)))
    try:
        bpy.ops.render.render()
        rendered = True
    except RuntimeError as ex:
        rendered = False
        check("camera" in str(ex).lower(), "render of the empty project reports no camera: " + str(ex).strip())
    check(not rendered, "render of the empty project does not run")

    # The cancelled render leaves `G.is_break` set, and background mode then quits with exit code 1
    # (`creator.cc`), which failed build 113 after every check had passed. The next render clears
    # it, so finish with one that works: a tiny Cycles render with a camera.
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Smoke Camera", bpy.data.cameras.new("Smoke Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 16
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    render_path = os.path.join(output_dir, "smoke_render.png")
    scene.render.filepath = render_path
    check(bpy.ops.render.render(write_still=True) == {'FINISHED'}, "rendered a project with a camera")
    check(os.path.isfile(render_path) and os.path.getsize(render_path) > 0, "render wrote an image")

    print("Blended smoke test passed")


main()
