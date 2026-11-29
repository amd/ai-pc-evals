---
description: Finish the current branch. Rebase on origin/main, review the diff, then repeat lint, review and tests until all pass. Stops before pushing.
---

You are finishing the current branch. Work through the steps in order and fix what each one finds before moving on. The rules are CLAUDE.md's; this command only orders them.

## 1. Rebase on origin/main

1. The working tree must be clean (`git status --porcelain`). If it isn't, stop and ask the person to commit or set the changes aside.
2. `git fetch origin main`, then `git rebase origin/main`. Resolve conflicts commit by commit, keeping the branch's intent unless main has replaced it. If the rebase gets out of hand, `git rebase --abort` and say so.
3. `git log --oneline origin/main..HEAD` shows only this branch's commits.
4. **Don't push.** After a rebase a push is a force-push. Give the person the command (`git push -u origin <branch>`, or `git push --force-with-lease` if the branch is on origin) and run it only if they ask in this session.

## 2. Review the diff

1. If a PR is open for the branch (`gh pr list --head <branch>`), read its comments and note anything still unanswered.
2. Run the **code-reviewer** subagent on `git diff origin/main...HEAD`.
3. Fix every 🔴 and 🟡 finding. Fix 🟢 nits only when they are cheap.

## 3. Ground truth and the fingerprint

Check the changed files (`git diff --name-only origin/main...HEAD`):

- A changed task prompt, input, pin, probe, rubric, answer key or grading file is a change to the test. It belongs in its own PR that names the tasks it changes. If this branch mixes one in with other work, stop and tell the person.
- `python tools/check_fingerprint_note.py` must pass: a branch that changes a fingerprinted file needs a CHANGELOG line that mentions the task fingerprint.
- `tasks.public.json` and `USE_CASES.md` are regenerated, never edited by hand.

## 4. Loop until everything passes

Repeat until all four pass. Judge each by its exit code, never by output piped through `tail` or `head`.

```bash
python -m ruff check .
shellcheck -S warning $(git ls-files "*.sh")
PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring python -m pytest -q <the test files for what changed>
```

- Block the credential store as shown: some tests would otherwise decrypt answer material into this process.
- Re-run the code-reviewer after each round of fixes.
- Then run the full suite once, in the background (it takes about seven minutes), and wait for its exit code:
  `PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring python -m pytest -q`
- A failure is fixed at its cause: never skip, deselect or loosen a test to get green.

## 5. Report

Follow CLAUDE.md's writing rules. One sentence first: where the branch stands and what the person does next. Then the results, one line each:

```
Branch <name> is rebased on main and passes every check. Push it with:

  git push --force-with-lease

- ruff, shellcheck: pass
- review: no 🔴 or 🟡 findings
- tests: full suite passed (exit 0)
- ground truth: unchanged | changed: <tasks>, CHANGELOG notes the fingerprint
```

Mention the biggest fix only if the person should look at it. No AI attribution anywhere: not in commit messages, PR text or comments.
