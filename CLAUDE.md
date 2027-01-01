# GTA San Andreas: PS2 look and quality of life

## Rules for this file
- All project rules belong in this repository, not in the settings of the Claude app or in chat messages. Then each person who works on the project has the same rules. When the user gives a new rule, add it here or in a skill.
- Use the official `claude-md-management` plugin to check and change `CLAUDE*.md` files.
- `verify.py` limits each file to 200 lines and 10 KB. When it gets close, move a section to `CLAUDE-<topic>.md` in this folder and link it here.
- Keep only what is needed to work. Test results belong in `NOTES.md`. Remove a statement there when it is not true now.

## Goal
Resolve all open GitHub issues and improve the game autonomously. Keep the original **PS2 look and feel**, and add quality-of-life features.
What the user has decided:
- World textures stay original. A sharper texture pack is only an optional trial, in its own Mod Loader folder.
- The HUD, minimap, icons and text must be sharp at 1440p, with the original shapes and colours.
- Keep full anti-aliasing (8x) in effect.
- Give the game as much memory as it can use, but keep it capped and tidy.
- Work autonomously; simulated long sessions are welcome.

## Writing and code rules
- Use Simplified Technical English for messages to the user, commits, PRs and documents: `.claude/skills/simple-english`.
- Before each issue, branch, commit or PR, use `.claude/skills/commit-and-pr`. Do not add Claude attribution.
- Before you start the game, merge a PR or make a release, use `.claude/skills/parallel-work`. Another worker can use the game, or `main` can be frozen for a release.
- Run the `code-review` skill after each push to a PR, also after a small correction, and submit each result on the PR. Do not merge a commit without a clean review.
- After a clean review, use the skill `qa` if the PR changes a part for the user: a plugin, an install or picture tool, or `README.md`. Use the result as a player does, and try to break it.
- Each graphical change shows before and after pictures in its PR, in the section `## Before and after`. Look at them near and far, and judge the result yourself. If you are not sure, ask the user. The skill `commit-and-pr` has the steps, and a check finds a missing section.
- Code obeys the Google style guide of its language (Python, C++, Shell). Run `python tools/checks/verify.py` before you finish. Add `--build` if a plugin changed. The tools are in `.venv`: `pip install -r tools/checks/requirements.txt`.
- Put a blank line between the steps of a function, for example read, calculate and write. Do not write compact blocks of code. If a step is not clear, make it a function with a clear name. The code review checks this.
- Do not write comments or docstrings in code. Use clear names. A comment can only be a web address, for example of a bug in a library. Put other facts that code cannot show in `NOTES.md`.

## Where things are
| Path | What it is |
|---|---|
| Folder of version 1.0 US | **The game we mod**. Keep it outside `Program Files`, so that it needs no admin rights. |
| Folder of the launcher version | Has ClassicWide v3. Leave it alone. |
| `Documents\GTA San Andreas 1.0 User Files` | Saves and settings of the modded 1.0 |
| `Documents\GTA San Andreas User Files` | The user's launcher saves. **Never change them.** |

In this repository:
- `plugin-1.0/`: our plugins for 1.0 (SeparateSaves, QuickSave, SmoothTextOutline, RestartMission, RoadGuide, CollectibleFinder, SharpLetters, CleanLeaves, NightColours, SoundWaitFix). `trial/` has FusionFixStart, which only a game with Renewed120 needs: the installer and the release do not take it. Game addresses are only in `plugin-1.0/game/`.
- `plugin-launcher/`: ClassicWide, for the launcher version only
- `tools/sharp-hud/`: makes the sharp minimap, icons, text, moon, gang tags, menu and loading pictures from the game's own files
- `game-tests/`: the situations to test in the game and their results. A release needs all of them.
- `tools/checks/`: `verify.py` and its checks. The git hooks and the workflows use them.
- `tools/install/`: copies our plugins into the game folder and removes them. `parked_cars.py`, `car_decals.py` and `short_haze.py` add the parked cars, car decals and optional short haze of the PS2 game.
- `tools/auto/`: scripts that drive and measure the running 1.0 game. `tools/launcher/` is for the launcher version. `tools/shared/` is for both.
- `README.md`: setup and settings for users
- `docs/guide.html`: interactive decision tree for the user. Update it when a part moves or a new part comes.
- `NOTES.md`: facts and test results that are true now
- `ROADMAP.md`: the look rule, the release rules and the plan to version 10. Read it before you add a feature, change how the game looks or make a release.

## Installed in 1.0
| Mod | Notes |
|---|---|
| Fusion Fix | Uses its own `vorbisFile.dll` as loader. Crashes at startup with `dinput8.dll`. |
| Renewed120 1.0.2 | 120 pictures per second. `FpsCap=120`, `EffectTiming=1`, `Telemetry=0`. Needs `FPSLimit = 0` in Fusion Fix. |
| FusionFixStart | Ours, from `trial/`. Without it, Renewed120 crashes Fusion Fix at the start. |
| SilentPatch | Bug fixes. Cosmetic extras off. |
| Mod Loader 0.3.10 | Loads `modloader\PS2 colours` |
| Open Limit Adjuster 2.0.9 | `MemoryAvailable` sets the map cache size |
| Project2DFX | Restrained: distant city lights, no light pools, no distant traffic |
| SkyGfx 4.2b | PS2 preset with `usePCTimecyc=0`; colours come from the game's own `timecycp.dat` |
| SeparateSaves | Ours. Gives 1.0 its own save folder. |
| QuickSave | Ours. F5 opens the save menu when it is safe. Tested. |
| RestartMission | Ours. F6 starts a failed story mission again. |
| RoadGuide | Ours. F7 shows the road route on the minimap and the large map: off, your marker, or your marker and missions. |
| CollectibleFinder | Ours. F8 shows on the large map how many collectibles are left in each district, never the exact place. Off by default. |
| SmoothTextOutline | Ours. Removes the steps in the outline of area names, clock and money. |
| Sharp minimap, Sharp weapon icons, Sharp text, Sharp menus, Sharp moon, Sharp gang tags, Sharp plates | Ours. Seven folders in `modloader`, made by `tools/sharp-hud/build.py`. |
| SharpLetters | Ours. Lets the freeway signs and the license plates use the larger letters of Sharp moon and Sharp plates. |
| CleanLeaves | Ours. Removes the blue lines between the leaves of normal trees and pines. Works only with SkyGfx 4.2b. |
| NightColours | Ours. Gives the gym and some shops their dark colours at night. Has an effect only with SkyGfx. |
| SoundWaitFix | Ours. Ends the endless wait for the sound when a save loads or a cutscene starts. |
| Sharp Los Santos | Ours. Optional trial, made by `tools/sharp-hud/sharpen_city.py`. The user can delete it. |
| PS2 parked cars | Ours. Folder in `modloader`, made by `tools/install/parked_cars.py` from the user's map files and a mod pack. |
| 4 GB flag on `gta_sa.exe` | Keep a copy of the original exe. Map cache limit: 1024 MB. |

## Building and running
- In a new clone, run `git config core.hooksPath .githooks` and set `user.email` to the GitHub noreply address. The hooks find the usual private data, but not all of it, so also look at your changes.
- Build: run `plugin-1.0\build.bat` from PowerShell or cmd (Visual Studio 2022, x86). A "vswhere.exe" message is harmless. Commit the new `.asi` files and `build-record.json` with the source.
- Sharp HUD: `python tools/sharp-hud/build.py "<game folder>" "<game folder>\modloader" "<realesrgan-ncnn-vulkan.exe>"` (packages in `requirements.txt`). Shapes that do not enlarge well are drawn in `icon_shapes.py` and `card_back.py`.
- After each build, run `python tools/sharp-hud/check_pictures.py "<game folder>" "<game folder>\modloader"`
- Install: `python -m tools.install.plugins install "<game folder>"`. The game must be closed. It keeps the `.ini` files of the user.
- Our plugins must check the exe (PE timestamp `0x427101CA`) and do nothing on any other version.
- Run the scripts from the repository folder as modules: `python -m tools.auto.inspect_game <process id> fps`.
- `tools/auto/launch_game.ps1` starts the game and accepts the display dialog. Add `-Keys "m:-3000,-3000 w:1"`, then run `tools.auto.start_new_game`.

## Testing rules
- Change one thing at a time and test in the game before calling it done. Record the results in `game-tests/`.
- Before a test for `game-tests/`, switch 120 fps off, and switch it on again after it: `NOTES.md`, section "120 fps with Renewed120". Our releases do not contain Renewed120.
- Check the game isn't already running; the user may be playing. Only close a game you started.
- The game pauses without focus, so tell the user before long tests.
- Never force a save during a mission: that save crashes on load, even without mods.
- Afterwards: delete test saves, check that the launcher saves are unchanged, and restore `gta_sa.set` if a test changed it.
- Long runs: `python -m tools.auto.long_run <process id> <gta_sa.exe>` logs frame rate, memory, map cache and free address space.
- Repeated tests in `tools.auto`: `launcher_saves`, `check_plugins_loaded`, `save_and_load` and `check_keys` (F5, F6, F7). Each one shows its use when you start it without values. Judge the look and the sound yourself.
- Extra-sunny weather has heat haze, which moves the picture. Use weather 1 for sharpness comparisons.

## Limits
- 30 physics steps per second stay, because the handling depends on them. Renewed120 draws 120 pictures per second between them. Without Renewed120, the game must stay at 30 fps.
- The game is 32-bit: 2 GB of address space, or 4 GB with the large address aware flag.
- Save files from the launcher version crash 1.0.
- ScriptFixSA (beta, not installed) can't use saves made with the original scripts. Ask before adding it.
- Never commit game files, third-party mod files, saves or `dis.txt`. Don't download or distribute game exes.

## Game addresses
The code is the only list of the 1.0 addresses: `plugin-1.0/game/` for the plugins and `tools/auto/game_memory.py` for the tools. `NOTES.md` has the addresses of the launcher version.
