# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

# Work in progress for the import PR: goes into blended_import_test.py. See docs/runtime-audit.md.

import sys, bpy
folder = sys.argv[-1]; data = bpy.data
def case(name, make):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    try:
        make(bpy.context.object)
        bpy.ops.wm.save_as_mainfile(filepath=folder + "/" + name + ".blend", compress=False)
    except Exception as e:
        print("CASE", name, "not written:", repr(e)[:300])
def add(kind):
    bpy.ops.object.add(type=kind); return bpy.context.object
def curve():
    bpy.ops.curve.primitive_bezier_curve_add(); return bpy.context.object
def mod(cube, kind, **kw):
    m = cube.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m
def con(cube, kind, **kw):
    c = cube.constraints.new(kind)
    for k, v in kw.items(): setattr(c, k, v)
    return c
def gp_lattice(cube):
    bpy.ops.object.grease_pencil_add(type='STROKE'); g = bpy.context.object
    mod(g, 'GREASE_PENCIL_LATTICE', object=add('LATTICE'))
def follow(cube): con(cube, 'FOLLOW_PATH', target=curve())
def clamp(cube): con(cube, 'CLAMP_TO', target=curve())
def array(cube): mod(cube, 'ARRAY', fit_type='FIT_CURVE', curve=curve())
def shrink(cube): con(cube, 'SHRINKWRAP', target=curve())
def comp_mask(cube):
    t = data.node_groups.new("Comp", 'CompositorNodeTree'); bpy.context.scene.compositing_node_group = t
    n = t.nodes.new('CompositorNodeMask'); n.mask = data.masks.new(name="Hole")
def seq_mask(cube):
    s = bpy.context.scene.sequence_editor_create()
    s.strips.new_mask(name="M", mask=data.masks.new(name="Hole"), channel=1, frame_start=1)
def brush_tex(cube):
    b = data.brushes.new("Mine", mode='SCULPT'); b.use_fake_user = True; b.texture = data.textures.new("Bumps", 'CLOUDS')
def particles(cube):
    m = cube.modifiers.new("P", 'PARTICLE_SYSTEM'); s = cube.particle_systems[0].settings
    s.type = 'HAIR'; s.render_type = 'COLLECTION'; s.instance_collection = data.collections.new("Leaves")
def particle_instance(cube):
    cube.modifiers.new("P", 'PARTICLE_SYSTEM')
    bpy.ops.mesh.primitive_cube_add(); mod(bpy.context.object, 'PARTICLE_INSTANCE', object=cube)
def freestyle(cube):
    s = bpy.context.scene; s.render.use_freestyle = True
    f = s.view_layers[0].freestyle_settings
    l = f.linesets.new("Lines")
def annotation(cube): bpy.context.scene.annotation = data.annotations.new("Notes")
def field_tex(cube):
    bpy.ops.object.effector_add(type='TEXTURE'); bpy.context.object.field.texture = data.textures.new("Bumps", 'CLOUDS')
def warp(cube): mod(cube, 'WARP', texture=data.textures.new("Bumps", 'CLOUDS'))
def wave(cube): mod(cube, 'WAVE', texture=data.textures.new("Bumps", 'CLOUDS'))
def vol_displace(cube): mod(add('VOLUME'), 'VOLUME_DISPLACE', texture=data.textures.new("Bumps", 'CLOUDS'))
def weight(cube):
    cube.vertex_groups.new(name="G"); mod(cube, 'VERTEX_WEIGHT_EDIT', vertex_group="G", mask_texture=data.textures.new("Bumps", 'CLOUDS'))
def tex_node(cube):
    t = data.node_groups.new("Tex", 'GeometryNodeTree'); t.use_fake_user = True
    m = data.textures.new("Bumps", 'CLOUDS'); m.use_nodes = True; m.use_fake_user = True
def text_curve(cube):
    c = curve(); t = add('FONT'); t.data.follow_curve = c
def bevel(cube):
    c = curve(); d = curve(); c.data.bevel_mode = 'OBJECT'; c.data.bevel_object = d
def children(cube):
    c = curve(); cube.parent = c; cube.parent_type = 'OBJECT'
def path_parent(cube):
    c = curve(); bpy.context.view_layer.objects.active = c; cube.select_set(True); bpy.ops.object.parent_set(type='FOLLOW')
def lattice_parent(cube):
    l = add('LATTICE'); cube.select_set(True); bpy.context.view_layer.objects.active = l; bpy.ops.object.parent_set(type='LATTICE')
def cache_con(cube):
    p = folder + "/c.abc"; bpy.ops.wm.alembic_export(filepath=p); bpy.ops.cachefile.open(filepath=p)
    con(cube, 'TRANSFORM_CACHE', cache_file=data.cache_files[0])
def shapes(cube):
    l = add('LATTICE'); l.shape_key_add(name="Basis"); l.shape_key_add(name="Up")
def anim(cube):
    c = curve(); c.data.eval_time = 1; c.data.keyframe_insert("eval_time")
def instance(cube):
    c = data.collections.new("Set"); o = data.objects.new("Word", data.curves.new("Word", 'FONT')); c.objects.link(o)
    e = data.objects.new("Inst", None); e.instance_type = 'COLLECTION'; e.instance_collection = c; bpy.context.scene.collection.objects.link(e)
def nodes_curve(cube):
    c = curve(); t = data.node_groups.new("G", 'GeometryNodeTree'); t.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    i = t.nodes.new('GeometryNodeObjectInfo'); i.inputs[0].default_value = c; o = t.nodes.new('NodeGroupOutput'); t.links.new(i.outputs['Geometry'], o.inputs[0]); cube.modifiers.new("N", 'NODES').node_group = t
def linked(cube):
    bpy.data.objects.remove(cube); lib = folder + "/library.blend"
    with data.libraries.load(lib, link=True) as (a, b): b.objects = list(a.objects)
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
def library(cube):
    add('FONT').name = "LibText"; add('LATTICE').name = "LibLattice"; mod(cube, 'LATTICE', object=bpy.context.object); mod(cube, 'DISPLACE', texture=data.textures.new("LibBumps", 'CLOUDS'))
def many(cube):
    for k in ('FONT', 'CURVE', 'SURFACE', 'META', 'LATTICE', 'SPEAKER', 'LIGHT_PROBE'): add(k)
    for n in range(40): data.textures.new("T", 'CLOUDS').use_fake_user = True
    data.texts.new("Blended Import Manifest")
def longname(cube): data.textures.new("ä" * 120, 'CLOUDS').use_fake_user = True
def physics(cube): 
    bpy.ops.object.modifier_add(type='DYNAMIC_PAINT')
def nothing(cube): pass
for n, f in list(globals().items()):
    if callable(f) and getattr(f, "__code__", None) and f.__code__.co_varnames[:1] == ("cube",) and f.__code__.co_argcount == 1 and n != "case" and n != "linked": case("use_" + n if n != "library" else "library", f)
case("use_linked", linked)
