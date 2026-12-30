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
CHANGELOG or a roadmap table doesn't know the version, when a status line doesn't know the newest build, and when two docs name different builds or commits for a layer.
It opens every document and every script of Blended's own, and asks about each mention of the version in the making, so
a new place is noticed on the day it's written. A lower number without a word such as "Blended" or "Currently at" in
front is about a finished layer ("removed in 0.4.0") and stays.
The version of Blender underneath is checked the same way: its number is asked about wherever it stands, whatever the
words around it are.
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
)
# {b} is the version of Blender that Blended is based on.
BLENDER_PLACES = (
    ("CLAUDE.md", "Blended is a fork of Blender {b} ("),
    ("AGENTS.md", "Blended is a fork of Blender {b} ("),
    ("BLENDED.md", "the whole {b} codebase"),
    ("CONTRIBUTING.md", "Blended is a fork of Blender {b} being"),
)
# The tables with a row for each version.
# The line in each that says where the project stands. It names the newest build that the runtime audit has a result for.
STATUS = (("CLAUDE.md", "**Current version:**"), ("BLENDED.md", "**Status:**"), (".github/README.md", "Currently at "))
BUILD_RESULT = re.compile(r"^\*\*(?:CI-green in b|B)uild (\d+)", re.MULTILINE)
ROADMAPS = ("CLAUDE.md", "CHANGELOG.md", ".github/README.md")
# Lines about one version for good. They stay when the version moves on.
HISTORY = (
    ("docs/runtime-audit.md", "# Runtime Audit — Blended 1.0.0-dev"),
    ("docs/runtime-audit.md", "the status bar shows \"Blended 1.0.0\""),
    (".claude/skills/version-bump/SKILL.md", "tools/blended_version.py 1.0.1-dev"),
    (".claude/skills/version-bump/SKILL.md", "(1.0.1, 1.0.2, …)"),
    # What a build did with its folders then, and where the fork left Blender.
    ("docs/runtime-audit.md", "Blender Foundation\\Blender\\5.2"), ("docs/runtime-audit.md", "with any Blender 5.2 on the same"),
    ("docs/runtime-audit.md", "%\\Blended\\5.2"), ("docs/runtime-audit.md", ".config/blended/5.2"),
    ("docs/runtime-audit.md", "Application Support/Blended/5.2"),
    ("docs/upstream-sync.md", "upstream blender-v5.2-release"), ("docs/upstream-sync.md", "upstream/blender-v5.2-release"),
    ("docs/upstream-sync.md", "(2026-04-23, Blender 5.2 alpha)"), ("docs/upstream-sync.md", "`blender-v5.2-release`"),
    ("CLAUDE.md", "upstream 5.2 LTS fixes"),
    ("tests/python/blended_import_test.py", "marked as version 5.2.22"),
    ("BLENDED.md", "with files from Blender 5.2.0 and 4.5.18"), ("docs/upstream-sync.md", "Blender 5.2.0 leaks them, too"),
    ("docs/runtime-audit.md", "with files that Blender 5.2.0 and 4.5.18 wrote"),
    ("docs/runtime-audit.md", "Blender 5.2.0, a grid"), ("docs/runtime-audit.md", "24 files from Blender 5.2.0"),
    ("docs/runtime-audit.md", "Files from Blender 5.2.0 also"), ("docs/runtime-audit.md", "The status bar showed `5.2.0 a`"),
    ("docs/upstream-sync.md", "Upstream has released Blender 5.2.6 LTS"), ("docs/upstream-sync.md", "(up to 5.2.6, `7ff2de0b`)"),
    ("docs/upstream-sync.md", "(e.g., 5.2 to 5.3)"),
    # The Blender that writes the files for the import test.
    (".github/workflows/test-windows-build.yml", "key: blender-win-x64-5.2.0-4.5.18"),
    (".github/workflows/test-windows-build.yml", "fetch 5.2 5.2.0 "),
    (".github/workflows/test-windows-build.yml", "blender/blender-5.2.0-windows-x64/blender.exe"),
    (".github/workflows/test-windows-build.yml", "          blender/blender-5.2.0-windows-x64\n"),
    (".github/workflows/test-windows-build.yml", "Without one, Blender 5.2.0 itself crashes"),
    # A step of the Codex Standard, and not a version.
    ("CLAUDE.md", "- **5.2 Ordered lists:**"), (".claude/rules/docs.md", "- **5.2 Ordered lists:**"),
    # It quotes the design art, which is kept as it was exported.
    ("docs/design/README.md", "\"Based on Blender 5.2"),
)
# Lines about 1.0.0 as a goal, or about what happened in its builds. They stay as well, in every document.
MILESTONE = re.compile(
    r"Phase [12] of 1\.0\.0|1\.0\.0-dev(?:`?\)?)? (?:[Rr]untime [Aa]udit|session|builds|\(PR #|\(`)|1\.0\.0 (?:Phase 1|release tag|Release Plan)|"
    r"1\.0\.0 ships when|1\.0\.0 will be the first|[Pp](?:re|ost)-1\.0\.0|[Ff]rom 1\.0\.0 on|before 1\.0\.0|unknowns at 1\.0\.0|"
    r"since 1\.0\.0|reverses at 1\.0\.0-dev|LOCKED 1\.0\.0-dev|\| 1\.0\.0-dev \||^\| 1\.0\.0 \||[Aa] tag such as `v1\.0\.0", re.MULTILINE)
# Records of what happened, where every version stays as written. The design art (docs/design/*.html) isn't read either.
# Something that's left out comes in when it gets updated.
RECORDS = {"CHANGELOG.md", "docs/scars.md", "docs/wtf.md"}

# Where documents are, and where Blended's own scripts and sources stand between Blender's: those have "blended" in their path.
DOC_FOLDERS = (".", ".claude", ".github", "docs", "release/text")
OWN_FOLDERS = ("tools", "tests/python", "scripts/startup", "build_files/cmake/config", "release/bin", "release/freedesktop",
               "release/windows", "source/blender/editors/space_blended_launcher")
OWN_TOO = ("tools/compare_with_blender.py",)
TAG_WORKFLOW = ".github/workflows/build-windows.yml"

NUMBER = r"\d+\.\d+\.\d+"
COMPLETE = re.compile(r"CI-complete:?\*{0,2} (?:milestone )?\(?(?:[^)\n;.]*\b)?build (\d+)(?:, commit `(\w+)`)?")
MENTION = re.compile(r"(?:\bBlended|\bVersion|\bStatus:|\b[Cc]urrently(?: at)?|\bCurrent (?:build|version):|\b[Nn]ow at) v?(" + NUMBER + r")")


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


def files_in(folder):
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, folder)):
        dirnames[:] = [] if folder == "." else [name for name in dirnames if name != "__pycache__"]
        for name in sorted(filenames):
            yield os.path.relpath(os.path.join(dirpath, name), ROOT).replace(os.sep, "/")


def doc_files():
    for folder in DOC_FOLDERS:
        for path in files_in(folder):
            if path.endswith((".md", ".html", ".yml", ".txt")) and not (path.startswith("docs/design/") and path.endswith(".html")):
                yield path
    for folder in OWN_FOLDERS:
        for path in files_in(folder):
            if ("blended" in path or path in OWN_TOO) and path != "tools/blended_version.py" and not path.endswith((".ico", ".png")):
                yield path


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
        spans = [match.span() for name, place in PLACES + BLENDER_PLACES if name == path for match in pattern(place).finditer(text)]
        spans += [match.span() for name, words in HISTORY if name == path
                  for match in re.finditer(re.escape(words), text)]
        spans += [match.span() for match in MILESTONE.finditer(text)]
        mentions = {match.start(1): match for match in MENTION.finditer(text)}
        for match in re.finditer(r"(?<![\w.])v?(" + re.escape(current()[0]) + r")(?![\w.]*\d)", text):
            mentions.setdefault(match.start(1), match)
        for match in re.finditer(r"(?<![\d.])(" + re.escape(blender_version()) + r")(?!\d)(?!\.\d+\.)", text):
            mentions.setdefault(match.start(1), match)
        for _, match in sorted(mentions.items()):
            if not any(start <= match.start(1) and match.end(1) <= end for start, end in spans):
                errors.append("{}:{}: {!r} isn't in tools/blended_version.py. Is it a place to keep current, or "
                              "history?".format(path, text.count("\n", 0, match.start()) + 1, match.group(0)))
    return errors


def check_roadmaps():
    """Every table has a row for the version, and all docs name the same build and commit for a finished one."""
    minor = current()[0].rsplit(".", 1)[0]
    errors, builds = [], {}
    for path in ROADMAPS:
        if not re.search(r"^\| " + re.escape(minor) + r"\.[x\d]+\+? \|", read(path), re.MULTILINE):
            errors.append("{}: the roadmap table has no row for {}".format(path, minor))
    for path in doc_files():
        text = read(path)
        if path in RECORDS - set(ROADMAPS):
            continue
        for match in COMPLETE.finditer(text):
            # The layer stands right in front (0.9.0 base: CI-complete), on the same line (0.9.x), or in the last heading with a version.
            line = text[text.rfind("\n", 0, match.start()) + 1:match.start()]
            heading = re.findall(r"^#{2,4} \d+\.\d+\.\d+ — ", text[:match.start()], re.MULTILINE)[-1:]
            layer = (re.search(r"(\d+\.\d+)\.\d+(?: base:)? $", line) or re.search(r".*\b(\d+\.\d+)\.x\b", line)
                     or re.match(r"#+ (\d+\.\d+)\.\d+ — ", "".join(heading)))
            if not layer:
                errors.append("{}:{}: {!r} doesn't say for which layer".format(
                    path, text.count("\n", 0, match.start()) + 1, match.group(0)))
                continue
            for kind, value in (("build", match.group(1)), ("commit", match.group(2))):
                if value:
                    builds.setdefault((layer.group(1), kind), {}).setdefault(value, set()).add(path)
    for (version, kind), values in sorted(builds.items()):
        if len(values) > 1:
            errors.append("{}.x has more than one {}: {}".format(version, kind, "; ".join(
                "{} in {}".format(value, ", ".join(sorted(paths))) for value, paths in sorted(values.items()))))
    return errors


def check_status():
    """No status line stays behind when a build has a result."""
    newest = max(map(int, BUILD_RESULT.findall(read("docs/runtime-audit.md"))), default=None)
    if newest is None:
        return ["docs/runtime-audit.md: no line starts with **Build and a number any more"]
    errors = []
    for path, start in STATUS:
        line = next((line for line in read(path).splitlines() if line.startswith(start)), None)
        if line is None:
            errors.append("{}: no line starts with {!r} any more".format(path, start))
        elif not re.search(r"\bbuilds? (?:\d+ and )?{}\b".format(newest), line):
            errors.append("{}: the line {!r} doesn't name build {}, the newest one with a result".format(path, start, newest))
    return errors


def check_tag_checkout():
    """The job that checks a tag gets only some folders. It needs each one that's read here."""
    folders = re.search(r"sparse-checkout: \|\n((?: {10}\S+\n)+)", read(TAG_WORKFLOW)).group(1).split()
    needed = [folder for folder in DOC_FOLDERS + OWN_FOLDERS if folder != "."] + [HEADER]
    return ["{}: the sparse checkout is missing {}".format(TAG_WORKFLOW, path) for path in needed
            if not any((path + "/").startswith(folder + "/") for folder in folders)]


def check():
    return check_places() + check_new_places() + check_roadmaps() + check_status() + check_tag_checkout()


# What may stand behind the dash, by the rules of semver.org: no empty part, and no number with a zero in front
PART = r"(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
WHOLE = r"(?:0|[1-9][0-9]*)"
RELEASE = WHOLE + r"\." + WHOLE + r"\." + WHOLE


def check_tag(tag):
    """v1.0.0 needs docs without -dev. Something like v1.0.0-rc1 is a pre-release, and fits while it's in the making."""
    number, full = current()
    match = re.fullmatch(r"v(" + RELEASE + r")(-" + PART + r"(?:\." + PART + r")*)?", tag)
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
    elif len(arguments) == 1 and re.fullmatch(RELEASE + r"(-dev)?", arguments[0]):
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
