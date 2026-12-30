# The Codex Standard — the update process

Every change to this repository is a cut in the chiseling (BLENDED.md §4) and follows these steps,
in this order, every time, whatever the size: code, docs, CI, a one-line fix. Ask at each step: *would Codex catch this?* Then catch it
first. A step that doesn't apply is skipped on purpose, never by forgetting. Refer to items by
number ("Codex Standard 3.2").

Consolidated in PR #256 from what had been spread across CLAUDE.md, `docs/scars.md` (Part 2),
`.claude/rules/docs.md` (Part 1), the `steward` skill and the four-docs rule. This file is the one
place the process lives; the others point here. The stories behind the rules are in
`docs/scars.md`.

**Index**

| Step | When | What |
|------|------|------|
| [0. The same in all three repositories](#0-the-same-in-all-three-repositories) | Always | Tests, docs, memory, and the PR template run before every merge |
| [1. Start](#1-start) | Before the first edit | Branch, todo list, read before editing, write accurately |
| [2. Code](#2-code) | Code, scripts or CI changed | Local checks and the code questions |
| [3. Tests](#3-tests) | Behavior changed | Where each new check goes |
| [4. Docs](#4-docs) | Every change | The update matrix: which docs each kind of change touches |
| [5. Consistency](#5-consistency) | Every change that touches docs | Read the diff; lists, versions and references agree |
| [6. Commit and push](#6-commit-and-push) | Every logical unit | Message, push now |
| [7. Pull request](#7-pull-request) | Every push to a PR | Template, Test Plan, description, Codex |
| [8. Merge, build and session end](#8-merge-build-and-session-end) | After merge, after a build, before the session ends | Branch reset, build lists, what the next session needs |

The Codex Standard is an item on the todo list before every commit, never after (CLAUDE.md,
"Session discipline").

---

## 0. The same in all three repositories

Charles's, on 2026-12-29: what we found out about testing in one repository is true in all three (Fun-Innovation, Blended and Possibility). This list is the same in each. When one of them changes, change it in the other two as well.

- **Old information hides in test files, too.** When the docs get looked through, go through the tests with them: headers, comments, counts, test tools, workflows and templates. In Blended that led to shortcuts for things that were gone, in Possibility to seven wrong counts.
- **Docs with every change.** Every doc a change touches is updated in the same PR: `CLAUDE.md`, `BLENDED.md`, `CHANGELOG.md`, `.github/README.md`, the docs about tests, roadmaps, versions, counts and the credit lines. Older words stay next to the new ones.
- **Lists, tests and tables are never held back for Codex.** When something is found, the list, test or table it belongs to is updated right then, and saved on GitHub on the side branch while Codex reads. It goes into the current PR or the next one, and before a PR is merged, the side branch is checked for what still has to come along. "We don't want Codex to start over" is a reason to use the side branch, never a reason to leave something out or let it get lost.
- **The order for every PR.** Since 2026-12-30: (1) all the testing is done and through; (2) the PR is finalized: the held work goes on, and the title, the description and the boxes say what really ran; (3) Codex; with findings, back to 1 on the same PR; (4) when it's clean, the check audit and the merge; (5) all the tests after merging: CI on main, the deploys, the live page, a build if one is due; (6) while those run, the next PRs are made ready from the work held on the branches. Nothing stays behind on a branch.
- **What's held goes back with the findings.** When Codex comes back with findings, the fixes and everything held for that repository go onto that same PR. It gets a new title and description, and goes back to Codex. When Codex comes back clean, the check audit is run, the PR is merged, and what's held becomes the next PR.
- **Pausing or running low: save first.** Set by Charles on 2026-12-30. On the evening before, Charles told Claude to pause. Claude left 12 changed files uncommitted on the cloud machine and answered with a long report. The stop hook, one check-in left unread and two finished runs then woke it 11 more times. It answered every time, reading about 325,000 tokens again for each, and the session was cut off at 9:10 PM, about 30 minutes before its reset. The rule comes from the report Charles made about it with Google's Gemini.
  - The moment Charles says pause, or a session is running low: commit and push everything in all three repos, finished or not. "Don't do anything" means no new work, and saving still comes first.
  - Then read what's waiting in the notifications, so it doesn't come back, delete the check-ins that are still set, and set no new ones until Charles says go on.
  - Then one short line: saved, and what's still running. No report.
  - If something wakes Claude during the pause: no work, no status, one word at most.
- **Memory with every step.** Claude's memory is updated when something is finished, merged or decided, not only at the end, and checked against the repo when it's read.
- **The PR template says what we really do.** When a new kind of test or check joins the work, it gets a line in the template in the same PR.
- **The template is run, not only filled in.** Right before every merge, on the newest commit: read the description from GitHub, really do or check each box, write the result next to it, tick it. None stays empty, and nothing gets merged before that.
- **Skipped isn't passed.** Say what was skipped and why, and see whether what's missing can be installed.
- **A new test has to fail on the old code.** If it passes there, it checks nothing.
- **"Flaky" isn't a cause.** When a check fails now and then, find out why before running it again.
- **Open the finished thing and use it.** "Successful" isn't proof. Claude opens it, clicks, types and looks at the pictures, also for what a list leaves to Charles.
- **Every type for every kind of issue.** The whole table first, then all the fixes together, then all the tests, then the push.
- **Review findings are checked in the code first.** What's real gets fixed, and the rest gets an answer with what was found.
- **Blocked sites get a card, blocked deletes get looked at together.** No way around either, also right after a compaction.

## 1. Start

- **1.1 Branch.** `git fetch origin main`. If the session branch already merged, restart it from
  `origin/main` before writing anything (the orphaned-commit trap, `docs/scars.md`). If its PR is
  still open, keep committing to it.
- **1.2 Todo list.** Three or more steps means a list, one item per step, marked done the moment
  it's done. This process is one of the items.
- **1.3 Read before editing.** Read a whole file before editing it if it's longer than ~200 lines
  (Scar 21). Edit one logical section per Edit call (Scar 5). Revert a botched edit instead of
  fixing forward.
- **1.4 Write accurately, everywhere** (Scar 6). This covers everything written: chat replies, commit messages, PR descriptions, review replies, comments and docs. Check each factual claim against its source before writing it: the commit, the diff, the log or screenshot, the CHANGELOG and `docs/runtime-audit.md` record, Charles's actual words. Quote verbatim. Don't round up: if a build verified three of five findings, say three. Don't embellish: an emoji isn't a grin. Say plainly what isn't verified or wasn't run. Screenshots, logs and crash logs are the ground truth. Name the person: the project owner is Charles (he/him), so write "Charles" wherever the person is meant, not "the developer". "Developer" stays only where it names a role, as in "developer testing". Historical records stay as written: existing `docs/wtf.md` notes, the scar stories in `docs/scars.md` and older CHANGELOG entries. Two cases from PR #258: a note that said builds 110 and 111 each fixed a round of findings, when 111 verified only findings 1, 2 and 4; and a 😏 written up as "grinned".

## 2. Code

Run what applies. State in the PR what could not be checked in this container.

- **2.1 `python3 tools/check_blended.py`.** Always; it's the same check the PR runs.
- **2.2 C++:** `g++ -fsyntax-only` on each changed file, once on `git stash`ed sources and once
  with the change; only new errors count (some come from the container's libraries and appear both times). RNA runtime code compiles only through makesrna: check
  names against the generated prototypes instead.
- **2.3 Python:** `python3 -m py_compile <file>`, then delete the `__pycache__` it creates.
- **2.4 Workflows:** `actionlint` on `.github/workflows/*.yml` (`pip install actionlint-py` in a venv); `.claude/rules/workflows.md` (SHA
  pins, no `${{ }}` in `run:`, least privilege).
- **2.5 YAML:** `python3 -c "import yaml; yaml.safe_load(open(path))"`.
- **2.6 The code questions.** Answer each that applies, yes or no:
  - Did I over-delete? A file with ID-system glue and runtime logic loses only the glue (Scar 1).
  - Does every deregistered ID type still avoid the generic ID APIs, and does `which_libbase`
    still route its listbase (Scars 2, 10; `.claude/rules/id-types.md`)?
  - For every new or rewritten `.cc`: is there an `#include` for each API I call
    (`MEM_guardedalloc.h` for `MEM_new`)?
  - After a rename: `grep -rn "old_name" . --exclude-dir=.git` returns nothing (Scar 20).
  - A format or type-flag change: did I cover what writes it, what reads it, and what classifies
    files by the flag (Scar 22)? When a grep returns several hits in a file, did I read every one?
  - Identity work: did I check artifact names (`OUTPUT_NAME` per platform), not just UI strings
    (Scar 26)?
  - Did I fix each wrong thing I found instead of labeling it (Scar 24)?
  - Is this a menu about something plainly wrong? Then fix it instead (Scar 14).

## 3. Tests

- **3.1 Source-detectable bug class** → a check in `tools/check_blended.py`, tested against a
  planted violation.
- **3.2 Runtime check that doesn't need a window** → `tests/python/blended_smoke_test.py` (CI),
  not Charles's hardware list.
- **3.2b Deregistered ID types** → `tests/python/blended_id_types_test.py` (CI): every type for every
  kind of issue. A new kind of issue is a new row, checked for every type.
- **3.3 Needs a window** → the build testing part of the PR's Test Plan (step 7.2) and the open
  runtime checks in `docs/runtime-audit.md`.
  First a case in `tests/python/blended_window_test.py`, run on the build without and with the change, with its
  pictures looked at by eye. Only what needs Windows, a real graphics card or Charles's hands goes on
  his list.
- **3.4 A new rule or check** → run it against the whole codebase in the same session (Scar 25).
- **3.5 The tests that are easy to forget, and the home page** are listed in the PR template's Test
  Plan. Keep the lines that apply, with their results.

## 4. Docs

Every change gets a CHANGELOG entry. Then every row that matches the change applies; most
changes match more than one.

| The change | Update |
|------------|--------|
| **Any change** | `CHANGELOG.md` *Unreleased*: a note on what changed and why, with PR number; a "Claude AI contributor" note for the session's work. |
| **Behavior, workflow, process or structure** (code that changes what the program does, a CI change, a new rule, a new procedure) | All four mandatory docs: `CLAUDE.md` (the current-version line or roadmap row if status changed; a rule line if it's an always-true rule), `CHANGELOG.md`, `BLENDED.md` (the Status line, and the section the change belongs to, e.g. §4 for methodology), `.github/README.md` (the status sentence, or a line in the section it belongs to). |
| **A build result or hardware finding** | `docs/runtime-audit.md` (verified list, findings, open checks, Categories A–D) and the status lines in CLAUDE.md, BLENDED.md and the README. |
| **A design decision, or one under discussion** | `BLENDED.md`, in the section it belongs to; an undecided one is marked "under discussion", and the code doesn't change until it's decided. |
| **A version bump** | The `version-bump` skill: the header plus all four docs in one commit. |
| **A review rule Codex should apply** | `AGENTS.md`, kept consistent with CLAUDE.md. |
| **The PR loop, the template or how testing is recorded** | The `steward` skill, `.github/pull_request_template.md`, CONTRIBUTING.md. |
| **The build hand-off or triage** | The `runtime-audit` skill. |
| **Rules for one kind of file** | `.claude/rules/*.md` with `paths:`. |
| **An upstream divergence** | The divergence register in `docs/upstream-sync.md`. |
| **Something taken over from upstream** | `docs/upstream-sync.md`: "The Workflow Now", and the last upstream commit under "Fork Point". |
| **A failure that produced a rule** | A new scar in `docs/scars.md` (blameless header), a one-line rule in CLAUDE.md, and the rule in this file if it's a check. |
| **Something about working with Charles** | A new note at the end of `docs/wtf.md`, with an index row. Existing notes stay as written. |
| **Something the next session needs** | The doc it belongs to, before the session ends, not just the chat. |

Placement within each doc follows `.claude/rules/docs.md` ("Where things go"). CLAUDE.md stays
under ~200 lines.

## 5. Consistency

*Scar 7. For every commit that touches docs, or any file with cross-references, ordered lists,
version maps or decisions.*

- **5.1 Read the whole `git diff`.** Every line, not a skim.
- **5.2 Ordered lists:** every representation of the same order, in the diff and the touched
  files, agrees.
- **5.3 "Always / never / first / last" statements:** grep the diff for the subject; nothing in
  it contradicts them.
- **5.4 Versions** match the version map in CHANGELOG.md. **Build numbers, PR numbers, commits
  and dates** match across every file that names them; dates come from the CHANGELOG headings.
- **5.5 Stale references:** grep all four mandatory docs for the version, milestone, build or
  wording being changed (`grep -n "0\.X" CHANGELOG.md`), not just the headline status lines.
  Roadmap tables, planning blocks and subsection headers hide them.
- **5.6 Verify by artifact** (Scar 14): to confirm something is recorded, grep its commit hash, PR
  number or build number, not the topic.
- **5.7 Fix every inconsistency before staging.** Not in a follow-up commit.

## 6. Commit and push

- **6.1 One logical unit per commit, pushed immediately** (Scar 3). Never hold unpushed commits.
- **6.2 The message** says what changed and why. Write `build 57`, never `build #57`. Write
  "Charles", not "the developer" (1.4). End with the attribution lines. No model identifiers.
- **6.3 Commit before anything risky**, so there's a clean base to return to.

## 7. Pull request

- **7.1 Template.** Fill in `.github/pull_request_template.md`. When later commits change what
  the PR does, rewrite the description to match the final diff, including the commit table.
  Every claim in it (what changed, what ran, build numbers, what was verified) is checked against
  the diff and the record before it's posted (1.4). The description and every review reply say
  "Charles", not "the developer" (1.4).
- **7.2 Test Plan, four parts** (BLENDED.md §4 "Test plans"): automated (what ran), build testing
  (the hardware tests for the next Windows build, written before merge in the chat-list form), after the window test on Linux,
  developer testing, user testing where it applies. "None" with the reason for a part that
  doesn't apply.
- **7.3 Codex.** After each push, comment `@codex review` (with the attribution footer). Verify
  each finding against the code; fix real ones in the same PR, answer the rest with the traced
  reason. Reply on each thread with the commit, then resolve it. A PR is ready when Codex's latest
  review of the current head is clean, all threads are resolved, and GitHub reports it mergeable.
  The `steward` skill has the full loop.

## 8. Merge, build and session end

- **8.1 Merge** only when Charles asks, with the full head SHA. Then unsubscribe from the PR
  and restart the branch from `origin/main`.
- **8.2 Build hand-off** (`runtime-audit` skill): the test list goes to Charles in chat and,
  verbatim, as a comment on each merged PR the build carries; record the build result per step 4.
- **8.3 Session end:** anything the next session needs is written into the doc it belongs to
  (step 4, last row).
