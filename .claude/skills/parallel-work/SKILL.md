---
name: parallel-work
description: Rules for two or more workers at the same time in this project. Use before you start the game, a long build or a release while other work is open, and before you split work into packages.
---
# Parallel work

A worker is one Claude session, or one person, that works on one package. Each package has an issue.

## The game
- Only one worker at a time uses the game. The game stops when it is not in front, and all tests share one graphics card.
- Before you start the game, make sure that the user does not play and that no other worker uses it.
- Do not measure the frame rate while Real-ESRGAN or a build runs.

## Pull requests
- Keep a maximum of three open PRs. A merge can make the test results of another PR old.
- Before you change a file that another worker also changes, agree with that worker on the parts and on the order of the merges.

## Release
1. Tell all workers that `main` is frozen. Do not merge until the release is done.
2. Run the list `whole-game` last, and record the results. The PR with these results is the only permitted merge.
3. Make the release. Then tell all workers that `main` is open again.

## When work stops
- If the same step fails two times, write the facts in the issue and take a different package.
- If a package needs a decision, ask the user one time. Continue with the parts that do not need the answer.

## Report
After each package, send the user one short message: the result, the numbers, what is not tested, and the decision that you need.
