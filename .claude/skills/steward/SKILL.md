---
name: steward
description: How Claude drives a Blended pull request from open to merged — Codex review loop, local checks, docs, merge and build hand-off. Read before acting on any PR event or check-in for a PR in EvangAI-777/Blended.
---

# Steward — PR handling for Blended

Repo-specific conventions for PRs Claude opens or drives. CLAUDE.md is the project's operational
context; this file covers only the PR loop.

## What "green" means here

- **PRs get the fast Checks workflow only** (`.github/workflows/checks.yml`, a few minutes:
  `tools/check_blended.py` and a workflow YAML parse). A red Checks run is work now, like any red
  CI. The Windows build (`build-windows.yml`) runs only on `workflow_dispatch` and `v*` tags, so
  it never runs on a PR. Never wait for it there.
- **The review signal is Codex** (`chatgpt-codex-connector[bot]`). It reviews when a PR opens and
  when someone comments `@codex review`. A clean pass is the receipt comment "Didn't find any major
  issues" or a 👍 reaction. Its summary comment shows `has_unresolved_findings`.
- A PR is ready for Charles when Codex's latest review of the **current head** is clean, all
  threads are answered and resolved, and GitHub reports it mergeable.

## Codex findings

1. **Verify every finding against the code before acting.** Trace a real caller or input to the
   failure. Codex has been right most of the time on this repo (PR #243/#244/#245), but not always:
   for example, operator properties can't hold data-block pointers (`docs/runtime-audit.md`, startup crash
   step 10).
2. **Real → fix it in this PR.** Badges (P1/P2) are not optionality labels. A P2 that is a real bug
   gets fixed like a P1.
3. **Not real → reply with the traced reason** and put the call to Charles. Don't build code
   for a far-fetched path.
4. After the fix is pushed, **reply on the thread** with the commit and what it changes, then
   **resolve the thread**, then comment `@codex review` (with the attribution footer).
5. Your own replies come back as events. Skip them.
6. **Waiting is quiet** (Codex Standard, step 0, since 2026-12-30): don't watch the PR with events. One command in the
   background ends when Codex and the checks are both done, and wakes Claude once.

## Before every push

Follow the Codex Standard in CLAUDE.md, steps 1–6. The local checks that work in this container and
where new checks go are in `.claude/rules/code.md` (steps 2 and 3); which docs the change updates
and the consistency check are in `.claude/rules/docs.md` (steps 4 and 5; behavior or process changes
update all four mandatory docs in the same PR). State plainly in the PR what could not be checked
locally.

## PR description

Step 7 of the Codex Standard, plus:

- Follow `.github/pull_request_template.md`. When later commits change what the PR does, the commit table is rewritten, too.
- **The Test Plan has four parts** (BLENDED.md §4 "Test plans") **and covers every kind of testing the PR needs:** automated (what ran), build testing,
  developer testing (hands-on checks and calls beyond the build list) and user testing when it
  applies. Write "None" with the reason for a part that doesn't apply.
- **Build testing is written before merge**, in the form of the chat list: the hardware tests
  this change needs on the next Windows build. The build runs only after merge (it never runs on
  a PR), so when it is handed to Charles the full chat list is posted **verbatim** as a
  comment on each merged PR the build carries (`runtime-audit` skill). A list given in chat while
  a PR is still open goes into its Test Plan verbatim. Before that Claude runs what it can of the list on Linux
  (`tests/python/blended_window_test.py`) and writes the result into the Test Plan.
- When later commits change what the PR does (a Codex fix, a new commit), **rewrite the
  description** so it matches the final diff before handing the PR to Charles.
- **Write "Charles", not "the developer"**, in the description, commit messages, thread replies
  and comments (Codex Standard 1.4). "Developer testing" stays, because it names a role.
- **Say only accurate things** in the description, thread replies and comments: check each claim
  against the diff, the output and the record before posting (Codex Standard 1.4).
- Write `build 110`, never `build #110`.

## Branch

- Work on the session's designated branch. After its PR merges, restart the branch from
  `origin/main` (`git checkout -B <branch> origin/main`). A force push is fine only while the branch
  holds nothing but already-merged history.
- Every command, commit, push and PR stays in this repository, also when the same session looks after
  Fun-Innovation and Possibility (Codex Standard, step 0).
- Before committing to an existing branch, check it hasn't already merged (CLAUDE.md, "The orphaned-commit trap").

## Merge and build

- **Charles merges, or Claude with his yes.** Claude merges only when asked, using the full 40-character head SHA as
  `expectedHeadSha`.
  Since 2026-12-30 Charles has asked for that once and for all: a PR that's clean from Codex goes
  through the check audit and gets merged, unless Charles says to hold off (Codex Standard, step 0 and 8.1).
- After a merge Claude did on request: unsubscribe from the PR and cancel its check-in. If Charles asked for a build, dispatch `build-windows.yml` on `main` with
  `inputs: {"build_type": "Release"}` and schedule one check on the result about 110 minutes out.
  A build takes 1.5–2 hours. After it `test-windows-build.yml` uses it for about 20 minutes more.
- A finished build goes to Charles for the hardware run: the `runtime-audit` skill. His
  report starts the next triage loop.
