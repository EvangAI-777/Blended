#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Lists what a change took out of the interface although Blended still has it. Run it before opening a pull
request that removes something, and read every line: each one has to be gone on purpose.

PR #265 took out the texture panels, and two settings of fluid flow fields with them, because their code
sat right below. Nobody could reach them any more. Codex found it, and this list shows it in half a minute.

It looks at the settings (`layout.prop`) and operators (`layout.operator`) that `scripts/` showed before.

Usage: python3 tools/list_removed.py [base] [changed]   (`origin/main` and the files as they are now)
"""

import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
SETTING = re.compile(r'\.prop(?:_search|_enum|_menu_enum|_tabs_enum|_with_popover)?\(\s*([\w.]+),\s*"(\w+)"')
OPERATOR = re.compile(r'\.operator(?:_menu_enum|_enum)?\(\s*"([\w.]+)"')


def git(*arguments):
    result = subprocess.run(("git", *arguments), cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode not in (0, 1):
        sys.exit(result.stderr.strip())
    return result.stdout


def shown(text):
    """Every setting with the kind of data it belongs to, and every operator."""
    settings = {(owner.rsplit(".", 1)[-1], name) for owner, name in SETTING.findall(text)}
    return settings | {("operator", name) for name in OPERATOR.findall(text)}


def scripts(revision):
    """All lines of the interface, joined, so that calls over several lines are found, too."""
    where = (revision,) if revision else ()
    return git("grep", "-h", "", *where, "--", "scripts/startup/*.py", "scripts/addons_core/*.py", "scripts/modules/*.py")


def still_there(kind, name, revision):
    where = (revision,) if revision else ()
    if kind == "operator":
        prefix, _, rest = name.partition(".")
        words = ('"{}_OT_{}"'.format(prefix.upper(), rest), 'bl_idname = "{}"'.format(name))
    else:
        words = ('RNA_def_property(srna, "{}"'.format(name), "    {}: ".format(name))
    found = git("grep", "-lF", *(part for word in words for part in ("-e", word)), *where, "--", "source/blender", "scripts")
    return [path.split(":", 1)[-1] for path in found.splitlines()]


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    changed = sys.argv[2] if len(sys.argv) > 2 else None
    lines = []
    for kind, name in sorted(shown(scripts(base)) - shown(scripts(changed))):
        places = still_there(kind, name, changed)
        if places:
            lines.append("{:<40} {}".format(
                "{} {}".format(kind, name), ", ".join(os.path.basename(path) for path in places[:4])))
    print("\n".join(lines))
    print("{} settings and operators are out of the interface, but still in Blended".format(len(lines)))


if __name__ == "__main__":
    main()
