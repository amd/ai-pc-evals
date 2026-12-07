---
name: pr-backlog-triage
description: Clear the backlog of open amd/ai-pc-evals pull requests, with isolated fixer and verifier subagents, round after round, until each is merged or held with a specific reason. Use when asked to triage open PRs, fix CI and merge what is safe, or clear the backlog. Not for reviewing one PR someone just opened (use the code-reviewer subagent). A maintainer's tool; it does not ship in the release.
---

# PR backlog triage

Dispatch worktree-isolated subagents over the open PRs and repeat in rounds: PRs merge, new ones land, held ones come back with fixes. The rules are CLAUDE.md's; this skill only says how to apply them to a batch.

## Guiding rule: you are the maintainer

You review, fix, decide and merge. The person's attention is the scarcest thing, so spend it only on what needs them.

- **Fix the gap instead of reporting it.** A fixable problem (a conflict, a failing test, a review finding, a missing CHANGELOG line) gets fixed, then verified and merged. Never post "held for a maintainer".
- **Escalate only a real decision:** a new task or a change to what a task asks (the person reviews those), re-running the setups that ran a changed task, anything that widens what can reach the `answers` environment or the passphrase, repository settings, or two instructions that conflict.
- **Ask once:** one plain question per decision, each with your recommended answer, batched at the end of the round.

## A round, in order

1. **Sync** to `origin/main`.
2. **Find the work** with the search API.
3. **Dispatch** fixers and verifiers, at most 3 at a time.
4. **Merge** what passes the merge bar, by the recipe.
5. **Report** what merged and what is held.

## Sync to origin/main

In your own checkout, on `main`, at the start of every round:

```bash
git fetch origin main
git log --oneline HEAD..origin/main | wc -l   # not 0: you are behind
git merge --ff-only origin/main
```

In a subagent's worktree, on the PR's branch, test against today's main instead: `git fetch origin main`, then `git merge --no-edit origin/main`. Push that merge only if it resolved a conflict or a fix depends on it. A result from a stale checkout is false: a bug a merged PR already fixed, or a fix that looks broken because its test hasn't landed.

## Finding the work

- **Use the search API, not `gh pr list`**, which can return stale data:
  `gh api "search/issues?q=repo:amd/ai-pc-evals+is:pr+is:open" --paginate --jq '.items[] | "\(.number) \(.user.login) \(.title)"'`.
- **Compute time windows, never type them:** `date -u -d '2 hours ago' +%Y-%m-%dT%H:%M:%SZ`. A hand-typed timestamp in the wrong time zone hides PRs.
- **Approve a held fork workflow run** (`gh run list --status action_required`) only after reading the head diff. If it touches `.github/`, ask the person instead: the workflows reach the `answers` environment.
- **Claim a PR by number** before starting, skip one another session claimed, and never push to a PR it owns.

## The merge bar

The review bot (`claude-review.yml`) posts its findings as a comment that starts with `<!-- claude-review -->`; a re-review after a push posts only new problems and stays silent when there are none. Don't review again what it has cleared.

- **Merge** when the latest review's 🔴 and 🟡 findings are each fixed in the current diff (a commit after a finding proves nothing on its own), every human comment and thread is answered, there are no conflicts, and every check on the head is green.
- **All 11 required checks must pass.** Main's ruleset has no bypass, so an unrelated red can't be merged past. Find its cause in the log. A flake is re-run (`gh run rerun <id> --failed`). A failure that also happens on bare `origin/main` is fixed on `main` first: one small PR, merged, then `main` merged into the waiting PRs.
- **No bot review, no shortcut.** When the bot didn't run (no API key, quota, an error), the verifier reviews the whole diff against `REVIEW.md` itself.
- **Outside contributors' PRs get no bot review.** Read them line by line, `.github/` and anything that could reach answer material first. Report a vulnerability to the person privately, never in a PR comment.
- **Ground truth** (a task's prompt, inputs, pins, probe, rubric, answer key, or the grading engine) merges when the PR follows CLAUDE.md: its own PR, the tasks it changes named, and a CHANGELOG line for the task fingerprint. A new task, or a change to what a task asks, needs the person's review first. Whether to re-run the setups that ran it is the person's call: ask once, after the merge.
- **Answer protection** (`secrets/`, `tools/keys.py`, `tools/audit.py`, `tools/isolation.py`, `tools/preflight.py`, `tools/guard_answers.py`) gets a fail-closed trace: does it let through anything it used to stop, on an error, a missing file, an odd path, or a run as another user? A real gap is fixed or held; when it checks out, it merges.
- **A large PR** (over about 1,000 changed lines, or a rewrite of a whole part) gets the full conflict and bug hunt, then the same bar. Size alone doesn't hold it.

## Fixers and verifiers

Every subagent is exactly one of two roles:

- **Fixer:** pushes fixes, resolves conflicts, files follow-ups. Never merges.
- **Verifier:** never touched the PR and changes nothing on it. Checks it against the merge bar and merges.

A fixer that pushed anything, a non-mechanical conflict resolution included, hands the PR to a verifier. A self-merge skips the only independent check.

**Merge recipe:** `gh pr merge <n> --squash --match-head-commit <sha>`, where `<sha>` is the head the verifier checked. Then re-read `state` and `mergedAt`.

**Cap fix-and-verify loops at about 3 rounds.** Then ask the person one question with the trade-off and your recommendation. When each patch trades one bug for another, change the approach.

## What each subagent gets

One `Agent` call per PR, or per small batch of related PRs, `isolation: "worktree"`, at most 3 at once; queue the rest. Its prompt carries:

1. The PR's number, title and author, and its role: fixer or verifier.
2. The sync step above.
3. **Known flakes by their shape, never by issue number.** Confirm each from the job's log every time:
   - a failure that reproduces on bare `origin/main` with none of the PR's changes: not the PR's fault, but worth an issue or a fix if none tracks it;
   - a timing or ordering assumption in a test (file listing order, a wall-clock budget) failing on one OS only;
   - the review bot stopping on a quota or auth error: the review never ran.
4. **Fork or same repository.** Check `headRepositoryOwner` before pushing. On an outside contributor's fork, push code only when `maintainerCanModify` is true, and credit them in a comment; otherwise leave one precise comment saying what's missing. Merging `main` in is the one push always allowed. Never rebase or force-push someone else's branch.
5. **What to do, in order:**
   - read the diff, the description and every comment, not just the latest;
   - resolve conflicts by keeping both sides' intent (the CHANGELOG's `## Unreleased` is the usual one), then diff the merge against `origin/main` for every file it touched, so a bad resolution can't revert another PR;
   - find each failing check's cause in its log, not its name;
   - run ruff and the tests for the modules the PR changes, with the credential store blocked (`PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring`), judged by exit code; not the full suite, which CI runs;
   - a fixer pushes its fixes, with no AI attribution, and stops; a verifier merges by the recipe.
6. **Hygiene.** Wrap every `gh` call in a timeout (`timeout 60 gh …`); when GraphQL times out, use the REST or search API. Poll CI from a background command, never a long foreground wait. Never `git config` or `git stash` (worktrees share both), never kill processes by name, and remove only worktrees you created, by exact path.

## Even when holding

Post the finding as a PR comment unless one already says it. A bug that isn't the PR's (fails on bare main, a stale test) gets its own small PR or an issue, after checking another subagent hasn't already filed it. Comments follow CLAUDE.md's writing rules: the finding first, short.

## A PR held last round

A new commit doesn't mean the hold is cleared. Re-read the diff and check the specific gap you named.

## Closing PRs

Close a PR only when it is a clear duplicate (keep the older one, link the other) or another merged PR supersedes it, with a comment pointing there. Anything less certain stays open.

## End of a round

Every open PR is merged or held with a current, specific reason. Report in a few lines: what merged, then the held PRs one line each, grouped by reason (waiting on the author, a fix that doesn't close the gap, needs the person's decision), then the batched questions, each with your recommended answer. No narration of the round.
