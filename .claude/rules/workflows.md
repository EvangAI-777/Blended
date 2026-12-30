---
paths:
  - ".github/workflows/**"
  - ".github/dependabot.yml"
  - "tools/check_blended.py"
  - "tools/blended_version.py"
  - "tests/python/blended_smoke_test.py"
---

# GitHub Actions workflows and CI checks

Loaded when editing CI. Rules from PR #252 (repository standards); background in CHANGELOG.md.

- **Pin every action to a full 40-character commit SHA**, with the version in a trailing comment (`uses: actions/checkout@<sha> # v7.0.1`). Resolve annotated tags to the commit with `git ls-remote <repo> 'refs/tags/vX.Y.Z^{}'`. Dependabot (`.github/dependabot.yml`) opens monthly update PRs. On a fork, GitHub keeps Dependabot version updates off until the owner switches them on (Insights > Dependency graph > Dependabot); as of PR #260 it had opened none here.
- **Prefer Node 24 majors.** GitHub retired Node 20 on hosted runners in 2026; check an action's runtime in its `action.yml` (`runs.using`) before choosing a version.
- **Never put `${{ }}` expressions straight into a `run:` block** (script injection). Pass them through `env:` and read `"$VAR"` in the script; validate user input (for example `git check-ref-format`).
- **Least privilege.** Workflow-level `permissions: contents: read`; a job asks only for what it needs. Only the tag-only `release` job in `build-windows.yml` has `contents: write`. `actions/checkout` uses `persist-credentials: false` unless a later step pushes.
- **A tag is checked before the build.** The `check-tag` job runs `tools/blended_version.py --tag`, so a tag that doesn't fit the version is red in seconds and not after two hours. Without a tag it's skipped, and the jobs after it say `!cancelled()` so they run anyway.
- **The release step is a `gh` script**, no action of a third party: it adds the files to the release that Charles made on GitHub's website and leaves his title and text, or makes one. Try a change to it with a stand-in for `gh`, in four cases: no release yet, one without text, one with text, a second run.
- **No workflow here reads, needs or waits for another repository of Charles's** (Codex Standard, step 0).
- **Don't let CI changes cost a build's artifact.** In `build-windows.yml` the artifact upload comes before anything optional (provenance runs after it with `continue-on-error` outside tags). A broken workflow is only found by the next 2-hour build, so keep steps that can fail late and non-fatal where possible.
- **Validate locally before pushing:** `actionlint` (`pip install actionlint-py` in a venv) on `.github/workflows/*.yml`, and `python3 tools/check_blended.py`.
- **`tools/check_blended.py`** runs on every PR (`checks.yml`). When a new class of runtime bug can be caught from source, add a check there, run it against the whole tree in the same PR (Scar 25), and test it against a planted violation.
- **The smoke test** (`tests/python/blended_smoke_test.py`) runs the packaged build headless in `build-windows.yml`; anything that needs a window stays on the hardware checklist in `docs/runtime-audit.md`. Since PR #262 Claude does that checklist on Linux with `tests/python/blended_window_test.py`; it needs a virtual screen, so it isn't in the Windows build.
- **The window test and the import test on Windows** are a workflow of their own, `.github/workflows/test-windows-build.yml`. It takes a finished build and uses it: after every successful build, a release's included, on any build by hand (`run_id`), and on a push to a `claude/` branch that changes the tests. It builds nothing, so a problem of the test never costs a build. It doesn't need a virtual screen there: it takes the machine's own. GitHub's Windows machines have no graphics card, so `.github/actions/software-driver` puts Mesa next to the programs under test, one version with its checksum, and never into a build. The pictures are in the artifact `window-test`: look at them, a green run isn't enough (a green `timeline` case had an empty Sequencer in its picture).
