---
paths:
  - "CLAUDE.md"
  - "CHANGELOG.md"
  - "BLENDED.md"
  - "AGENTS.md"
  - "CONTRIBUTING.md"
  - "SECURITY.md"
  - ".github/README.md"
  - "docs/**/*.md"
  - ".claude/**/*.md"
---

# Editing the project documentation

Loaded when editing the docs. Moved from CLAUDE.md "Key Documentation" in PR #253; the update process itself is the Codex Standard in CLAUDE.md. Its steps 4 and 5 for Blended are at the end of this file.

## Where things go

**Document responsibility pattern** — for any structural change:

| What | Where it goes |
|------|--------------|
| Design rationale (*why* something is removed/changed) | `BLENDED.md` — the locked decision |
| Code progress (per-layer status, file lists) | `CHANGELOG.md` — *Unreleased* section |
| Claude AI contributor notes (what was built, per-session detail) | `CHANGELOG.md` — *Unreleased* section, same place as code progress |
| Always-true operational rules | `CLAUDE.md` (keep it under ~200 lines, plus the Codex Standard) |
| Rules that matter only for some files | `.claude/rules/*.md` with `paths:` |
| Multi-step procedures | `.claude/skills/*/SKILL.md` |
| Reference detail and history | `docs/` (`runtime-audit.md`, `scars.md`, `fork-reference.md`) |
| Implementation plans for Codex pre-audit (BLENDED.md §4) | a file under `docs/`, written at implementation resolution, pushed before the code |
| One-liner status for humans landing on GitHub | `.github/README.md` — "What's Different" section |

**Claude AI contributor notes go in CHANGELOG, not the README.** The README Contributors section is two sentences linking to CHANGELOG. All per-session implementation detail — what was built, what was removed, what scars were applied — belongs in the CHANGELOG *Unreleased* entry for that version, alongside the code progress rows. The README is a landing page.

**Which docs a change updates** is the update matrix, step 4 of the Codex Standard, below. Every change gets a CHANGELOG entry; any change to behavior, workflow, process or structure updates all four mandatory docs (`CLAUDE.md`, `CHANGELOG.md`, `BLENDED.md`, `.github/README.md`) in the same commit. This file covers where the content goes inside each doc and how to edit them.

## How to edit them

- **Read the whole file before editing a long one** (Scar 21). Edit one logical section per Edit call, never the whole document at once (Scar 5: stream idle timeouts).
- **Write from evidence** (Scar 6): screenshots, logs and crash logs are the ground truth. Write the version the evidence shows, even when it's less flattering.
- **Verify with specific artifacts** (Scar 14, compaction variant): to confirm something is recorded, grep for its commit hash, PR number or build number, not the general topic.
- **Fix a wrong thing; don't label it** (Scar 24). A wrong template with a warning note is still a wrong template.
- **Write `build 57`, never `build #57`** in PR descriptions and commit messages: GitHub links `#N` to PR N.
- **A new scar** goes in `docs/scars.md` with the same header as the others (when, impact, root cause, rule; blameless: what happened, not who), then the story, and gets a one-line rule in CLAUDE.md. **A new `wtf.md` note** goes at the end of `docs/wtf.md` and gets a row in its index; existing notes stay as written.
- **Maintainer-only notes in CLAUDE.md go in block HTML comments** (`<!-- ... -->`). Claude Code strips them before loading the file, so they cost no context.

## The update matrix (Codex Standard, step 4)

Every change gets a CHANGELOG entry. Then every row that matches the change applies; most
changes match more than one.

| The change | Update |
|------------|--------|
| **Any change** | `CHANGELOG.md` *Unreleased*: a note on what changed and why, with PR number; a "Claude AI contributor" note for the session's work. |
| **Behavior, workflow, process or structure** (code that changes what the program does, a CI change, a new rule, a new procedure) | All four mandatory docs: `CLAUDE.md` (the current-version line or roadmap row if status changed; a rule line if it's an always-true rule), `CHANGELOG.md`, `BLENDED.md` (the Status line, and the section the change belongs to, e.g. §4 for methodology), `.github/README.md` (the status sentence, or a line in the section it belongs to). |
| **A build result or hardware finding** | `docs/runtime-audit.md` (verified list, findings, open checks, Categories A–D) and the status lines in CLAUDE.md, BLENDED.md and the README. `tools/blended_version.py` fails when one of them doesn't name the newest build. |
| **A design decision, or one under discussion** | `BLENDED.md`, in the section it belongs to; an undecided one is marked "under discussion", and the code doesn't change until it's decided. |
| **A version bump** | The `version-bump` skill: the header plus all four docs in one commit. `python3 tools/blended_version.py <version>` sets the number everywhere. |
| **A new place that names the version** | The list in `tools/blended_version.py`, in the same commit. |
| **Something that the version check leaves out** (`RECORDS`, Blender's own folders) **gets updated for Blended** | Take it into `tools/blended_version.py` in the same PR, and change the note under "Not checked on purpose" in `CLAUDE.md`. |
| **How a release goes** | CLAUDE.md "Version Management", `.claude/rules/workflows.md`, and `build-windows.yml`. |
| **The Codex Standard's shared part** | CLAUDE.md in Fun-Innovation, Blended and Possibility, in the same words, and the fingerprint in the check of each (`tools/check_blended.py` here). It's done in each repository by itself; the check reads only its own copy. |
| **A review rule Codex should apply** | `AGENTS.md`, kept consistent with CLAUDE.md. |
| **The PR loop, the template or how testing is recorded** | The `steward` skill, `.github/pull_request_template.md`, CONTRIBUTING.md. |
| **The build hand-off or triage** | The `runtime-audit` skill. |
| **Rules for one kind of file** | `.claude/rules/*.md` with `paths:`. |
| **An upstream divergence** | The divergence register in `docs/upstream-sync.md`. |
| **Something taken over from upstream** | `docs/upstream-sync.md`: "The Workflow Now", and the last upstream commit under "Fork Point". |
| **A failure that produced a rule** | A new scar in `docs/scars.md` (blameless header), a one-line rule in CLAUDE.md, and the rule in the Codex Standard if it's a check: in CLAUDE.md for all three repositories, in `.claude/rules/` if it's only Blended's. |
| **Something about working with Charles** | A new note at the end of `docs/wtf.md`, with an index row. Existing notes stay as written. |
| **Something the next session needs** | The doc it belongs to, before the session ends, not just the chat. |

Placement within each doc follows "Where things go" above. CLAUDE.md stays
under ~200 lines, plus the Codex Standard.

## Consistency (Codex Standard, step 5)

*Scar 7. For every commit that touches docs, or any file with cross-references, ordered lists,
version maps or decisions.*

- **5.1 Read the whole `git diff`.** Every line, not a skim.
- **5.2 Ordered lists:** every representation of the same order, in the diff and the touched
  files, agrees.
- **5.3 "Always / never / first / last" statements:** grep the diff for the subject; nothing in
  it contradicts them.
- **5.4 Versions** match the version map in CHANGELOG.md. **Build numbers, PR numbers, commits
  and dates** match across every file that names them; dates come from the CHANGELOG headings.
  `python3 tools/blended_version.py` checks the version, Blender's version underneath, and the build and
  commit of every finished layer.
- **5.5 Stale references:** grep all four mandatory docs for the version, milestone, build or
  wording being changed (`grep -n "0\.X" CHANGELOG.md`), not just the headline status lines.
  Roadmap tables, planning blocks and subsection headers hide them.
- **5.6 Verify by artifact** (Scar 14): to confirm something is recorded, grep its commit hash, PR
  number or build number, not the topic.
- **5.7 Fix every inconsistency before staging.** Not in a follow-up commit.
