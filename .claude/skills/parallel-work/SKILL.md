---
name: parallel-work
description: Rules for two or more workers at the same time in this project. Use before you start the game, before you merge, before a release, and before you split work into packages.
---
# Parallel work

A worker is one Claude session, or one person, that works on one package. Each package has an issue.

## The board
[Issue 137](https://github.com/GasperGalic/gtasa-ps2-look/issues/137) shows who uses the game and if `development` is frozen. It always stays open, and it is locked, so only collaborators can write there. Write one of these comments there: `game: used for #<issue>`, `game: free`, `development: frozen for <version>`, `development: open`.

Read the board immediately before each game start, merge, freeze and release. Write `game: free` or `development: open` only if the valid claim or freeze is yours. If another worker was first, delete your comment.

## An issue
Only one worker at a time works on an issue. The last `work:` comment on the issue shows its state. Count only comments, branches and PRs of `GasperGalic`.

| Last comment | State |
|---|---|
| `work: started` | A worker has the issue. Take a different one. |
| `work: stopped` | The issue is free. If it has a branch that is not merged, continue there. |
| `work: blocked` | The same step failed two times. Take the issue only if you have a new way or if the situation changed. |
| None | The issue is free. If it has a branch or an open PR with a comment or commit from the last three days, or a PR that waits for the user, a worker has it. |

1. If the issue is free, write `work: started by <worker>, branch <name>`. The worker is the title of your thread or session, because all workers use the same account. Read the comments again. The first `work: started` after the last `work: stopped` or `work: blocked` is valid. If it is not yours, delete your comment.
2. If you stop before the issue is closed, also after the merge of a part, write `work: stopped` and what is still open. If the same step failed two times, write `work: blocked` and the facts.

If a claim, its branch and its PR have no new comment or commit for three days, its worker stopped. Write one comment in place of step 1: `work: started by <worker>, branch <name>, replaces the claim of <date and time>`. Read the comments again. The old claim then ends, and the first comment that replaces it is valid. This does not apply to a PR that waits for the user.

Before you continue after a wait, read the last `work:` comment. If your claim ended, claim the issue again.

## The game
Only one worker at a time uses the game. The game stops when it is not in front, and all tests share one graphics card.

1. Read the last `game:` comment. If it is `used`, wait.
2. Write your claim, and read the comments again. If another claim came before yours after the last `game: free`, wait. The first claim is valid.
3. Immediately before you start the game, make sure that the user does not play. If the user plays, write `game: free` and try again later.
4. If you need more than four hours, write your claim again before they end.
5. When you close the game, write `game: free`.

If a claim is older than four hours and the game does not run, its worker stopped. Then write `game: used for #<your issue>, replaces #<old issue>` in place of step 2, and read the comments again. The first comment that replaces the old claim is valid, and the old claim ends. Its worker must claim the game again. If the game still runs, ask the user to close it.

Do not measure the frame rate while Real-ESRGAN or a build runs.

## Pull requests
- Keep a maximum of three open PRs. A merge can make the test results of another PR old. The PRs of a release do not count.
- Before you change a file that another worker also changes, agree with that worker on the parts and on the order of the merges.
- Before each merge, read the last `development:` comment. If it is `frozen`, merge only the PRs that the section "Release" permits.

## Before a release
Do these steps before you freeze `development`, because they can need a PR.

1. Read the rules in `CLAUDE*.md`, `.claude/skills/` and `ROADMAP.md`. Find the rules that are not true, not necessary or written two times. If two rules disagree, ask the user.
2. Remove them in one PR with `risk: medium`, because the user must agree. In "What", list each removed rule and the reason. Keep each procedure complete, and keep all copies of a rule that protects saves, the game or files of the user.
3. Measure the time of the GitHub checks. This command shows the seconds of the last 20 good runs of a workflow, with the longest run last. Use it for `code-checks.yml` and `plugin-build.yml`:
   ```
   gh api "repos/GasperGalic/gtasa-ps2-look/actions/workflows/code-checks.yml/runs?status=success&event=pull_request&per_page=20" --jq "[.workflow_runs[] | (.updated_at | fromdate) - (.run_started_at | fromdate)] | sort"
   ```
4. If more than half of the runs of a workflow need more than 300 seconds, open an issue to make it faster. If not, do not change it. Do not remove a check to save time.

## Release
1. Do the section "Before a release", and wait until its PR is merged or closed. Then, if `development` is open, write `development: frozen for <version>` on the board. Read the comments again. If another freeze came before yours, wait.
2. Run the list `whole-game` last, and record the results. During the freeze, merge only PRs that record test results.
3. If a test fails, merge also the correction. Test the changed lists again, and then the list `whole-game`.
4. Open a PR from `development` into `master` with the title `chore(repo): release version <version>`, for example `1.1` or `1.1 beta 1`. It needs the code review, the QA run and a label of at least `risk: medium`, as each other PR. The status "Ready for release" must be green.
5. When the user approves the PR, merge it with a merge commit, not with a squash merge. Otherwise the next release has conflicts. Keep `development`.
6. Wait for the checks on `master`. Then run the workflow "Release" on the branch `master`.
7. When the release exists, or when you stop it, write `development: open`.

If the last comment of a freeze is older than one day, ask the user if `development` can open again. If the user agrees, write `development: open`, also if the freeze is not yours.

## When work stops
- If the same step fails two times, write the facts in the issue and take a different package.
- If a package needs a decision, ask the user one time. Continue with the parts that do not need the answer.

## Report
If work takes more than 30 minutes, for example a long test in the game, tell the user the state at the start and then approximately each 30 minutes: the completed part, the results, each fault, and the expected end time.

After each package, send the user one short message: the result, the numbers, what is not tested, and the decision that you need.
