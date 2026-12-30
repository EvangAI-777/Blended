# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Opens files from a real Blender in Blended, one per type, and says what became of them.

A real Blender writes the files; Blended opens each one in a run of its own, so a crash stops only that row.
A row is ok when the file opens and everything Blended doesn't keep is named in the text "Blended Import Manifest"
(`BLENDED.md`: "no crashes, no leaks, no silent truncation"). The known gaps are in `docs/runtime-audit.md`.

Usage, with a Blender from https://download.blender.org/release/:
  python3 tests/python/blended_import_test.py path/to/blender path/to/blended
"""

import concurrent.futures
import os
import subprocess
import sys
import tempfile

WRITE = r'''
import sys
import bpy

folder = sys.argv[-1]
data = bpy.data


def case(name, make):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    make(bpy.context.object)
    bpy.ops.wm.save_as_mainfile(filepath=folder + "/" + name + ".blend")


def unused(collection, **options):
    def make(cube):
        getattr(data, collection).new("Kept", **options).use_fake_user = True
    return make


def texture(cube):
    cube.modifiers.new("Displace", 'DISPLACE').texture = data.textures.new("Bumps", 'CLOUDS')


def lattice(cube):
    bpy.ops.object.add(type='LATTICE')
    cube.modifiers.new("Lattice", 'LATTICE').object = bpy.context.object


def curve(cube):
    bpy.ops.curve.primitive_bezier_curve_add()
    cube.modifiers.new("Curve", 'CURVE').object = bpy.context.object


def cache_file(cube):
    path = folder + "/cache.abc"
    bpy.ops.wm.alembic_export(filepath=path)
    bpy.ops.cachefile.open(filepath=path)
    cube.modifiers.new("Cache", 'MESH_SEQUENCE_CACHE').cache_file = data.cache_files[0]


for kind in ('CURVE', 'SURFACE', 'FONT', 'META', 'LATTICE', 'SPEAKER', 'LIGHT_PROBE', 'GREASEPENCIL', 'VOLUME',
             'POINTCLOUD', 'CURVES', 'ARMATURE', 'LIGHT', 'CAMERA'):
    case("object_" + kind.lower(), lambda cube: bpy.ops.object.add(type=kind))
case("texture_in_displace", texture)
case("particle_settings", lambda cube: cube.modifiers.new("Particles", 'PARTICLE_SYSTEM'))
case("lattice_modifier", lattice)
case("curve_modifier", curve)
case("cache_file", cache_file)
case("annotation", unused("annotations"))
case("line_style", unused("linestyles"))
case("palette", unused("palettes"))
case("mask", unused("masks"))
case("brush", unused("brushes", mode='SCULPT'))
'''

READ = r'''
import sys
import bpy

bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.name != "Cube":
        print("RESULT object {} without data: {}".format(ob.type, ob.data is None))
for text in bpy.data.texts:
    if text.name.startswith("Blended Import Manifest"):
        print("RESULT listed: " + "; ".join(text.as_string().split("\n")))
'''

KEPT = {"object_" + kind for kind in ("greasepencil", "volume", "pointcloud", "curves", "armature", "light", "camera")}


def run(executable, script, argument, home):
    os.makedirs(home, exist_ok=True)
    return subprocess.run(
        [executable, "--background", "--factory-startup", "--python-exit-code", "1", "--python-expr", script,
         "--", argument],
        env=dict(os.environ, HOME=home, APPDATA=home, LOCALAPPDATA=home),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=300)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    blender, blended = sys.argv[1:]
    with tempfile.TemporaryDirectory() as folder:
        files = os.path.join(folder, "files")
        os.makedirs(files)
        result = run(blender, WRITE, files, os.path.join(folder, "blender"))
        if result.returncode:
            sys.exit("Blender could not write the files:\n" + result.stdout[-3000:])
        names = sorted(name[:-6] for name in os.listdir(files) if name.endswith(".blend"))

        def check(name):
            result = run(blended, READ, os.path.join(files, name + ".blend"), os.path.join(folder, name))
            lines = [line[7:] for line in result.stdout.split("\n") if line.startswith("RESULT ")]
            if result.returncode:
                return name, False, "exit code {}".format(result.returncode)
            if name in KEPT:
                return name, all(line.endswith("False") for line in lines) and bool(lines), "; ".join(lines)
            listed = any(line.startswith("listed: ") for line in lines)
            return name, listed, "; ".join(lines) if listed else "; ".join(lines + ["not on the import list"])

        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            rows = list(pool.map(check, names))
    for name, ok, words in rows:
        print("{}  {}: {}".format("ok  " if ok else "GAP ", name, words))
    good = sum(ok for _, ok, _ in rows)
    print("{} of {} files ok".format(good, len(rows)))
    sys.exit(0 if good == len(rows) else 1)


if __name__ == "__main__":
    main()
