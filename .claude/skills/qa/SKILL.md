---
name: qa
description: The QA run of this project, after a code review without problems and before the merge. Use it for each PR that changes a plugin, a tool in tools/install or tools/sharp-hud, or README.md.
---
# QA run

The code review reads the code. The game tests examine the situations that we planned. The QA run uses the result as a player does, and looks for the problems that nobody planned.

## Before you start
1. Make sure that the last commit has a code review without problems.
2. Read the PR title and `README.md`, but not the code. A player does not know the code.
3. If you need the game, use the skill `parallel-work`. Make a backup of the saves and of `gta_sa.set`.

## The run
1. **Install:** do each step of `README.md` for this part, word for word. Use the files of the last commit. Write down each step that is missing or not clear.
2. **Normal use:** use the part for its purpose, for a minimum of 10 minutes in the game. For a tool or a document, run each command that changed and open each link that changed.
3. **Try to break it:** select a minimum of three items that fit the part:
   - Use it at a bad moment: in a menu, in a car, in water, in a cutscene, in a mission, when CJ dies.
   - Use it two times, very quickly, or with a second key at the same time.
   - Load another save, change the resolution, or change to another program and back.
   - Use it without the mods that it needs, or with an old `.ini` file.
   - Give a tool a wrong folder, a folder without write access, or a path with spaces.
4. **Other parts:** look at two parts of the game near the change that must stay the same.
5. **Remove:** do the steps to remove the part. The game must then be as before.

Do not force a save during a mission. Do not use the launcher saves.

## The result
Submit a GitHub review on the last commit, with the event `COMMENT`. The first line is always `QA: <number> problems.` A check reads it.
```
QA: 1 problem.

- **Used:** what you did, with the time in the game.
- **Tried to break it:** each item and its result.
- **Problem:** what a player sees, and how to repeat it.
- **Not tried:** what you left out, and the reason.
```
- Write only what you did and saw. If you did not do a step, write it in "Not tried".
- If you find a problem, correct it, push, and do the code review again. Then repeat the QA steps that the correction can change, and submit a new result.
- A problem that is older than the PR does not count. Open an issue for it, and name it in the result.
- If a problem can come back, add a situation to the list in `game-tests/` or a test.
- The result stays valid until a part for the user changes. After a merge of `development` that changes such a part, do a short run for the parts that changed.
