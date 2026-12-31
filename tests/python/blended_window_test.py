# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Use Blended the way a person does: in its real window, with mouse clicks and key presses.

Every case starts Blended on a virtual screen of its own, clicks and types, looks at what the program
says about itself and at the picture, and quits. A crash, an error on the console or memory left at
quit fails the case. The pictures stay in the output folder, to be looked at by eye.

On Linux with Xvfb, openbox, xdotool and ImageMagick's `import`, on Windows with `blended_windows_desk.py` next to
this file, and with Pillow for Python on both:
  python3 tests/python/blended_window_test.py <blended> [--cases open,undo] [--out <folder>] [--legacy <file.blend>]

On Windows it takes over the mouse and the keyboard until it's done. `.github/workflows/test-windows-build.yml` runs it
on every successful Windows build. GitHub's machines have no graphics card, so Mesa draws there, with the processor.

The legacy file it opens is release/datafiles/startup.blend. Without `git lfs pull` that's only a pointer, and the
test says so and stops; `--legacy` gives it a real one from somewhere else. It must not be from a newer Blender than
the one Blended is based on: the warning about that is a popup, and it takes the first keys a case presses.

What it can't show: a real graphics card, and what Blended feels like in the hand.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

WINDOWS = sys.platform == "win32"
SCREEN = 1920, 1200  # On Windows it's as big as it is, see main().
SIZE = 1280, 800
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEGACY_BLEND = os.path.join(ROOT, "release", "datafiles", "startup.blend")


# --------------------------------------------------------------------------------------------------
# Inside Blended: only watches. It never does anything a case should do by hand.

def watch(path):
    import bpy
    ticks = 0

    def timeline(scene):
        """What the Sequencer shows: its scene and the strips in it."""
        if scene is None:
            return None
        editor = scene.sequence_editor
        return [scene.name, sorted(strip.name for strip in editor.strips) if editor else []]

    def state():
        windows = []
        # The one thing done here: no button gives a screen a custom property, and files don't keep them.
        first = bpy.context.window_manager.windows[0].screen
        if bpy.data.filepath.endswith("monkey.blended") and "note" not in first:
            first["note"] = "from the test"
        for win in bpy.context.window_manager.windows:
            areas = [{
                "type": area.type if area.type else "?", "ui": area.ui_type,
                "regions": {region.type: (region.x, region.y, region.width, region.height)
                            for region in area.regions if region.width > 1 and region.height > 1},
                "distance": area.spaces.active.region_3d.view_rotation[:] if area.type == 'VIEW_3D' else None,
            } for area in win.screen.areas]
            windows.append({
                "rect": (win.x, win.y, win.width, win.height), "areas": areas,
                "scene": win.scene.name, "scene_objects": sorted(ob.name for ob in win.scene.objects),
                "active": win.view_layer.objects.active.name if win.view_layer.objects.active else None,
                "mode": win.view_layer.objects.active.mode if win.view_layer.objects.active else None,
                "main": win.parent is None, "note": win.screen.get("note"),
                "timeline": timeline(win.workspace.sequencer_scene),
            })
        return {
            "select_with": getattr(bpy.context.window_manager.keyconfigs.active.preferences, "select_mouse", None),
            "preferences_dirty": bpy.context.preferences.is_dirty,
            "scale": bpy.context.preferences.system.ui_scale,
            "rendering": bpy.app.is_job_running('RENDER'),
            "windows": windows, "file": bpy.data.filepath, "dirty": bpy.data.is_dirty,
            "objects": {ob.name: [ob.type, [round(v, 4) for v in ob.location]] for ob in bpy.data.objects},
            "texts": {ob.name: ob.data.body for ob in bpy.data.objects if ob.type == 'FONT'},
            "selected": sorted(ob.name for scene in bpy.data.scenes for ob in scene.objects if ob.select_get()),
            "meshes": sorted(mesh.name for mesh in bpy.data.meshes),
        }

    def tick():
        nonlocal ticks
        ticks += 1
        try:
            text = json.dumps({"ticks": ticks, **state()})
        except Exception as ex:  # Between two files not everything is there.
            text = json.dumps({"error": repr(ex)})
        try:
            with open(path + ".new", "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(path + ".new", path)
        except PermissionError:
            pass  # Windows, and the test is reading it right now.
        return 0.1

    bpy.app.timers.register(tick, first_interval=0.1, persistent=True)


# --------------------------------------------------------------------------------------------------
# Outside: hands and eyes.

class Failed(Exception):
    pass


class Blended:
    def __init__(self, executable, out, name, *args, factory=True, home=None):
        self.out = os.path.join(out, name)
        os.makedirs(self.out, exist_ok=True)
        self.temp = os.path.join(self.out, "temp")
        self.executable = executable
        self.home = home or os.path.join(self.out, "home")
        for folder in (self.temp, self.home):
            os.makedirs(folder, exist_ok=True)
        self.helpers = []
        if WINDOWS:
            self.env = {**os.environ, "BLENDER_USER_RESOURCES": self.home, "TEMP": self.temp, "TMP": self.temp}
        else:
            self.virtual_screen()
        self.state_path = os.path.join(self.out, "state.json")
        self.log_path = os.path.join(self.out, "log.txt")
        self.log = open(self.log_path, "w", encoding="utf-8")
        self.pictures = 0
        self.process = subprocess.Popen(
            [executable, "--debug-memory", *(["--factory-startup"] if factory else []), "--window-geometry", "100", "100",
             str(SIZE[0]), str(SIZE[1]), *args, "--python", os.path.abspath(__file__), "--", "--watch",
             self.state_path],
            stdout=self.log, stderr=subprocess.STDOUT, env=self.env, cwd=self.temp)
        try:
            self.wait(lambda s: s["windows"], "a window", 60 if not WINDOWS else 180)
        except Failed:
            self.close()
            raise
        time.sleep(2.0)
        if WINDOWS:
            desk.to_front(self.process.pid)
            time.sleep(0.5)

    def virtual_screen(self):
        # Xvfb picks a free display itself, so two runs next to each other never share a screen.
        reader, writer = os.pipe()
        self.helpers = [subprocess.Popen(
            ["Xvfb", "-displayfd", str(writer), "-screen", "0", "{}x{}x24".format(*SCREEN)], pass_fds=(writer,),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
        os.close(writer)
        with os.fdopen(reader) as fh:
            self.display = ":" + fh.readline().strip()
        self.env = {**os.environ, "DISPLAY": self.display, "HOME": self.home, "TMPDIR": self.temp}
        for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "WAYLAND_DISPLAY"):
            self.env.pop(key, None)
        quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "env": self.env}
        self.helpers.append(subprocess.Popen(["openbox"], **quiet))
        # Only once openbox is there does it say which desktop this is. A window that opens before that never gets the
        # keyboard, and the first key of a case is lost.
        end = time.time() + 20
        while subprocess.run(["xdotool", "get_desktop"], **quiet).returncode:
            if time.time() > end:
                raise Failed("openbox didn't start")
            time.sleep(0.05)

    def state(self):
        if self.process.poll() is not None:
            raise Failed("Blended is gone (exit code {})".format(self.process.returncode))
        try:
            with open(self.state_path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {"error": "nothing yet"}

    def wait(self, test, what, seconds=10):
        end = time.time() + seconds
        while True:
            state = self.state()
            if "error" not in state and test(state):
                print("  ok: " + what, flush=True)
                return state
            if time.time() > end:
                self.picture("failed")
                raise Failed("not seen: {} (state: {})".format(what, json.dumps(state)[:1500]))
            time.sleep(0.1)

    def tool(self, *args):
        if WINDOWS:
            desk.tool(*args)
        else:
            subprocess.run(["xdotool", *map(str, args)], env=self.env, check=True, stdout=subprocess.DEVNULL)
        time.sleep(0.25)

    def window_names(self):
        if WINDOWS:
            return desk.names()
        return subprocess.run(
            "for w in $(xdotool search --onlyvisible --name .); do xdotool getwindowname $w; done", shell=True,
            env=self.env, stdout=subprocess.PIPE, text=True).stdout

    def move(self, x, y, window=0):
        """Pixels from the top left of the window."""
        wx, wy, _w, h = self.state()["windows"][window]["rect"]
        self.tool("mousemove", int(wx + x), int(SCREEN[1] - (wy + h) + y))

    def click(self, x, y, window=0, button=1, times=1):
        self.move(x, y, window)
        for _ in range(times):
            self.tool("click", button)

    def press(self, x, y, window=0, times=1):
        """A button, by its place in an interface at 100%. How big it's drawn depends on the screen. A negative number
        counts from the right or from the bottom."""
        state = self.state()
        _x, _y, w, h = state["windows"][window]["rect"]
        x, y = x * state["scale"], y * state["scale"]
        self.click(x if x >= 0 else w + x, y if y >= 0 else h + y, window, times=times)

    def middle(self, area_type='VIEW_3D', window=0):
        """The middle of an editor, from the top left of its window."""
        win = self.state()["windows"][window]
        for area in win["areas"]:
            if area["type"] == area_type:
                x, y, w, h = area["regions"]["WINDOW"]
                return x + w // 2, win["rect"][3] - (y + h // 2)
        raise Failed("no {} in window {}".format(area_type, window))

    def keys(self, *keys):
        for key in keys:
            self.tool("key", "--clearmodifiers", key)
            time.sleep(0.2)

    def write(self, text):
        self.tool("type", "--delay", "40", text)

    def drawn(self):
        """Until Blended has drawn what it knows. It says how it is before it draws, and the first time in an editor
        takes seconds without a graphics card. It can't say anything new while it draws."""
        end = time.time() + 60
        first = None
        while time.time() < end and self.process.poll() is None:
            ticks = self.state().get("ticks")
            if ticks is not None:
                first = ticks if first is None else first
                if ticks >= first + 4:
                    return
            time.sleep(0.05)

    def picture(self, name):
        self.drawn()
        path = os.path.join(self.out, "{:02d}-{}.png".format(self.pictures, name))
        self.pictures += 1
        if WINDOWS:
            desk.picture(path)
        else:
            subprocess.run(["import", "-window", "root", path], env=self.env, check=False)
        return path

    def choose(self, state, path):
        """In the file browser: the folder on top, the name below, then the blue button."""
        browser = next(i for i, w in enumerate(state["windows"]) if w["areas"][0]["type"] == 'FILE_BROWSER')
        time.sleep(0.7)
        for y, text in ((21, os.path.dirname(path)), (-21, os.path.basename(path))):
            self.press(530, y, browser, times=2)
            self.keys("ctrl+a")
            self.write(text)
            self.keys("Return")
            time.sleep(0.4)
        self.picture("file-browser")
        self.press(*OPEN_BUTTON, browser)

    def open_file(self, path, windows=1):
        """File > Open, by typing the path."""
        self.keys("ctrl+o")
        state = self.wait(lambda s: len(s["windows"]) == windows + 1, "the file browser")
        self.choose(state, path)
        self.wait(lambda s: s["file"] == path and len(s["windows"]) == windows, "opened " + os.path.basename(path), 20)
        time.sleep(1.0)

    def quit(self):
        """Ctrl+Q, and "Don't Save" where it asks."""
        dirty = self.state()["dirty"]
        self.keys("ctrl+q")
        if dirty:
            time.sleep(0.8)
            if self.process.poll() is None:
                self.picture("quit")
                self.keys("d")
        try:
            code = self.process.wait(20)
        except subprocess.TimeoutExpired:
            self.picture("did-not-quit")
            raise Failed("it didn't quit")
        self.log.flush()
        with open(self.log_path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        bad = [line for line in text.splitlines() if re.search(
            r"Not freed memory|Traceback|SyntaxError|user decrement error|\(null\)|ASSERT", line)]
        if code != 0 or bad:
            raise Failed("quit with exit code {}: {}".format(code, " / ".join(bad[:5])))
        print("  ok: quit, nothing left in memory", flush=True)

    def close(self):
        for process in (self.process, *reversed(self.helpers)):
            if process.poll() is None:
                process.kill()
                process.wait()
        self.log.close()


# --------------------------------------------------------------------------------------------------
# Files the cases open, made with the program itself.

MAKE_FILES = r"""
import bpy, sys
folder = sys.argv[-1]

bpy.ops.wm.read_homefile(app_template="")
scene = bpy.context.scene
scene.sequence_editor_create().strips.new_effect("Color", 'COLOR', 1, 1, length=50)
bpy.ops.wm.save_as_mainfile(filepath=folder + "/timeline.blended")

# An object in the first scene, and the timeline in another one.
bpy.ops.wm.read_homefile(app_template="")
bpy.ops.mesh.primitive_cube_add()
cut = bpy.data.scenes.new("Cut")
cut.sequence_editor_create().strips.new_effect("Credits", 'COLOR', 1, 1, length=50)
bpy.ops.wm.save_as_mainfile(filepath=folder + "/cut.blended")

bpy.ops.wm.read_homefile(app_template="")
bpy.ops.mesh.primitive_monkey_add()
bpy.ops.wm.save_as_mainfile(filepath=folder + "/monkey.blended")

# Meshes that Geometry Nodes turn into curves: bare ones on the left, which only the viewport draws (as in
# Blender), and ones with a body on the right, which render too. With a camera above them and a light.
bpy.ops.wm.read_homefile(app_template="")
for name, x in (("Bare", -2.5), ("Body", 2.5)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=2.0, location=(x, 0, 0))
    bpy.context.object.name = name
    tree = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    tree.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    kinds = ['NodeGroupInput', 'GeometryNodeMeshToCurve', 'NodeGroupOutput']
    if name == "Body":
        kinds.insert(2, 'GeometryNodeCurveToMesh')
    nodes = [tree.nodes.new(kind) for kind in kinds]
    for a, b in zip(nodes, nodes[1:]):
        tree.links.new(a.outputs[0], b.inputs[0])
    if name == "Body":
        circle = tree.nodes.new('GeometryNodeCurvePrimitiveCircle')
        circle.inputs["Radius"].default_value = 0.1
        tree.links.new(circle.outputs[0], nodes[2].inputs[1])
    bpy.context.object.modifiers.new("Curves", 'NODES').node_group = tree
bpy.ops.object.camera_add(location=(0, 0, 14), rotation=(0, 0, 0))
bpy.context.scene.camera = bpy.context.object
bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
bpy.context.object.data.energy = 5
render = bpy.context.scene.render
render.resolution_x, render.resolution_y = 320, 240
bpy.ops.wm.save_as_mainfile(filepath=folder + "/curves.blended")
"""


def make_files(executable, out):
    folder = os.path.join(out, "files")
    os.makedirs(folder, exist_ok=True)
    script = os.path.join(folder, "make.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(MAKE_FILES)
    subprocess.run([executable, "--background", "--factory-startup", "--python-exit-code", "1", "--python", script,
                    "--", folder], check=True, stdout=subprocess.DEVNULL, env={**os.environ, "HOME": folder})
    return folder


# --------------------------------------------------------------------------------------------------
# What a person looks at.

def cards(path, rect):
    """The launcher's doors in a picture, from top to bottom and left to right: their middles."""
    from PIL import Image
    image = Image.open(path).convert("RGB")
    x0, y0, w, h = rect
    pixels = image.load()
    found = []
    y = y0
    while y < y0 + h:
        row, x = [], x0
        while x < x0 + w:
            start = x
            while x < x0 + w and pixels[x, y] in {(0x2C,) * 3, (0x38,) * 3}:
                x += 1
            if x - start >= 24:
                row.append((start, x))
            x += 1
        if row:
            bottom = y
            while bottom < y0 + h and pixels[row[0][0] + 9, bottom] in {(0x2C,) * 3, (0x38,) * 3}:
                bottom += 1
            if bottom - y >= 20:
                found.append(((bottom + y) // 2, row))
                y = bottom + 4
                continue
        y += 1
    return found


def has_color(path, rect, color):
    from PIL import Image
    x, y, w, h = rect
    colors = Image.open(path).convert("RGB").crop((x, y, x + w, y + h)).getcolors(1 << 24)
    if color is None:  # Anything bright.
        return sum(count for count, value in colors if min(value) > 150)
    return sum(count for count, value in colors if all(abs(a - b) <= 3 for a, b in zip(value, color)))


def launcher_rect(app, window=0):
    win = app.state()["windows"][window]
    for area in win["areas"]:
        if "LAUNCHER" in area["ui"] or "LAUNCHER" in area["type"]:
            x, y, w, h = area["regions"]["WINDOW"]
            wx, wy, _w, wh = win["rect"]
            return wx + x, SCREEN[1] - (wy + y + h), w, h
    raise Failed("no launcher (areas: {})".format([area["ui"] for area in win["areas"]]))


def on_launcher(state, window=0):
    return any("LAUNCHER" in area["ui"] or "LAUNCHER" in area["type"] for area in state["windows"][window]["areas"])


def on(area_type, window=0):
    return lambda s: any(area["type"] == area_type for area in s["windows"][window]["areas"])


ORANGE = (255, 127, 0)


# --------------------------------------------------------------------------------------------------
# The cases.

def case_launcher(app, _files):
    """First start: the empty launcher, and every door opens its editor."""
    doors = (
        ['VIEW_3D'] + ['VIEW_3D'] * 3 + ['VIEW_3D'] * 6 + ['VIEW_3D'] * 3 + ['FILE_BROWSER'] + ['IMAGE_EDITOR'] * 3 +
        ['SEQUENCE_EDITOR'] * 6 + ['NODE_EDITOR'] * 3 + ['SEQUENCE_EDITOR'] * 2)
    rect = launcher_rect(app)
    picture = app.picture("first-start")
    if has_color(picture, rect, ORANGE):
        raise Failed("an empty project has a dot in the launcher")
    print("  ok: no section has a dot", flush=True)
    count = 0
    for index, editor in enumerate(doors):
        rect = launcher_rect(app)
        app.tool("mousemove", rect[0] + rect[2] - 60, rect[1] + rect[3] // 2)
        post = index >= 17
        for _ in range(12):
            app.tool("click", 5 if post else 4)
        rows = cards(app.picture("launcher"), rect)
        places = [((a + b) // 2, y) for y, row in rows for a, b in row]
        x, y = places[index - len(doors)] if post else places[index]
        app.tool("mousemove", x, y)
        app.tool("click", 1)
        app.wait(on(editor), "door {} opens {}".format(index + 1, editor))
        time.sleep(0.3)
        app.picture("door-{}".format(index + 1))
        app.move(*app.middle(editor))
        app.keys("ctrl+alt+Home")
        app.wait(on_launcher, "and Ctrl+Alt+Home goes back")
        count += 1
    app.quit()


def case_open(app, files):
    """File > Open of a legacy file from the launcher, then work in it; open again, save, reopen."""
    app.move(640, 400)
    app.open_file(LEGACY_BLEND)
    app.wait(on('VIEW_3D'), "it goes to the 3D view")
    app.picture("legacy")
    app.move(*app.middle())
    app.keys("ctrl+z")
    before = app.state()["objects"]["Cube"][1]
    app.keys("g", "x", "2", "Return")
    app.wait(lambda s: s["objects"]["Cube"][1] != before, "G moves the cube")
    app.keys("ctrl+z")
    app.wait(lambda s: s["objects"]["Cube"][1] == before, "Ctrl+Z puts it back")
    app.keys("ctrl+shift+z")
    state = app.wait(lambda s: s["objects"]["Cube"][1] != before, "Ctrl+Shift+Z moves it again")
    moved = state["objects"]["Cube"][1]
    path = os.path.join(app.temp, "moved.blended")
    app.keys("ctrl+shift+s")
    state = app.wait(lambda s: len(s["windows"]) == 2, "Save As opens")
    app.choose(state, path)
    app.wait(lambda s: s["file"] == path and not s["dirty"], "saved")
    app.move(*app.middle())
    app.open_file(os.path.join(files, "timeline.blended"))
    app.wait(lambda s: s["file"].endswith("timeline.blended") and "Cube" not in s["objects"], "another file")
    app.move(640, 400)
    app.open_file(path)
    app.wait(lambda s: s["objects"]["Cube"][1] == moved, "reopened with the change")
    app.picture("reopened")
    app.quit()


def case_timeline(app, files):
    """A project with only a timeline opens in the sequencer, and the sequencer shows the scene that has strips."""
    app.move(640, 400)
    app.open_file(os.path.join(files, "timeline.blended"))
    app.wait(on('SEQUENCE_EDITOR'), "it goes to the sequencer")
    app.wait(lambda s: s["windows"][0]["timeline"] == ["Scene", ["Color"]], "with its strip")
    app.picture("timeline")
    app.open_file(os.path.join(files, "cut.blended"))
    app.wait(on('SEQUENCE_EDITOR'), "the next file opens in the sequencer that's already there")
    app.wait(lambda s: s["windows"][0]["timeline"] == ["Cut", ["Credits"]], "with the strip of its second scene")
    app.picture("another-timeline")
    app.open_file(os.path.join(files, "monkey.blended"))
    app.wait(lambda s: s["windows"][0]["timeline"] in (None, ["Scene", []]), "and one without strips shows none")
    app.picture("no-timeline")
    app.quit()


def menu(app, title_x, *keys):
    """A menu of the top bar, then its entries by the first letters typed or by arrow keys."""
    app.press(title_x, 13)
    time.sleep(0.4)
    app.picture("menu")
    app.keys(*keys)


# Places for `press`.
WINDOW_MENU_X = 177
KEYMAP_TAB = 36, 362
SELECT_WITH_RIGHT = 729, 101
OPEN_BUTTON = (-209, -21) if WINDOWS else (-69, -21)  # On Windows, Cancel is the one on the right.


def case_two_windows(app, files):
    """Window > New Window: File > Open in the first, then work in the second."""
    app.move(640, 400)
    app.open_file(LEGACY_BLEND)
    menu(app, WINDOW_MENU_X, "Down", "Return")
    state = app.wait(lambda s: len(s["windows"]) == 2, "a second window")
    if state["windows"][1]["main"]:
        raise Failed("that was New Main Window")
    time.sleep(1.0)
    app.picture("two-windows")
    app.click(640, 14, 0)
    app.move(640, 700, 0)
    app.open_file(os.path.join(files, "monkey.blended"), windows=2)
    app.wait(lambda s: all(w["scene_objects"] == ["Suzanne"] for w in s["windows"]), "both show the new file")
    app.picture("both-new")
    if not WINDOWS:  # There the second window stays in front, and Alt+Tab can bring up a window of another program.
        app.keys("alt+Tab")
    second = 1
    app.click(*app.middle(window=second), second)
    app.wait(lambda s: s["selected"] == ["Suzanne"], "a click in the second window selects")
    turned = app.state()["windows"][second]["areas"][0]["distance"]
    x, y = app.middle(window=second)
    app.move(x, y, second)
    app.tool("mousedown", 2)
    app.move(x + 120, y + 60, second)
    app.tool("mouseup", 2)
    app.wait(lambda s: s["windows"][second]["areas"][0]["distance"] != turned, "it orbits")
    app.keys("Tab")
    app.wait(lambda s: s["windows"][second]["mode"] == 'EDIT', "Tab goes to edit mode")
    app.keys("Tab")
    app.wait(lambda s: s["windows"][second]["mode"] == 'OBJECT', "and back")
    app.keys("ctrl+z", "ctrl+z")
    time.sleep(1.0)
    app.picture("second-used")
    app.quit()


def case_screen_properties(app, files):
    """New Main Window copies a screen that has custom properties; the copy goes, and both quit."""
    app.move(640, 400)
    app.open_file(os.path.join(files, "monkey.blended"))
    menu(app, WINDOW_MENU_X, "Down", "Down", "Return")
    state = app.wait(lambda s: len(s["windows"]) == 2 and s["windows"][1]["main"], "a second main window")
    if [w["note"] for w in state["windows"]] != ["from the test"] * 2:
        raise Failed("the screens' custom properties are {}".format([w["note"] for w in state["windows"]]))
    print("  ok: both screens have the custom property", flush=True)
    time.sleep(1.0)
    app.picture("two-main-windows")
    app.keys("alt+F4")
    app.wait(lambda s: len(s["windows"]) == 1, "the new one closed")
    app.click(*app.middle())
    app.keys("g", "2", "Return", "ctrl+z")
    time.sleep(0.5)
    app.quit()


def case_objects(app, _files):
    """Add > Text and type, duplicate; Add > Lattice; undo and redo; New Main Window, undo with both open."""
    app.move(640, 400)
    app.open_file(LEGACY_BLEND)
    app.move(*app.middle())
    app.keys("shift+a")
    time.sleep(0.4)
    app.write("text")
    time.sleep(0.3)
    app.picture("add")
    app.keys("Return")
    app.wait(lambda s: "Text" in s["objects"], "Add > Text")
    app.keys("Tab")
    app.wait(lambda s: s["windows"][0]["mode"] == 'EDIT', "edit mode")
    app.write("Hi")
    app.keys("Tab")
    app.wait(lambda s: s["texts"]["Text"] == "TextHi", "typed")
    app.keys("shift+d", "Return")
    app.wait(lambda s: "Text.001" in s["objects"], "duplicated")
    app.keys("ctrl+z")
    app.wait(lambda s: "Text.001" not in s["objects"], "Ctrl+Z")
    app.keys("ctrl+shift+z")
    app.wait(lambda s: s["texts"].get("Text.001") == "TextHi", "Ctrl+Shift+Z")
    app.keys("ctrl+c", "ctrl+v")
    app.wait(lambda s: len(s["objects"]) == 6, "copied and pasted")
    app.keys("ctrl+z")
    app.wait(lambda s: len(s["objects"]) == 5, "and undone")
    app.keys("shift+a")
    time.sleep(0.4)
    app.write("lattice")
    time.sleep(0.3)
    app.keys("Return")
    app.wait(lambda s: "Lattice" in s["objects"], "Add > Lattice")
    app.keys("g", "2", "Return", "ctrl+z", "ctrl+z")
    app.wait(lambda s: "Lattice" not in s["objects"], "undone")
    app.keys("ctrl+shift+z")
    app.wait(lambda s: "Lattice" in s["objects"], "and back")
    app.picture("objects")
    menu(app, WINDOW_MENU_X, "Down", "Down", "Return")
    app.wait(lambda s: len(s["windows"]) == 2 and s["windows"][1]["main"], "a second main window")
    time.sleep(1.0)
    app.picture("two-main-windows")
    app.move(640, 700, 0)
    app.click(640, 700, 0)
    app.keys("ctrl+z", "ctrl+z")
    time.sleep(1.0)
    app.keys("ctrl+shift+z")
    time.sleep(0.5)
    app.picture("undone")
    app.quit()


def case_dialogs(app, _files):
    """Preferences and the render window open and close; the names and the status bar are right."""
    app.move(640, 400)
    app.open_file(LEGACY_BLEND)
    app.picture("status-bar")
    app.move(*app.middle())
    app.keys("ctrl+comma")
    state = app.wait(lambda s: len(s["windows"]) == 2 and on('PREFERENCES', 1)(s), "Preferences")
    time.sleep(0.7)
    app.picture("preferences")
    app.move(state["windows"][1]["rect"][2] // 2, 200, 1)
    app.keys("alt+F4")
    app.wait(lambda s: len(s["windows"]) == 1, "Preferences closed")
    app.click(*app.middle())
    app.keys("F12")
    app.wait(lambda s: len(s["windows"]) == 2 and on('IMAGE_EDITOR', 1)(s), "the render window", 60)
    app.wait(lambda s: not s["rendering"], "rendered", 200)
    time.sleep(1.0)
    app.picture("render")
    names = app.window_names()
    if "Blended Render" not in names:
        raise Failed("the render window is called " + names)
    print("  ok: it is called Blended Render", flush=True)
    app.keys("alt+F4")
    app.wait(lambda s: len(s["windows"]) == 1, "the render window closed")
    app.click(*app.middle())
    app.keys("ctrl+z")
    app.quit()


def case_preferences(app, _files):
    """A keymap setting marks Preferences as changed, quitting saves them, and the next start has them."""
    app.move(640, 400)
    if app.state()["preferences_dirty"]:
        raise Failed("Preferences count as changed before anything was changed")
    app.keys("ctrl+comma")
    app.wait(lambda s: len(s["windows"]) == 2 and on('PREFERENCES', 1)(s), "Preferences")
    time.sleep(0.7)
    app.press(*KEYMAP_TAB, 1)
    time.sleep(0.7)
    app.picture("keymap")
    app.press(*SELECT_WITH_RIGHT, 1)
    app.wait(lambda s: s["select_with"] == 'RIGHT', "Select with the right button")
    app.wait(lambda s: s["preferences_dirty"], "Preferences count as changed")
    app.picture("keymap-changed")
    app.quit()
    again = Blended(app.executable, app.out, "again", factory=False, home=app.home)
    try:
        again.wait(lambda s: s["select_with"] == 'RIGHT', "the next start has it")
        again.quit()
    finally:
        again.close()


case_preferences.factory = False


def case_curves(app, files):
    """A mesh that Geometry Nodes turn into curves: drawn and rendered."""
    app.move(640, 400)
    app.open_file(os.path.join(files, "curves.blended"))
    app.wait(on('VIEW_3D'), "it goes to the 3D view")
    app.move(*app.middle())
    app.keys("Home")
    time.sleep(1.5)
    app.picture("viewport")
    app.keys("F12")
    app.wait(lambda s: len(s["windows"]) == 2, "the render window", 60)
    app.wait(lambda s: not s["rendering"], "rendered", 120)
    time.sleep(1.0)
    x, y, w, h = app.state()["windows"][1]["rect"]
    rect = x, SCREEN[1] - (y + h), w, h - 60
    half = rect[0] + w // 2, rect[1] + 60, w // 2, h - 60
    if has_color(app.picture("render"), half, None) < 100:
        raise Failed("the curves with a body are not in the render")
    print("  ok: the curves with a body are in the render", flush=True)
    app.keys("alt+F4")
    app.wait(lambda s: len(s["windows"]) == 1, "closed")
    app.quit()


def switch_editor(app, key):
    app.move(*app.middle(app.state()["windows"][0]["areas"][0]["type"]))
    app.keys(key)


def outliner_view(app, name):
    """The Outliner's display mode, by its menu in the header (the second one from the left) and first letter."""
    app.press(60, 38)
    time.sleep(0.5)
    app.picture("menu")
    app.keys(name[0].lower())
    app.move(*app.middle('OUTLINER'))
    time.sleep(0.8)
    return app.picture("outliner-" + name.lower().replace(" ", "-"))


def case_outliner(app, _files):
    """The Outliner shows the file and the unused data, texts and lattices included."""
    app.move(640, 400)
    app.open_file(LEGACY_BLEND)
    app.move(*app.middle())
    for name in ("text", "lattice"):
        app.keys("shift+a")
        time.sleep(0.4)
        app.write(name)
        time.sleep(0.3)
        app.keys("Return")
        time.sleep(0.5)
    app.wait(lambda s: {"Text", "Lattice"} <= set(s["objects"]), "a text and a lattice")
    app.keys("Delete")
    app.wait(lambda s: "Lattice" not in s["objects"], "the lattice is deleted")
    switch_editor(app, "shift+F9")
    app.wait(on('OUTLINER'), "Shift+F9 opens the Outliner")
    time.sleep(0.5)
    app.picture("outliner")
    outliner_view(app, "Blended File")
    outliner_view(app, "Unused Data")
    app.keys("ctrl+z")
    app.wait(lambda s: "Lattice" in s["objects"], "Ctrl+Z brings the lattice back")
    app.picture("lattice-back")
    app.quit()


def case_two_programs(app, _files):
    """A second Blended starts next to the first one and works; both quit."""
    second = subprocess.Popen(
        [app.process.args[0], "--factory-startup", "--window-geometry", "300", "50", "900", "600", LEGACY_BLEND],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=app.env, cwd=app.temp)
    try:
        end = time.time() + 90
        while True:
            time.sleep(3.0)
            path = app.picture("two-programs")
            if second.poll() is not None:
                raise Failed("the second one is gone (exit code {})".format(second.returncode))
            # Its cube, in the middle of its window.
            if has_color(path, (700, SCREEN[1] - 400, 100, 100), None) > 1000:
                break
            if time.time() > end:
                raise Failed("the second one doesn't draw its file")
        print("  ok: the second one shows its file", flush=True)
        app.tool("mousemove", 750, 500)
        app.keys("ctrl+q")
        if second.wait(20) != 0:
            raise Failed("the second one quit with exit code {}".format(second.returncode))
        print("  ok: the second one quit", flush=True)
    finally:
        if second.poll() is None:
            second.kill()
    app.click(900, 60)
    app.quit()


CASES = {name[5:]: function for name, function in list(globals().items()) if name.startswith("case_")}


def main():
    global LEGACY_BLEND, SCREEN, desk
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("executable")
    parser.add_argument("--cases", default=",".join(CASES))
    parser.add_argument("--out", default="blended_window_test")
    parser.add_argument("--legacy", default=LEGACY_BLEND, help="a legacy .blend to open, startup.blend by default")
    args = parser.parse_args()
    if WINDOWS:
        import blended_windows_desk as desk
        SCREEN = desk.screen_size()
        desk.clear()
    for tool in () if WINDOWS else ("Xvfb", "openbox", "xdotool", "import"):
        if not shutil.which(tool):
            sys.exit("{} is missing".format(tool))
    # Without this, six cases fail as if Blended couldn't open the file.
    LEGACY_BLEND = os.path.abspath(args.legacy)
    with open(LEGACY_BLEND, "rb") as fh:
        if fh.read(20).startswith(b"version https://git"):
            sys.exit("{} is only a Git LFS pointer: run `git lfs pull`, or give a real one with --legacy".format(LEGACY_BLEND))
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    executable = os.path.abspath(args.executable)
    files = make_files(executable, out)
    failed = []
    for name in args.cases.split(","):
        print("{}: {}".format(name, CASES[name].__doc__), flush=True)
        shutil.rmtree(os.path.join(out, name), ignore_errors=True)
        app = None
        try:
            app = Blended(executable, out, name, factory=getattr(CASES[name], "factory", True))
            CASES[name](app, files)
            print("PASSED " + name, flush=True)
        except (Failed, OSError, LookupError) as ex:
            print("FAILED {}: {}".format(name, ex if isinstance(ex, Failed) else repr(ex)), flush=True)
            failed.append(name)
        finally:
            if app:
                app.close()
    print("{} of {} cases passed, pictures in {}".format(
        len(args.cases.split(",")) - len(failed), len(args.cases.split(",")), out))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if "--watch" in sys.argv:
        watch(sys.argv[-1])
    else:
        main()
