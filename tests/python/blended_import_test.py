# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Opens files from a real Blender in Blended, and checks that nothing crashes, leaks or disappears silently.

A real Blender writes the files; Blended opens each one in a run of its own, so a crash stops only that row.
A row is ok when:
- the file opens, saves and opens again, with exit code 0 and no memory left
- every data-block that Blended has no collection for is named in the text "Blended Import Manifest", and so is every
  object that became an Empty (`BLENDED.md`: "no crashes, no leaks, no silent truncation")
- no node is unknown that Blender knew
- a mesh with a lattice has its points where Blender has them, before and after saving

Each file is tried a second time as an older one (marked as version 5.2.22, before Blended's own conversions).
With a second, older Blender the files get written by that one too. What's still a known gap is in
`docs/runtime-audit.md`.

Usage, with a Blender from https://download.blender.org/release/:
  python3 tests/python/blended_import_test.py path/to/blender path/to/blended [path/to/older/blender] [--logs <folder>]

It runs on Linux and on Windows. `.github/workflows/test-windows-build.yml` runs it on every successful Windows build. With
`--logs`, everything Blended wrote for a row with a problem is kept in that folder.
"""

import argparse
import concurrent.futures
import os
import subprocess
import sys
import tempfile

SHARED = r'''
import json
import os
import sys

import bpy


def points():
    """The points of every mesh, as they are after the modifiers."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            evaluated = ob.evaluated_get(depsgraph)
            result[ob.name] = [round(c, 5) for v in evaluated.to_mesh().vertices for c in ob.matrix_world @ v.co]
            evaluated.to_mesh_clear()
    return result


def covered(path):
    """How much of the picture the compositor's mask covers. Nothing else is in the picture."""
    scene = bpy.context.scene
    tree = getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)
    if not tree or not any(node.bl_idname == 'CompositorNodeMask' for node in tree.nodes) or not scene.camera:
        return None
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    picture = bpy.data.images.load(path)
    pixels = picture.pixels[:]
    bpy.data.images.remove(picture)
    return round(sum(pixels[0::4]) / len(pixels[0::4]), 3)


def undefined():
    trees = list(bpy.data.node_groups) + [m.node_tree for m in bpy.data.materials if m.node_tree]
    return sorted(node.name for tree in trees for node in tree.nodes if node.bl_idname == "NodeUndefined")
'''

WRITE = SHARED + r'''
folder = sys.argv[-1]
data = bpy.data
FIVE = bpy.app.version >= (5, 0, 0)


def case(name, make, five=False):
    if five and not FIVE:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    make(bpy.context.object)
    path = folder + "/" + name + ".blend"
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    # What was saved, and not what was made: Blender leaves out what nobody uses.
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    blocks = {}
    for prop in data.bl_rna.properties:
        if prop.type == 'COLLECTION':
            blocks[prop.identifier] = [block.name for block in getattr(data, prop.identifier)]
    with open(folder + "/" + name + ".json", "w", encoding="utf-8") as fh:
        json.dump({"blocks": blocks, "points": points(), "covered": covered(folder + "/mask.png"), "types": {ob.name: ob.type for ob in data.objects}}, fh)


def add(kind):
    bpy.ops.object.add(type=kind)
    return bpy.context.object


def modifier(ob, kind, **options):
    result = ob.modifiers.new(kind, kind)
    for key, value in options.items():
        setattr(result, key, value)
    return result


def constraint(ob, kind, **options):
    result = ob.constraints.new(kind)
    for key, value in options.items():
        setattr(result, key, value)
    return result


def curve():
    bpy.ops.curve.primitive_bezier_curve_add()
    return bpy.context.object


def texture():
    return data.textures.new("Bumps", 'CLOUDS')


def unused(collection, **options):
    def make(cube):
        getattr(data, collection).new("Kept", **options).use_fake_user = True
    return make


# One object of each kind.
for kind in ('CURVE', 'SURFACE', 'FONT', 'META', 'LATTICE', 'SPEAKER', 'LIGHT_PROBE', 'GREASEPENCIL', 'VOLUME',
             'POINTCLOUD', 'CURVES', 'ARMATURE', 'LIGHT', 'CAMERA'):
    case("object_" + kind.lower(), lambda cube: add(kind))


# Lattices.
def bent_lattice(name="Bent"):
    ob = add('LATTICE')
    ob.name = name
    ob.data.name = name + " data"
    ob.data.points_u, ob.data.points_v, ob.data.points_w = 2, 3, 4
    ob.scale = 2.5, 2.5, 2.5
    for n, point in enumerate(ob.data.points):
        point.co_deform.x += 0.1 * (n % 5)
        point.co_deform.y -= 0.07 * (n % 3)
        point.co_deform.z += 0.05 * (n % 7)
    return ob


def empty(name, **options):
    ob = data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    for key, value in options.items():
        setattr(ob, key, value)
    return ob


def moved_lattice(cube):
    lattice = bent_lattice()
    lattice.location, lattice.rotation_euler = (0.3, -0.2, 0.4), (0.2, 0.5, -0.3)
    cube.location, cube.rotation_euler, cube.scale = (0.5, 0.1, 0.0), (0.1, 0.0, 0.7), (1.2, 0.8, 1.0)
    modifier(cube, 'LATTICE', object=lattice)


def parented_lattice(cube):
    outer = empty("Outer", location=(1, 2, 3), rotation_euler=(0.3, 0.1, 0.2))
    inner = empty("Inner", location=(0, -1, 0.5), scale=(1.5, 1.5, 1.5), parent=outer)
    lattice = bent_lattice()
    lattice.parent = inner
    bpy.context.view_layer.update()
    lattice.matrix_parent_inverse = inner.matrix_world.inverted()
    cube.parent = outer
    cube.location = 0, -1, 0.5
    modifier(cube, 'LATTICE', object=lattice)


def lattice_on_a_bone(cube):
    bpy.ops.object.armature_add(location=(0.2, 0, 0))
    rig = bpy.context.object
    rig.pose.bones[0].rotation_mode = 'XYZ'
    rig.pose.bones[0].rotation_euler = 0.4, 0.2, 0.1
    lattice = bent_lattice()
    lattice.parent, lattice.parent_type, lattice.parent_bone = rig, 'BONE', rig.pose.bones[0].name
    lattice.location = 0, -1, 0
    modifier(cube, 'LATTICE', object=lattice)


def lattice_with_groups(cube):
    lattice = bent_lattice()
    group = lattice.vertex_groups.new(name="Some")
    group.add([0, 3, 5, 9], 0.6, 'REPLACE')
    lattice.data.vertex_group = "Some"
    lattice.data.use_outside = False
    cube.vertex_groups.new(name="Half").add([0, 1, 2, 3], 1.0, 'REPLACE')
    modifier(cube, 'LATTICE', object=lattice, vertex_group="Half", strength=0.7)


def lattice_for_two(cube):
    lattice = bent_lattice()
    modifier(cube, 'LATTICE', object=lattice)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5)
    modifier(bpy.context.object, 'LATTICE', object=lattice)


def lattice_as_parent(cube):
    lattice = bent_lattice()
    cube.location.x = 0.4
    cube.select_set(True)
    bpy.context.view_layer.objects.active = lattice
    bpy.ops.object.parent_set(type='LATTICE')


def lattice_pointed_at(cube):
    lattice = bent_lattice()
    modifier(cube, 'LATTICE', object=lattice)
    cube["data"] = lattice.data
    driver = cube.driver_add("hide_render").driver
    variable = driver.variables.new()
    variable.targets[0].id_type = 'LATTICE'
    variable.targets[0].id = lattice.data
    variable.targets[0].data_path = "points_u"


def animated_lattice(cube):
    lattice = bent_lattice()
    modifier(cube, 'LATTICE', object=lattice)
    lattice.data["own"] = 1.0
    lattice.data.keyframe_insert('["own"]')


def lattice_shapes(cube):
    lattice = add('LATTICE')
    lattice.shape_key_add(name="Basis")
    lattice.shape_key_add(name="Up")


def grease_pencil_lattice(cube):
    bpy.ops.object.grease_pencil_add(type='STROKE')
    modifier(bpy.context.object, 'GREASE_PENCIL_LATTICE', object=bent_lattice())


for name, make in (("moved", moved_lattice), ("parented", parented_lattice), ("on_a_bone", lattice_on_a_bone),
                   ("with_groups", lattice_with_groups), ("for_two", lattice_for_two), ("as_parent", lattice_as_parent),
                   ("pointed_at", lattice_pointed_at), ("animated", animated_lattice), ("shapes", lattice_shapes),
                   ("grease_pencil", grease_pencil_lattice), ("none_set", lambda cube: modifier(cube, 'LATTICE'))):
    case("lattice_" + name, make)


# Masks and light probes.
def drawn_mask():
    mask = data.masks.new(name="Hole")
    spline = mask.layers.new(name="Layer").splines.new()
    spline.points.add(3)
    for point, co in zip(spline.points, ((0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8))):
        point.co = co
    return mask


def show_mask(tree, node, output):
    """A small, quick render that only has the mask in it."""
    tree.links.new(node.outputs[0], output.inputs[0])
    scene = bpy.context.scene
    scene.camera = data.objects.new("Camera", data.cameras.new("Camera"))
    scene.collection.objects.link(scene.camera)
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = 'CYCLES', 1, False
    scene.render.resolution_x = scene.render.resolution_y = 64
    scene.render.image_settings.file_format = 'PNG'


def mask_in_compositor(cube):
    tree = data.node_groups.new("Comp", 'CompositorNodeTree')
    bpy.context.scene.compositing_node_group = tree
    node = tree.nodes.new('CompositorNodeMask')
    node.mask = drawn_mask()
    tree.nodes.new('CompositorNodeMask').name = "Without"
    tree.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    show_mask(tree, node, tree.nodes.new('NodeGroupOutput'))


def mask_in_scene(cube):
    scene = bpy.context.scene
    scene.use_nodes = True
    node = scene.node_tree.nodes.new('CompositorNodeMask')
    node.mask = drawn_mask()
    show_mask(scene.node_tree, node, next(n for n in scene.node_tree.nodes if n.bl_idname == 'CompositorNodeComposite'))


def mask_in_sequencer(cube):
    editor = bpy.context.scene.sequence_editor_create()
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    strips.new_mask(name="M", mask=drawn_mask(), channel=1, frame_start=1)
    color = strips.new_effect(name="C", type='COLOR', channel=2, frame_start=1,
                              **({"length": 20} if FIVE else {"frame_end": 20}))
    change = color.modifiers.new("Bright", 'BRIGHT_CONTRAST')
    change.input_mask_type, change.input_mask_id = 'ID', data.masks[0]


def shared_probe(cube):
    probe = add('LIGHT_PROBE')
    probe.data.name = "Shine"
    other = probe.copy()
    bpy.context.scene.collection.objects.link(other)


case("mask_in_compositor", mask_in_compositor, five=True)
if not FIVE:
    case("mask_in_scene", mask_in_scene)
case("mask_in_sequencer", mask_in_sequencer)
case("probe_shared", shared_probe)


# Everything that can use a curve, a text or a texture.
def path_parent(cube):
    path = curve()
    cube.select_set(True)
    bpy.context.view_layer.objects.active = path
    bpy.ops.object.parent_set(type='FOLLOW')


def text_on_curve(cube):
    path = curve()
    add('FONT').data.follow_curve = path


def bevel(cube):
    path = curve()
    shape = curve()
    path.data.bevel_mode = 'OBJECT'
    path.data.bevel_object = shape


def animated_curve(cube):
    path = curve()
    path.data.eval_time = 1
    path.data.keyframe_insert("eval_time")


def nodes_with_curve(cube):
    path = curve()
    tree = data.node_groups.new("G", 'GeometryNodeTree')
    tree.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    info = tree.nodes.new('GeometryNodeObjectInfo')
    info.inputs[0].default_value = path
    tree.links.new(info.outputs['Geometry'], tree.nodes.new('NodeGroupOutput').inputs[0])
    cube.modifiers.new("N", 'NODES').node_group = tree


def text_instance(cube):
    words = data.collections.new("Set")
    words.objects.link(data.objects.new("Word", data.curves.new("Word", 'FONT')))
    empty("Inst", instance_type='COLLECTION', instance_collection=words)


for name, make in (
        ("curve_modifier", lambda cube: modifier(cube, 'CURVE', object=curve())),
        ("curve_array", lambda cube: modifier(cube, 'ARRAY', fit_type='FIT_CURVE', curve=curve())),
        ("curve_follow", lambda cube: constraint(cube, 'FOLLOW_PATH', target=curve())),
        ("curve_clamp", lambda cube: constraint(cube, 'CLAMP_TO', target=curve())),
        ("curve_shrinkwrap", lambda cube: constraint(cube, 'SHRINKWRAP', target=curve())),
        ("curve_parent", lambda cube: setattr(cube, "parent", curve())), ("curve_path_parent", path_parent),
        ("curve_bevel", bevel), ("curve_animated", animated_curve), ("curve_in_nodes", nodes_with_curve),
        ("text_on_curve", text_on_curve), ("text_instance", text_instance)):
    case(name, make)


def textured_brush(cube):
    brush = data.brushes.new("Mine", mode='SCULPT')
    brush.use_fake_user = True
    brush.texture = texture()


def texture_in_weights(cube):
    cube.vertex_groups.new(name="G")
    modifier(cube, 'VERTEX_WEIGHT_EDIT', vertex_group="G", mask_texture=texture())


def texture_in_field(cube):
    bpy.ops.object.effector_add(type='TEXTURE')
    bpy.context.object.field.texture = texture()


def texture_in_paint(cube):
    cube.modifiers.new("Paint", 'DYNAMIC_PAINT')
    bpy.context.view_layer.objects.active = cube
    bpy.ops.dpaint.type_toggle(type='CANVAS')
    surface = cube.modifiers["Paint"].canvas_settings.canvas_surfaces[0]
    surface.init_color_type, surface.init_texture = 'TEXTURE', texture()


def texture_with_nodes(cube):
    clouds = texture()
    clouds.use_nodes = clouds.use_fake_user = True


for name, make in (
        ("texture_in_displace", lambda cube: modifier(cube, 'DISPLACE', texture=texture())),
        ("texture_in_warp", lambda cube: modifier(cube, 'WARP', texture=texture())),
        ("texture_in_wave", lambda cube: modifier(cube, 'WAVE', texture=texture())),
        ("texture_in_volume", lambda cube: modifier(add('VOLUME'), 'VOLUME_DISPLACE', texture=texture())),
        ("texture_in_weights", texture_in_weights), ("texture_in_field", texture_in_field),
        ("texture_in_paint", texture_in_paint), ("texture_with_nodes", texture_with_nodes), ("texture_in_brush", textured_brush)):
    case(name, make)


# Particles, line styles and the rest.
def hair(cube):
    settings = cube.modifiers.new("P", 'PARTICLE_SYSTEM').particle_system.settings
    settings.type, settings.render_type = 'HAIR', 'COLLECTION'
    settings.instance_collection = data.collections.new("Leaves")


def particle_instances(cube):
    cube.modifiers.new("P", 'PARTICLE_SYSTEM')
    bpy.ops.mesh.primitive_cube_add()
    modifier(bpy.context.object, 'PARTICLE_INSTANCE', object=cube)


def freestyle(cube):
    scene = bpy.context.scene
    scene.render.use_freestyle = True
    scene.view_layers[0].freestyle_settings.linesets.new("Lines")


def cache_file(cube):
    path = folder + "/cache.abc"
    bpy.ops.wm.alembic_export(filepath=path)
    bpy.ops.cachefile.open(filepath=path)
    modifier(cube, 'MESH_SEQUENCE_CACHE', cache_file=data.cache_files[0])
    constraint(cube, 'TRANSFORM_CACHE', cache_file=data.cache_files[0])


def scene_annotation(cube):
    bpy.context.scene.annotation = data.annotations.new("Notes")


def many(cube):
    for kind in ('FONT', 'CURVE', 'SURFACE', 'META', 'LATTICE', 'SPEAKER', 'LIGHT_PROBE'):
        add(kind)
    for _ in range(40):
        data.textures.new("T", 'CLOUDS').use_fake_user = True
    data.texts.new("Blended Import Manifest")


case("particles_hair", hair)
case("particles_instances", particle_instances)
case("particle_settings", lambda cube: cube.modifiers.new("Particles", 'PARTICLE_SYSTEM'))
case("line_style_in_freestyle", freestyle)
case("cache_file", cache_file)
case("annotation_in_scene", scene_annotation, five=True)
case("annotation", unused("annotations"), five=True)
case("line_style", unused("linestyles"))
case("palette", unused("palettes"))
case("mask", unused("masks"))
case("brush", unused("brushes", mode='SCULPT'))
case("many", many)
case("long_name", lambda cube: setattr(data.textures.new("ä" * (120 if FIVE else 31), 'CLOUDS'), "use_fake_user", True))
case("nothing", lambda cube: None)


# Out of a library.
def library(cube):
    add('FONT').name = "LibText"
    modifier(cube, 'LATTICE', object=bent_lattice("LibLattice"))
    modifier(cube, 'DISPLACE', texture=texture())
    cube.name = "LibCube"
    drawn_mask().use_fake_user = True


def linked_objects(cube):
    data.objects.remove(cube)
    with data.libraries.load(folder + "/library.blend", link=True) as (there, here):
        here.objects = list(there.objects)
    for ob in here.objects:
        bpy.context.scene.collection.objects.link(ob)


def linked_data(cube):
    """The objects are in this file, and only what's in them comes from the library."""
    with data.libraries.load(folder + "/library.blend", link=True) as (there, here):
        here.lattices, here.curves, here.textures = there.lattices, there.curves, there.textures
        here.masks = there.masks
    for block in (data.lattices[0], data.curves[0]):
        bpy.context.scene.collection.objects.link(data.objects.new("Uses " + block.name, block))
    modifier(cube, 'LATTICE', object=data.objects["Uses " + data.lattices[0].name])
    modifier(cube, 'DISPLACE', texture=data.textures[0])
    if FIVE:
        tree = data.node_groups.new("Comp", 'CompositorNodeTree')
        bpy.context.scene.compositing_node_group = tree
        tree.nodes.new('CompositorNodeMask').mask = data.masks[0]


case("library", library)
case("linked_objects", linked_objects)
case("linked_data", linked_data)
'''

READ = SHARED + r'''
path, out = sys.argv[-2:]
with open(os.path.splitext(path)[0].replace("/as_older", "") + ".json", encoding="utf-8") as fh:
    blender = json.load(fh)
OBJECTS = {'CURVE': "curve", 'SURFACE': "surface", 'FONT': "text", 'META': "metaball", 'LATTICE': "lattice", 'SPEAKER': "speaker"}
# Interface, libraries, and other names for what Blended has.
IGNORED = {"window_managers", "workspaces", "screens", "libraries", "fonts", "all_ids",
           "grease_pencils_v3"}


def problem(words):
    print("PROBLEM " + words)


def check(again):
    context = "opened again: " if again else ""
    bpy.context.view_layer.update()
    listed = "\n".join(text.as_string() for text in bpy.data.texts if text.name.startswith("Blended Import Manifest"))
    lines = {line.strip() for line in listed.split("\n")}
    if not again:
        for collection, names in blender["blocks"].items():
            if collection in IGNORED or hasattr(bpy.data, collection):
                continue
            for name in names:
                if not any(line == name or line.startswith((name + " (", "Mask " + name + ":", "Lattice " + name + ":",
                                                             "Light probe " + name + ":")) for line in lines):
                    problem("{} \"{}\" isn't on the list".format(collection, name))
        for name, kind in blender["types"].items():
            now = bpy.data.objects[name].type
            expected = {'LIGHT_PROBE': 'LIGHT'}.get(kind, 'EMPTY' if kind in OBJECTS else kind)
            if now != expected:
                problem("object {} was {} and is {}".format(name, kind, now))
            if kind in OBJECTS and not any(line.startswith("{}: was a {}".format(name, OBJECTS[kind])) for line in lines):
                problem("object {} became an Empty, and that isn't on the list".format(name))
        if not lines - {""} and any(names and not hasattr(bpy.data, key) and key not in IGNORED
                                    for key, names in blender["blocks"].items()):
            problem("there is no list")
    if sum(text.name.startswith("Blended Import Manifest") for text in bpy.data.texts) > (2 if "many" in path else 1):
        problem(context + "there is more than one list")
    now = covered(out + ".png") if blender["covered"] else None
    if now != blender["covered"] and (now is None or abs(now - blender["covered"]) > 0.02):
        problem(context + "the mask covers {} of the picture, and {} in Blender".format(now, blender["covered"]))
    for ob in bpy.data.objects:
        if ob.field and not ob.field.type:
            problem(context + "{} has a force field that Blended doesn't know".format(ob.name))
        for paint in (m.canvas_settings for m in ob.modifiers if m.type == 'DYNAMIC_PAINT' and m.canvas_settings):
            if not all(surface.init_color_type for surface in paint.canvas_surfaces):
                problem(context + "{} has a paint surface that Blended doesn't know".format(ob.name))
    if "texture_in_field" in path or "texture_in_paint" in path:
        if "texture" not in listed.split("Left out")[0]:
            problem(context + "nothing says what became of the texture's user")
    if undefined():
        problem(context + "unknown nodes: " + ", ".join(undefined()))
    if "lattice" in path or "library" in path or "linked" in path:
        now = points()
        for name, there in blender["points"].items():
            if any(kind in ob.modifiers[n].type for ob in [bpy.data.objects[name]] for n in range(len(ob.modifiers))
                   for kind in ('DISPLACE',)):
                continue  # Its texture is gone, so it can't be the same.
            here = now.get(name)
            if here is None or len(here) != len(there):
                problem(context + "mesh {} has other points".format(name))
            else:
                far = max(abs(a - b) for a, b in zip(here, there))
                if far > 0.0005:
                    problem(context + "mesh {} is up to {:.4f} away from Blender's".format(name, far))
    return listed


bpy.ops.wm.open_mainfile(filepath=path)
listed = check(False)
bpy.context.scene.frame_set(2)
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.wm.open_mainfile(filepath=out)
bpy.context.scene.frame_set(1)
check(True)
print("LISTED " + "; ".join(line.strip() for line in listed.split("\n")[1:] if line.strip()))
'''

# Appends and links into a project that has a lattice of its own, which has to stay as it is.
APPEND = r'''
import sys

import bpy

library = sys.argv[-1]
print("Appended and linked")
# Scripts get no messages, so this one time it's File > Append
bpy.ops.wm.append(directory=library + "/Object/", filename="LibCube")
for link in (False, True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.object.add(type='LATTICE')
    own = bpy.context.object
    for turn in range(2):
        with bpy.data.libraries.load(library, link=link) as (there, here):
            here.objects = list(there.objects)
        for ob in here.objects:
            if ob.name not in bpy.context.scene.objects:
                bpy.context.scene.collection.objects.link(ob)
        bpy.context.evaluated_depsgraph_get()
    if own.type != 'LATTICE' or own.data is None or len(own.data.points) != 8:
        print("PROBLEM the project's own lattice changed, link={}".format(link))
    types = sorted(ob.type for ob in bpy.data.objects if ob != own)
    if 'MESH' not in types or set(types) - {'MESH', 'EMPTY'}:
        print("PROBLEM link={}: {}".format(link, types))
    cube = next(ob for ob in bpy.data.objects if ob.type == 'MESH')
    mesh = cube.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    if max(abs(a.co[i] - b.co[i]) for a, b in zip(mesh.vertices, cube.data.vertices) for i in range(3)) < 0.01:
        print("PROBLEM link={}: the lattice doesn't bend the cube".format(link))
'''


def run(executable, script, home, *arguments, timeout=300):
    os.makedirs(home, exist_ok=True)
    # As a file, because Windows cuts a command off at 32,767 characters. The scripts write paths with "/".
    path = os.path.join(home, "script.py")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(script)
    return subprocess.run(
        [executable, "--background", "--factory-startup", "--python-exit-code", "1", "--python", path,
         "--", *(argument.replace(os.sep, "/") for argument in arguments)],
        env=dict(os.environ, HOME=home, APPDATA=home, LOCALAPPDATA=home), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def mark_as_older(source, target):
    """Blender's version is in the file twice. This only works in files that aren't compressed."""
    with open(source, "rb") as fh:
        content = bytearray(fh.read())
    start = content.index(b"GLOB") + 32
    content[start:start + 6] = b"  22" + (22).to_bytes(2, "little")
    with open(target, "wb") as fh:
        fh.write(content)


def problems_in(result):
    problems = [line[8:] for line in result.stdout.split("\n") if line.startswith("PROBLEM ")]
    if result.returncode:
        errors = [line for line in result.stdout.split("\n") if "Error" in line]
        problems.append("exit code {} {}".format(result.returncode, errors[-1] if errors else ""))
    problems += [line.strip() for line in result.stdout.split("\n") if "ot freed" in line]
    if "Appended" in result.stdout and "left out, Blended doesn't have: " not in result.stdout:
        problems.append("nothing says what was left out")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("blender")
    parser.add_argument("blended")
    parser.add_argument("older", nargs="?")
    parser.add_argument("--logs", help="keep what Blended wrote for the rows with a problem in this folder")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    # On Windows a file can still be held for a moment after its program is gone.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        jobs = []
        for number, blender in enumerate(filter(None, [args.blender, args.older])):
            files = os.path.join(folder, "files{}".format(number))
            os.makedirs(os.path.join(files, "as_older"))
            result = run(blender, WRITE, os.path.join(folder, "blender{}".format(number)), files, timeout=1200)
            if result.returncode:
                sys.exit("Blender could not write the files:\n" + result.stdout[-3000:])
            prefix = "older Blender: " if number else ""
            for name in sorted(name[:-6] for name in os.listdir(files) if name.endswith(".blend")):
                path = os.path.join(files, name + ".blend")
                jobs.append((prefix + name, READ, path))
                if name == "library":
                    jobs.append((prefix + name + ", appended and linked", APPEND, path))
                if number == 0:
                    older = os.path.join(files, "as_older", name + ".blend")
                    mark_as_older(path, older)
                    # Its library is next to it
                    jobs.append((name + ", marked as older", READ, older))

        def check(job):
            name, script, path = job
            home = os.path.join(folder, "run", "".join(c if c.isalnum() else "_" for c in name))
            arguments = [path] if script is APPEND else [path, os.path.join(home, "saved.blended")]
            result = run(args.blended, script, home, *arguments)
            if args.logs and problems_in(result):
                os.makedirs(args.logs, exist_ok=True)
                with open(os.path.join(args.logs, os.path.basename(home) + ".txt"), "w", encoding="utf-8") as fh:
                    fh.write(result.stdout)
            listed = [line[7:] for line in result.stdout.split("\n") if line.startswith("LISTED ")]
            return name, problems_in(result), listed[0] if listed else ""

        with concurrent.futures.ThreadPoolExecutor(max(2, (os.cpu_count() or 2))) as pool:
            rows = list(pool.map(check, jobs))
    for name, problems, listed in rows:
        print("{}  {}: {}".format("GAP " if problems else "ok  ", name, "; ".join(problems) or listed))
    good = sum(not problems for _, problems, _ in rows)
    print("{} of {} files ok".format(good, len(rows)))
    sys.exit(0 if good == len(rows) else 1)


if __name__ == "__main__":
    main()
