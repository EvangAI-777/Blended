#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 CHJ 3 Productions LLC
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Blended's version, and every place that repeats it.

    python3 tools/blended_version.py               checks all of them (check_blended.py runs this, too)
    python3 tools/blended_version.py 1.0.1-dev     sets a new version: the header and every place
    python3 tools/blended_version.py --tag v1.0.0  checks that a release tag fits (build-windows.yml, before the build)

The number lives in `BKE_blender_version.h`. While a version is in the making, the docs say `-dev` behind it; a release
has none. The check fails when a place is behind, when a version stands somewhere that isn't listed here, when the
CHANGELOG or a roadmap table doesn't know the version, and when two docs name different builds or commits for a layer.
The version of Blender underneath is checked the same way.
"""

import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
HEADER = "source/blender/blenkernel/BKE_blender_version.h"

# {v} is the version with its -dev, {n} is only the number. The first one decides about -dev.
PLACES = (
    ("CLAUDE.md", "**Current version:** Blended {v}"),
    ("BLENDED.md", "Current build: {v}"),
    ("BLENDED.md", "`Blended {n} · CHJ 3 Productions LLC`"),
    (".github/README.md", "Currently at {v}"),
    ("AGENTS.md", "Status: {v}"),
    ("CHANGELOG.md", "\n## Unreleased — {n}"),
    (".github/ISSUE_TEMPLATE/runtime_report.yml", "/ Blended {n}\""),
    ("docs/design/Branding.dc.html", "<strong>Version {n}</strong>"),
    ("docs/design/GitHub_Pages_Landing.dc.html", ">Blended {v}</p>"),
)
# {b} is the version of Blender that Blended is based on.
BLENDER_PLACES = (
    ("CLAUDE.md", "Blended is a fork of Blender {b} ("),
    ("AGENTS.md", "Blended is a fork of Blender {b} ("),
    ("BLENDED.md", "the whole {b} codebase"),
    ("CONTRIBUTING.md", "Blended is a fork of Blender {b} being"),
    ("docs/design/Branding.dc.html", "Based on Blender {b} ("),
    ("docs/design/GitHub_Pages_Landing.dc.html", "Based on Blender {b} · "),
    ("docs/design/README.md", "Based on Blender {b}"),
)
# The tables with a row for each version.
ROADMAPS = ("CLAUDE.md", "CHANGELOG.md", ".github/README.md")
# Lines about one version for good. They stay when the version moves on.
HISTORY = (
    ("docs/runtime-audit.md", "# Runtime Audit — Blended 1.0.0-dev"),
    ("docs/runtime-audit.md", "the status bar shows \"Blended 1.0.0\""),
)
# Records of what happened, where every version stays as written.
RECORDS = {"CHANGELOG.md", "docs/scars.md", "docs/wtf.md"}

NUMBER = r"\d+\.\d+\.\d+"
MENTION = re.compile(r"(?:\bBlended|\bVersion|\bStatus:|\bCurrently at|\bCurrent build:) (" + NUMBER + r")")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8", newline="") as fh:
        return fh.read()


def write(path, text):
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def pattern(place):
    """The place as a regular expression. Its one group is the version."""
    known = {
        "{v}": r"(" + NUMBER + r"(?:-dev)?)(?![\w.]*\d)", "{n}": r"(" + NUMBER + r")(?!\.?\d)",
        "{b}": r"(\d+\.\d+)(?!\.?\d)",
    }
    return re.compile("".join(known.get(part, re.escape(part)) for part in re.split(r"(\{[vnb]\})", place)))


def header_define(name):
    match = re.search(r"^#define " + name + r"[ \t]+(\d+)", read(HEADER), re.MULTILINE)
    if not match:
        raise RuntimeError("{}: {} is missing".format(HEADER, name))
    return int(match.group(1))


def current():
    """The number in the header, and the same as the docs should write it, with or without -dev."""
    number = ".".join(str(header_define("BLENDED_VERSION_" + part)) for part in ("MAJOR", "MINOR", "PATCH"))
    path, place = PLACES[0]
    match = pattern(place).search(read(path))
    return number, number + ("-dev" if match and match.group(1).endswith("-dev") else "")


def blender_version():
    return "{}.{}".format(*divmod(header_define("BLENDER_VERSION"), 100))


def expected():
    number, full = current()
    for path, place in PLACES:
        yield path, place, full if "{v}" in place else number
    for path, place in BLENDER_PLACES:
        yield path, place, blender_version()


def doc_files():
    for folder in (".", ".claude", ".github", "docs"):
        for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, folder)):
            if folder == ".":
                dirnames[:] = []
            for name in sorted(filenames):
                if name.endswith((".md", ".html", ".yml")):
                    yield os.path.relpath(os.path.join(dirpath, name), ROOT).replace(os.sep, "/")


def check_places():
    errors = []
    for path, place, version in expected():
        found = [match.group(1) for match in pattern(place).finditer(read(path))]
        if not found:
            errors.append("{}: {!r} isn't there any more".format(path, place.strip()))
        errors += ["{}: {!r} says {}, and it is {}".format(path, place.strip(), old, version)
                   for old in found if old != version]
    return errors


def check_new_places():
    errors = []
    for path in doc_files():
        if path in RECORDS:
            continue
        text = read(path)
        spans = [match.span() for name, place in PLACES if name == path for match in pattern(place).finditer(text)]
        spans += [match.span() for name, words in HISTORY if name == path
                  for match in re.finditer(re.escape(words), text)]
        for match in MENTION.finditer(text):
            if not any(start <= match.start(1) and match.end(1) <= end for start, end in spans):
                errors.append("{}:{}: {!r} isn't in tools/blended_version.py. Is it a place to keep current, or "
                              "history?".format(path, text.count("\n", 0, match.start()) + 1, match.group(0)))
    return errors


def check_roadmaps():
    """Every table has a row for the version, and all docs name the same build and commit for a finished one."""
    minor = current()[0].rsplit(".", 1)[0]
    errors, builds = [], {}
    for path in ROADMAPS + ("BLENDED.md",):
        text = read(path)
        if path in ROADMAPS and not re.search(r"^\| " + re.escape(minor) + r"\.[x\d]+\+? \|", text, re.MULTILINE):
            errors.append("{}: the roadmap table has no row for {}".format(path, minor))
        for row in re.finditer(
                r"^(?:\| (\d+\.\d+)\.[x\d]+\+? \||## (\d+\.\d+)\.\d+ — )[^\n]*?CI-complete \(([^)\n]*)\)|"
                r"(\d+\.\d+)\.\d+ (?:base: )?CI-complete \(([^)\n]*)\)", text, re.MULTILINE):
            version, details = row.group(1) or row.group(2) or row.group(4), row.group(3) or row.group(5)
            for kind, value in re.findall(r"(build|commit) `?(\w+)", details):
                builds.setdefault((version, kind), {}).setdefault(value, set()).add(path)
    for (version, kind), values in sorted(builds.items()):
        if len(values) > 1:
            errors.append("{}.x has more than one {}: {}".format(version, kind, "; ".join(
                "{} in {}".format(value, ", ".join(sorted(paths))) for value, paths in sorted(values.items()))))
    return errors


def check():
    return check_places() + check_new_places() + check_roadmaps()


def check_tag(tag):
    """v1.0.0 needs docs without -dev. Something like v1.0.0-rc1 is a pre-release, and fits while it's in the making."""
    number, full = current()
    match = re.fullmatch(r"v(" + NUMBER + r")(-[0-9A-Za-z.-]+)?", tag)
    if not match:
        return ["The tag {!r} isn't v<version>, such as v{}".format(tag, number)]
    if match.group(1) != number:
        return ["The tag is {}, and {} says {}".format(tag, HEADER, number)]
    if full != number and not match.group(2):
        return ["The tag is {}, and the docs still say {}. Run tools/blended_version.py {} and merge that first".format(
            tag, full, number)]
    return []


def update(version):
    number = version.removesuffix("-dev")
    text = read(HEADER)
    for part, value in zip(("MAJOR", "MINOR", "PATCH"), number.split(".")):
        text = re.sub(r"(#define BLENDED_VERSION_" + part + r"[ \t]+)\d+", r"\g<1>" + value, text)
    write(HEADER, text)
    path, place = PLACES[0]
    write(path, pattern(place).sub(lambda match: match.group(0).replace(match.group(1), version), read(path)))
    for path, place, new in expected():
        write(path, pattern(place).sub(lambda match: match.group(0).replace(match.group(1), new), read(path)))


def main(arguments):
    errors = []
    if len(arguments) == 2 and arguments[0] == "--tag":
        errors = check_tag(arguments[1])
    elif len(arguments) == 1 and re.fullmatch(NUMBER + r"(-dev)?", arguments[0]):
        update(arguments[0])
    elif arguments:
        print(__doc__)
        return 2
    errors += check()
    for error in errors:
        print(error)
    if not errors:
        print("Blended {}, based on Blender {}: the same everywhere".format(current()[1], blender_version()))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
