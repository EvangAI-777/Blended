#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Fast source checks for Blended, run on every pull request (`.github/workflows/checks.yml`).

Each check targets a class of bug that once shipped in a Windows build and was only found on
hardware (docs/runtime-audit.md, Category D). None of them needs a build:

- Python syntax in the shipped scripts. A single `SyntaxError` in `bl_ui` crashed build 109.
- Allocation of a deregistered ID type through `BKE_libblock_alloc` / `BKE_id_new`. Without
  `IDTypeInfo` the allocation returns null and the caller dereferences it (Scar 10).
- `bpy.types` references to RNA types removed with their ID type. `bpy.types.MetaBall` stopped
  Cycles from registering in build 110.
- Operators that went with their ID type, still named in a shortcut, a menu or a script. The metaball
  and paint-curve shortcuts stayed in both keymaps until December 2026, and warned at every start.
- Lists that `bpy.data` no longer has, still used by a script that Blended ships. SVG import and Rigify's
  spline rigs stopped at `bpy.data.curves` until December 2026.
- `LISTBASE_FOREACH` outside `listbase.cc`, where it is a file-local macro. It broke the
  build 104 compile (Scar 24).
- The Codex Standard in `CLAUDE.md`: all steps are there, with the same words as in Fun-Innovation and
  Possibility. It reads only this repository's own copy: every repository works on its own.
- Modifiers with code of their own for saving: they have to write themselves (Scar 29).
- The version, and every place that repeats it (`tools/blended_version.py`). In December 2026 one line in
  BLENDED.md still said 0.7.0.

Usage: python3 tools/check_blended.py   (from the repository root; exit code 1 on any failure)
"""

import ast
import hashlib
import os
import re
import sys

import blended_version

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))

PYTHON_DIRS = (
    "scripts",
    os.path.join("intern", "cycles", "blender", "addon"),
    os.path.join("tests", "python"),
)

# `#define ID_*` codes in DNA_ID_enums.h that are not ID types at all.
NON_ID_CODES = {
    "ID_LINK_PLACEHOLDER", "ID_SCRN", "ID_SEQ", "ID_CO", "ID_PO", "ID_NLA", "ID_FLUIDSIM",
}

# RNA types removed together with their ID type (BLENDED.md §10).
REMOVED_RNA_TYPES = ("MetaBall", "Speaker", "PaintCurve", "CacheFile")

# Lists that `bpy.data` lost with the ID types of 0.2.0-0.5.0
REMOVED_DATA_LISTS = (
    "annotations", "brushes", "cache_files", "curves", "fonts", "lattices", "lightprobes", "linestyles", "masks",
    "metaballs", "paint_curves", "palettes", "particles", "speakers", "textures", "workspaces",
)

# Operators that are gone with those types.
REMOVED_OPERATORS = (
    r"mball\.(?!blend\b)\w+", r"paintcurve\.\w+", r"cachefile\.\w+", r"nla\.soundclip_add", r"object\.metaball_add",
    r"object\.speaker_add", r"texture\.new",
    r"object\.particle_system_(?:add|remove)", r"particle\.particle_system_remove_all",
)

SOURCE_EXTENSIONS = (".c", ".cc", ".cpp", ".h", ".hh")


def read(path):
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        return fh.read()


def walk(subdir, extensions):
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, subdir)):
        dirnames[:] = [d for d in dirnames if d not in {"__pycache__", ".git"}]
        for name in sorted(filenames):
            if name.endswith(extensions):
                yield os.path.join(dirpath, name)


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def strip_c_comments(text):
    """Blank out comments, keeping newlines so line numbers stay right."""
    def blank(match):
        return re.sub(r"[^\n]", " ", match.group(0))
    pattern = r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\""
    return re.sub(pattern, lambda m: m.group(0) if m.group(0).startswith('"') else blank(m), text,
                  flags=re.DOTALL)


def check_python_syntax():
    errors = []
    for subdir in PYTHON_DIRS:
        for path in walk(subdir, (".py",)):
            try:
                compile(read(path), path, "exec", dont_inherit=True)
            except SyntaxError as ex:
                errors.append("{}:{}: SyntaxError: {}".format(rel(path), ex.lineno, ex.msg))
    return errors


def deregistered_id_codes():
    registered = set(re.findall(
        r"INIT_TYPE\((ID_[A-Z_]+)\)",
        read(os.path.join(ROOT, "source", "blender", "blenkernel", "intern", "idtype.cc"))))
    defined = set(re.findall(
        r"^#define (ID_[A-Z_]+) MAKE_ID2",
        read(os.path.join(ROOT, "source", "blender", "makesdna", "DNA_ID_enums.h")),
        flags=re.MULTILINE))
    if not registered or not defined:
        raise RuntimeError("could not read the ID type registry (idtype.cc / DNA_ID_enums.h)")
    return sorted(defined - registered - NON_ID_CODES)


def check_deregistered_allocation():
    codes = deregistered_id_codes()
    pattern = re.compile(
        r"\b(BKE_libblock_alloc(?:_in_lib)?|BKE_id_new(?:_nomain)?)\s*(?:<[^>]*>)?\s*\(([^;]*?)\)\s*;",
        flags=re.DOTALL)
    code_pattern = re.compile(r"\b(" + "|".join(codes) + r")\b")
    errors = []
    for path in walk("source", SOURCE_EXTENSIONS):
        text = strip_c_comments(read(path))
        for match in pattern.finditer(text):
            code = code_pattern.search(match.group(2))
            if code:
                errors.append("{}:{}: {} with deregistered {} (no IDTypeInfo, returns null; "
                              "use the Scar 10 manual allocation)".format(
                                  rel(path), line_of(text, match.start()), match.group(1),
                                  code.group(1)))
    return errors


def check_removed_rna_types():
    pattern = re.compile(r"\bbpy\.types\.(" + "|".join(REMOVED_RNA_TYPES) + r")\b")
    errors = []
    for subdir in PYTHON_DIRS:
        for path in walk(subdir, (".py",)):
            text = read(path)
            for match in pattern.finditer(text):
                errors.append("{}:{}: bpy.types.{} no longer exists (removed ID type)".format(
                    rel(path), line_of(text, match.start()), match.group(1)))
    return errors


def check_removed_operators():
    pattern = re.compile(r"(?:bpy\.ops\.|[\"'])(" + "|".join(REMOVED_OPERATORS) + r")\b")
    in_source = re.compile(r"\"(" + "|".join(REMOVED_OPERATORS) + r")\"")
    errors = []
    for subdir in PYTHON_DIRS + ("tests", "tools"):
        for path in walk(subdir, (".py",)):
            # Its own list, the generated map of links into Blender's manual, and the test whose files are
            # written by a real Blender, with Blender's operators
            if rel(path) in {
                    "tools/check_blended.py", "scripts/modules/_rna_manual_reference.py",
                    "tests/python/blended_import_test.py"}:
                continue
            text = read(path)
            for match in pattern.finditer(text):
                errors.append("{}:{}: {} no longer exists (removed with its ID type)".format(
                    rel(path), line_of(text, match.start()), match.group(1)))
    # Buttons in C++ name them as text
    for path in walk("source/blender", (".cc", ".hh")):
        text = read(path)
        for match in in_source.finditer(text):
            errors.append("{}:{}: {} no longer exists (removed with its ID type)".format(
                rel(path), line_of(text, match.start()), match.group(1)))
    return errors


def check_removed_data_lists():
    errors = []
    for path in walk("scripts", (".py",)):
        try:
            tree = ast.parse(read(path))
        except SyntaxError:
            continue  # `check_python_syntax` reports it
        for node in ast.walk(tree):
            if (
                    isinstance(node, ast.Attribute) and node.attr in REMOVED_DATA_LISTS and
                    isinstance(node.value, ast.Attribute) and node.value.attr == "data" and
                    isinstance(node.value.value, ast.Name) and node.value.value.id == "bpy"
            ):
                errors.append("{}:{}: bpy.data.{} does not exist in Blended; for curves, surfaces and text use "
                              "bpy_extras.object_utils.curve_data_new".format(rel(path), node.lineno, node.attr))
    return errors


def check_listbase_foreach():
    allowed = "source/blender/blenlib/intern/listbase.cc"
    pattern = re.compile(r"\bLISTBASE_FOREACH\w*\s*\(")
    errors = []
    for path in walk("source", SOURCE_EXTENSIONS):
        if rel(path) == allowed:
            continue
        text = strip_c_comments(read(path))
        for match in pattern.finditer(text):
            errors.append("{}:{}: LISTBASE_FOREACH is file-local to listbase.cc; "
                          "use an explicit for loop".format(rel(path), line_of(text, match.start())))
    return errors


# The same in all three repositories. When the standard changes, change it in all three, and this too.
CODEX_STANDARD_FINGERPRINT = "c1e1f4bc3b26ca3b"


def check_modifiers_write_themselves():
    """A modifier with its own `blend_write` has to write its own struct in there, nobody else does (Scar 29)."""
    errors = []
    for path in walk("source/blender/modifiers/intern", (".cc",)):
        text = read(path)
        if "static void blend_write(" not in text:
            continue
        start = text.index("static void blend_write(")
        body = text[start:text.index("\n}\n", start)]
        if not re.search(r"write_struct(?:_at_address)?(?:<\w+>)?\(\s*\w*md\s*[,)]", body):
            errors.append("{}:{}: blend_write doesn't write the modifier itself, so saving loses it".format(
                rel(path), line_of(text, start)))
    return errors


def check_codex_standard():
    text = read(os.path.join(ROOT, "CLAUDE.md"))
    start, end = "<!-- codex-standard:start", "<!-- codex-standard:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        return ["CLAUDE.md: the start or the end of the Codex Standard is missing"]
    standard = text[text.index(start):text.index(end)]
    errors = ["CLAUDE.md: step {} of the Codex Standard is missing".format(step)
              for step in range(9) if "\n### {}. ".format(step) not in standard]
    # The other two write Charlie where Blended writes Charles.
    words = " ".join(standard.replace("Charles", "Charlie").split())
    found = hashlib.sha256(words.encode("utf-8")).hexdigest()[:16]
    if found != CODEX_STANDARD_FINGERPRINT:
        errors.append("CLAUDE.md: the Codex Standard changed here. Change Fun-Innovation and Possibility, too, "
                      "and put {} into the check of each".format(found))
    # What belongs to it: Blended's part, the box in the template, and what Codex reads by itself.
    for path, words in (
        ("CLAUDE.md", "### The Codex Standard in Blended"),
        (".github/pull_request_template.md", "- [ ] The Codex Standard in `CLAUDE.md` was followed, steps 0 to 8"),
        (".claude/rules/code.md", "steps 2 and 3 of the Codex Standard"),
        (".claude/rules/docs.md", "(Codex Standard, step 4)"),
        ("AGENTS.md", "Claude follows the Codex Standard in `CLAUDE.md` for every change, steps 0 to 8"),
    ):
        full = os.path.join(ROOT, path)
        if not os.path.exists(full) or words not in read(full):
            errors.append("{}: what it says about the Codex Standard is missing: {!r}".format(path, words))
    return errors


CHECKS = (
    ("Python syntax", check_python_syntax),
    ("Deregistered ID allocation", check_deregistered_allocation),
    ("Removed RNA types", check_removed_rna_types),
    ("Removed operators", check_removed_operators),
    ("Removed bpy.data lists", check_removed_data_lists),
    ("LISTBASE_FOREACH outside listbase.cc", check_listbase_foreach),
    ("Modifiers write themselves", check_modifiers_write_themselves),
    ("Codex Standard in CLAUDE.md", check_codex_standard),
    ("Versions", blended_version.check),
)


def main():
    failed = False
    for name, check in CHECKS:
        errors = check()
        print("{}: {}".format(name, "FAIL" if errors else "ok"))
        for error in errors:
            print("  " + error)
        failed |= bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
