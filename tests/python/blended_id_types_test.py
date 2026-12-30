# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Every deregistered ID type that Blended can still create, against every kind of issue.

These types have no `IDTypeInfo`, so every generic step has to handle them on purpose
(`.claude/rules/id-types.md`). Fixing one step for one type at a time kept missing the others, so
this checks the whole table. Each cell runs in a Blended of its own: a crash fails one cell only.

Usage:
  python3 tests/python/blended_id_types_test.py <blended executable> [--types a,b] [--steps a,b] [--logs dir]

Prints the table, then the end of the log of every cell that failed, and exits with 1 if any did.
A cell passes when its checks pass, the process exits with 0, all its memory was freed, and the
log has no Python error.
"""

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

OBJECT_TYPES = {'text': 'FONT', 'curve': 'CURVE', 'surface': 'SURFACE', 'lattice': 'LATTICE'}
# How each type can be made in the program. Brushes, line styles, light probes and textures have no
# way left (brush assets don't load, Freestyle is off, probes are lights now).
TYPES = [*OBJECT_TYPES, 'font', 'particles', 'annotation', 'annotation_image', 'mask', 'palette']
RNA_NAMES = {
    'text': 'TextCurve', 'curve': 'Curve', 'surface': 'SurfaceCurve', 'lattice': 'Lattice', 'font': 'VectorFont',
    'particles': 'ParticleSettings', 'annotation': 'Annotation', 'annotation_image': 'Annotation', 'mask': 'Mask',
    'palette': 'Palette',
}


# --------------------------------------------------------------------------------------------------
# Inside Blended.
# The palettes the startup file comes with.
STARTUP_PALETTES = set()


def check(condition, message):
    if not condition:
        raise RuntimeError("Check failed: " + message)
    print("ok:", message)


def editor(ui_type):
    window = bpy.context.window_manager.windows[0]
    area = window.screen.areas[0]
    area.ui_type = ui_type
    region = next(region for region in area.regions if region.type == 'WINDOW')
    return {"window": window, "screen": window.screen, "area": area, "region": region}


def font_file():
    for root, _dirs, files in os.walk(bpy.utils.resource_path('LOCAL')):
        for name in sorted(files):
            if name.endswith((".ttf", ".otf", ".woff2")):
                return os.path.join(root, name)
    raise RuntimeError("no font file in the build")


def make(kind):
    ops = bpy.ops
    if kind == 'text':
        ops.object.text_add()
    elif kind == 'curve':
        ops.curve.primitive_bezier_curve_add()
    elif kind == 'surface':
        ops.surface.primitive_nurbs_surface_sphere_add()
    elif kind == 'lattice':
        ops.object.add(type='LATTICE')
    elif kind == 'font':
        ops.object.text_add()
        with bpy.context.temp_override(**editor('PROPERTIES')):
            ops.font.open(filepath=font_file())
        # Without a font button to press, the operator only loads it, and keeps the user it is made with.
        font = next(id_ for id_ in bpy.data.user_map()
                    if isinstance(id_, bpy.types.VectorFont) and id_.filepath != "<builtin>")
        font.user_clear()
        bpy.context.object.data.font = font
    elif kind == 'particles':
        ops.mesh.primitive_plane_add()
        bpy.context.object.modifiers.new("Particles", 'PARTICLE_SYSTEM')
    elif kind == 'annotation':
        with bpy.context.temp_override(**editor('VIEW_3D')):
            ops.gpencil.annotation_add()
    elif kind in {'annotation_image', 'mask'}:
        # Only the editor uses these.
        context = editor('IMAGE_EDITOR')
        space = context["area"].spaces[0]
        space.image = bpy.data.images.new("Test", 8, 8)
        space.image.use_fake_user = True
        space.mode = 'MASK'
        with bpy.context.temp_override(**context):
            if kind == 'mask':
                ops.mask.new()
            else:
                ops.gpencil.annotation_add()
    elif kind == 'palette':
        STARTUP_PALETTES.update(id_.session_uid for id_ in bpy.data.user_map() if isinstance(id_, bpy.types.Palette))
        ops.palette.new()


def get(kind):
    """The data-block, from what uses it. None if nothing does anymore."""
    if kind in OBJECT_TYPES:
        obs = [ob for ob in bpy.data.objects if ob.type == OBJECT_TYPES[kind]]
        return obs[0].data if obs else None
    if kind == 'font':
        obs = [ob for ob in bpy.data.objects if ob.type == 'FONT']
        return obs[0].data.font if obs else None
    if kind == 'particles':
        obs = [ob for ob in bpy.data.objects if ob.particle_systems]
        return obs[0].particle_systems[0].settings if obs else None
    if kind == 'annotation':
        return bpy.context.scene.annotation
    if kind in {'annotation_image', 'mask'}:
        space = bpy.context.window_manager.windows[0].screen.areas[0].spaces[0]
        return space.mask if kind == 'mask' else space.annotation
    # Nothing uses a palette, there is no brush to put it in.
    return next((id_ for id_ in bpy.data.user_map()
                 if isinstance(id_, bpy.types.Palette) and id_.session_uid not in STARTUP_PALETTES), None)


def update():
    bpy.context.view_layer.update()


def undo_steps():
    """Two steps, so that undo goes back to the first one."""
    bpy.ops.ed.undo_push(message="With the data-block")
    bpy.ops.mesh.primitive_cube_add()
    bpy.ops.ed.undo_push(message="With a cube")


def add_material(data):
    if not hasattr(data, "materials"):
        return None
    data.materials.append(bpy.data.materials.new("Only Here"))
    return data.materials[-1]


def step_names(kind, data):
    check(data.bl_rna.identifier == RNA_NAMES[kind], "RNA type " + data.bl_rna.identifier)
    check("null" not in repr(data) and data.name in repr(data), "repr() " + repr(data))
    if data.is_property_readonly("name"):
        # Fonts are named after their file.
        return
    data.name = "Zed"
    check(data.name == "Zed" and data.name_full == "Zed", "rename")


def step_copy(_kind, data):
    first = data.copy()
    second = first.copy()
    check(len({data.name, first.name, second.name}) == 3, "copies have their own names")
    check(type(first) is type(data) and type(second) is type(data), "copies have the type")


def step_properties(_kind, data):
    material = bpy.data.materials.new("Property")
    data["number"] = 5
    data["material"] = material
    copy = data.copy()
    check(copy["number"] == 5 and copy["material"] == material, "custom properties are copied")
    bpy.data.materials.remove(material)
    check(data["material"] is None and copy["material"] is None, "removing a data-block clears it from them")


def step_duplicate(_kind, _data):
    if not bpy.context.object:
        return
    bpy.ops.object.duplicate()
    bpy.ops.object.duplicate()
    update()
    bpy.ops.object.delete()
    update()


def step_undo(kind, data):
    material = add_material(data)
    name, users = data.name, data.users
    undo_steps()
    for step in (bpy.ops.ed.undo, bpy.ops.ed.redo, bpy.ops.ed.undo):
        check(step() == {'FINISHED'}, "undo step")
        update()
        data = get(kind)
        check(data is not None and data.name == name, "still there")
        check(data.users == users, "users {} (were {})".format(data.users, users))
        if material:
            check(bpy.data.materials["Only Here"].users == 1, "its material still has a user")
            check(data.materials[-1] == bpy.data.materials["Only Here"], "it still has its material")


def step_purge(kind, data):
    material = add_material(data)
    extra = data.copy()
    extra_name = extra.name
    extra.use_fake_user = False
    while extra.users:
        extra.user_clear()
    undo_steps()
    bpy.ops.ed.undo()
    bpy.data.orphans_purge(do_recursive=True)
    data = get(kind)
    check(data is not None, "a used one is not purged")
    check(extra_name not in {id_.name for id_ in bpy.data.user_map() if type(id_) is type(data)}, "an unused one is")
    if material:
        check("Only Here" in bpy.data.materials and data.materials[-1] is not None, "its material is not purged")
    update()


def step_user_map(kind, data):
    user_map = bpy.data.user_map()
    check(data in user_map, "in the user map")
    if kind in OBJECT_TYPES or kind == 'particles':
        check(bpy.context.object in user_map[data], "used by its object")
    bpy.data.user_map(subset=[data])


def step_remap(kind, data):
    copy = data.copy()
    data.user_remap(copy)
    if kind != 'palette':
        check(get(kind) == copy, "users point to the other one")
    update()
    bpy.data.batch_remove([data])
    update()
    check(get(kind) == copy, "and still do when the first one is gone")


def step_pointers(kind, data):
    """What the data points to is replaced, then removed: the pointer has to follow, then be empty."""
    pointers = {
        'curve': ('bevel_object', 'taper_object'), 'surface': ('bevel_object', 'taper_object'),
        'text': ('bevel_object', 'follow_curve'), 'particles': ('instance_object', 'instance_collection'),
    }.get(kind, ())
    for name in pointers:
        if name == 'instance_collection':
            first, second = bpy.data.collections.new("first"), bpy.data.collections.new("second")
        else:
            bpy.ops.curve.primitive_bezier_circle_add()
            first = bpy.context.object
            bpy.ops.curve.primitive_bezier_circle_add()
            second = bpy.context.object
        setattr(data, name, first)
        check(getattr(data, name) == first, name + " is set")
        first.user_remap(second)
        update()
        check(getattr(data, name) == second, name + " follows a remap")
        bpy.data.batch_remove([first, second])
        update()
        check(getattr(data, name) is None, name + " is empty when the target is gone")
    if hasattr(data, "materials"):
        material = bpy.data.materials.new("target")
        data.materials.append(material)
        check(data.materials[-1] == material, "material is set")
        bpy.data.batch_remove([material])
        update()
        check(data.materials[-1] is None, "material is empty when it's gone")


def step_editors(kind, data):
    """Every editor that can hold the data has to follow a remap and be empty after a removal, hidden ones as well."""
    holders = [('PROPERTIES', 'pin_id')]
    if kind == 'mask':
        holders += [('IMAGE_EDITOR', 'mask'), ('CLIP_EDITOR', 'mask')]
    elif kind in {'annotation', 'annotation_image'}:
        holders += [('IMAGE_EDITOR', 'annotation'), ('SEQUENCE_EDITOR', 'annotation')]
    area = bpy.context.window_manager.windows[0].screen.areas[0]

    def held():
        spaces = {space.type: space for space in area.spaces}
        return {ui_type + "." + name: getattr(spaces[ui_type], name) for ui_type, name in holders}

    for visible in (*(ui_type for ui_type, _name in holders), 'INFO'):
        first, second = data.copy(), data.copy()
        for ui_type, name in holders:
            area.ui_type = ui_type
            setattr(area.spaces[0], name, first)
        area.ui_type = visible
        check(all(value == first for value in held().values()), "set in all editors, visible: " + visible)
        first.user_remap(second)
        check(all(value == second for value in held().values()), "all of them follow a remap, visible: " + visible)
        bpy.data.batch_remove([first, second])
        check(not any(held().values()), "all of them are empty when it's gone, visible: " + visible)
        update()


def step_remove(kind, data):
    uid = data.session_uid
    bpy.data.batch_remove([data])
    update()
    check(get(kind) is None or get(kind).session_uid != uid, "removed, and nothing points to it")
    undo_steps()
    bpy.ops.ed.undo()


def step_remove_object(_kind, _data):
    if not bpy.context.object:
        return
    bpy.data.batch_remove([bpy.context.object])
    update()
    bpy.data.orphans_purge(do_recursive=True)


def step_origin(_kind, _data):
    if not bpy.context.object:
        return
    for origin in ('GEOMETRY_ORIGIN', 'ORIGIN_GEOMETRY', 'ORIGIN_CURSOR'):
        bpy.ops.object.origin_set(type=origin)
    # Text can only have its scale applied.
    is_text = bpy.context.object.type == 'FONT'
    bpy.context.object.scale = 2.0, 2.0, 2.0
    bpy.ops.object.transform_apply(location=not is_text, rotation=not is_text)
    update()


def step_single_user(_kind, _data):
    ob = bpy.context.object
    if not ob:
        return
    linked = ob.copy()
    bpy.context.collection.objects.link(linked)
    linked.select_set(True)
    check(linked.data == ob.data and ob.data.users == 2, "linked duplicate")
    bpy.ops.object.make_single_user(object=True, obdata=True, material=True)
    check(linked.data != ob.data and ob.data.users == linked.data.users == 1, "made single-user")
    update()
    bpy.ops.object.make_links_data(type='OBDATA')
    check(linked.data == ob.data, "linked again")
    bpy.ops.object.make_local(type='ALL')
    update()


def step_copy_paste(kind, data):
    if not bpy.context.object:
        return
    uid = data.session_uid
    with bpy.context.temp_override(**editor('VIEW_3D')):
        bpy.ops.view3d.copybuffer()
        bpy.ops.view3d.pastebuffer()
    check(get(kind) is not None and get(kind).session_uid == uid, "the copied one keeps its data-block")
    update()


def step_append(kind, data):
    """Appending and linking read into the open file, its own data stays."""
    uid = data.session_uid
    texts = len(bpy.data.texts)
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "library.blended")
        mesh = bpy.data.meshes.new("From Library")
        bpy.data.libraries.write(path, {mesh})
        bpy.data.meshes.remove(mesh)
        for link in (False, True):
            with bpy.data.libraries.load(path, link=link) as (data_from, data_to):
                data_to.meshes = data_from.meshes
            check(data_to.meshes[0] is not None, "read the mesh")
            check(get(kind) is not None and get(kind).session_uid == uid, "the data-block is still there")
            check(data.name in repr(get(kind)), "and can be used")
            update()
    check(len(bpy.data.texts) == texts, "no import manifest for the open file")


def step_paths(kind, data):
    bpy.ops.file.make_paths_absolute()
    bpy.ops.file.find_missing_files(directory=tempfile.gettempdir())
    bpy.ops.file.report_missing_files()
    paths = bpy.data.file_path_map()
    check(data in paths, "in the path map")
    if kind == 'font':
        check(any(os.path.basename(font_file()) in path for path in paths[data]), "the font has its path")


def step_save(_kind, data):
    add_material(data)
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "test.blended")
        check(bpy.ops.wm.save_as_mainfile(filepath=path) == {'FINISHED'}, "saved")
        check(bpy.ops.wm.open_mainfile(filepath=path) == {'FINISHED'}, "opened")
        update()
        bpy.ops.wm.read_homefile(app_template="")


def step_convert(_kind, _data):
    if bpy.context.object:
        bpy.ops.object.convert(target='MESH')
        update()


def step_colors(_kind, _data):
    check(bpy.ops.wm.set_working_color_space(working_space='Linear Rec.2020') == {'FINISHED'}, "new working space")


def step_generic(_kind, data):
    """What Python offers for every data-block. Not all of it is supported, but none of it may crash."""
    for name in ("asset_mark", "asset_clear", "override_create", "animation_data_create", "preview_ensure",
                 "make_local"):
        try:
            print(name, getattr(data, name)())
        except (RuntimeError, TypeError, AttributeError) as ex:
            print(name, "is refused:", ex)
    try:
        data.keyframe_insert("name")
    except (RuntimeError, TypeError) as ex:
        print("keyframe_insert is refused:", ex)
    print(data.library, data.is_library_indirect, data.is_missing, data.session_uid)
    print(data.evaluated_get(bpy.context.evaluated_depsgraph_get()))


STEPS = {name[len("step_"):]: fn for name, fn in list(globals().items()) if name.startswith("step_")}


def run_cell(kind, step):
    make(kind)
    data = get(kind)
    check(data is not None, "made " + kind)
    update()
    STEPS[step](kind, data)
    print("Cell passed")


# --------------------------------------------------------------------------------------------------
# Outside: run every cell.

def run_process(executable, kind, step, logs):
    path = os.path.join(logs, "{}-{}.txt".format(kind, step))
    # The clipboard is a file in the temporary directory, so each cell gets one of its own.
    temp = os.path.join(os.path.abspath(logs), "temp-{}-{}".format(kind, step))
    os.makedirs(temp, exist_ok=True)
    env = {**os.environ, "TMPDIR": temp, "TEMP": temp, "TMP": temp}
    command = [
        executable, "--debug-memory", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", os.path.abspath(__file__), "--", kind, step,
    ]
    with open(path, "w", encoding="utf-8") as fh:
        try:
            code = subprocess.run(command, stdout=fh, stderr=subprocess.STDOUT, timeout=180, env=env).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    shutil.rmtree(temp, ignore_errors=True)
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    if code != 0 and "Traceback" not in text:
        return "CRASH"
    if code != 0 or "Cell passed" not in text or "Traceback" in text:
        return "FAIL"
    if re.search(r"Not freed memory|user decrement error|\(null\)", text):
        return "LEAK" if "Not freed" in text else "FAIL"
    return "ok"


def main():
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("executable")
    parser.add_argument("--types", default=",".join(TYPES))
    parser.add_argument("--steps", default=",".join(STEPS))
    parser.add_argument("--logs", default="")
    args = parser.parse_args()
    types, steps = args.types.split(","), args.steps.split(",")
    logs = args.logs or tempfile.mkdtemp(prefix="blended_id_types_")
    os.makedirs(logs, exist_ok=True)

    cells = [(kind, step) for kind in types for step in steps]
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        results = dict(zip(cells, pool.map(lambda cell: run_process(args.executable, *cell, logs), cells)))

    print(" " * 14 + " ".join("{:<16}".format(kind) for kind in types))
    for step in steps:
        print("{:<14}".format(step) + " ".join("{:<16}".format(results[kind, step]) for kind in types))
    bad = [cell for cell in cells if results[cell] != "ok"]
    for kind, step in bad:
        print("\n=== {} {}: {}".format(kind, step, results[kind, step]))
        with open(os.path.join(logs, "{}-{}.txt".format(kind, step)), encoding="utf-8", errors="replace") as fh:
            print("".join(fh.readlines()[-12:]))
    print("\n{} of {} cells ok, logs in {}".format(len(cells) - len(bad), len(cells), logs))
    sys.exit(1 if bad else 0)


try:
    import bpy
except ImportError:
    bpy = None

if __name__ == "__main__":
    if bpy is None:
        main()
    else:
        run_cell(*sys.argv[-2:])
