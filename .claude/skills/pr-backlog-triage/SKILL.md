---
name: pr-backlog-triage
description: Clear the backlog of open amd/ai-pc-evals pull requests, one isolated subagent per PR, round after round, until each is merged or held for a person with a stated reason. Use when asked to triage open PRs, fix CI and merge what is safe, or clear the backlog. Not for reviewing one PR someone just opened (use the code-reviewer subagent). A maintainer's tool; it does not ship in the release.
---

# PR backlog triage

Dispatch one worktree-isolated subagent per open PR, in parallel, and repeat in rounds: PRs merge, new ones land, held ones come back with fixes. The rules are CLAUDE.md's; this skill only says how to apply them to a batch.

## Each round starts from origin/main

In your own checkout, on `main`, at the start of every round:

```bash
git fetch origin main
git log --oneline HEAD..origin/main | wc -l   # not 0: you are behind
git merge --ff-only origin/main
```

In a subagent's worktree, on the PR's branch, test against today's main instead: `git fetch origin main`, then `git merge --no-edit origin/main`. Push that merge only if it resolved a conflict or a fix depends on it. A result from a stale checkout is false: a bug a merged PR already fixed, or a fix that looks broken because its test hasn't landed.

## What each subagent gets

One `Agent` call per PR, `isolation: "worktree"`, all in one message. Its prompt carries:

1. The PR's number, title and author (`gh pr list --json number,title,author,headRefName`).
2. The sync step above.
3. **Known flakes by their shape, never by issue number.** Confirm each from the job's log every time:
   - a failure that reproduces on bare `origin/main` with none of the PR's changes: not the PR's fault, but worth an issue if none tracks it;
   - a timing or ordering assumption in a test (file listing order, a wall-clock budget) failing on one OS only.
4. **What to do, in order:**
   - read the diff, the description and every comment, not just the latest;
   - resolve conflicts by keeping both sides' intent (the CHANGELOG's `## Unreleased` is the usual one);
   - find each failing check's cause in its log, not its name;
   - run ruff and the affected tests with the credential store blocked (`PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring`), judged by exit code;
   - push fixes to the PR's own branch, never force-push someone else's branch without asking, and never add AI attribution;
   - merge with `gh pr merge <n> --squash` once the required checks pass. Main is protected by a ruleset with no bypass: never try to get around it.
5. **When to hold instead of merge.** Hold, and say exactly what is missing:
   - **Ground truth.** It changes a task's prompt, inputs, pins, probe, rubric, answer key, or the grading engine. A person decides those, and every setup that ran the tasks is re-run.
   - **Answer protection.** It touches `secrets/`, `tools/keys.py`, `tools/audit.py`, `tools/isolation.py`, `tools/preflight.py` or the workflows that get the answers passphrase.
   - **Size.** Over about 1,000 changed lines, or a rewrite of a whole part. Bring it to a clean, green, conflict-free state, but leave the merge to a person.
   - **An incomplete fix.** A race narrowed but not closed, a leak half-closed, a test that passes for the wrong reason.

   A PR can need a person for more than one reason; list each.

## Even when holding

Post the finding as a PR comment unless one already says it. A bug that isn't the PR's (fails on bare main, a stale test) gets its own small PR or an issue, after checking another subagent hasn't already filed it. Comments follow CLAUDE.md's writing rules: the finding first, short.

## A PR held last round

A new commit doesn't mean the hold is cleared. Re-read the diff and check the specific gap you named.

## End of a round

Every open PR is merged or held with a current, specific reason. Report the held ones one line each, grouped by reason (ground truth, answer protection, size, incomplete fix), so a person can scan the list in seconds. No narration of the round.
