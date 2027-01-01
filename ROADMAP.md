# Roadmap and release rules

The goal is a retro game on a modern screen: a cleaner look with the original feel.

## The look rule
**Clean the window. Do not repaint the view.**

- Remove blur, wrong sizes and faults.
- Do not change shapes, colours, mood or haze. The PS2 game is the reference, not the PC version.
- From now on, keep each new feature off by default if the original game does not have it. The parts that are installed now keep their current default. Corrections and the sharp HUD, menus and text are not new features.
- Keep the original textures of characters. Use only a higher render resolution and anti-aliasing to make them clearer. Do not upscale them.

Test for each version: compare the new recording with the last one and with the baseline. If the new one feels like a different game, remove the change. A correction that brings back the PS2 look is permitted.

## When a release is ready
1. The batch is closed. All its issues are done or moved to a later release.
2. All checks pass on `development`.
3. `development` is frozen, as the skill `parallel-work` tells. Each situation in `game-tests/` has passed with the version of the release, and no issue has the label `not tested`. The PS2 look and feel stays.
4. If the picture changed, the fixed route is recorded with the same save, time of day and weather as before.
5. The user approves the PR from `development` into `master`. Then the workflow "Release" makes the release from `master`. It stops if a part is not tested. It contains only the plugins for version 1.0, not ClassicWide. Do not make a release or a version tag by hand.
6. The release has a version tag and short change notes. If there is a new recording, it also has the comparison video.

### Version numbers
| Number | Contents |
|---|---|
| 2.0 | All results of roadmap version 2 are done. The other versions use the same system. |
| 1.1, 1.2 | A new batch of changes |
| 1.0.1 | Corrections only |

### Stages
The stage tells how complete a version is. It does not permit untested parts: each release obeys all the rules above, also an alpha.

| Stage | Tag | Meaning | For |
|---|---|---|---|
| Alpha | `v2.0-alpha.1` | Some goals of the version are still open. | Us and players who want to see early work |
| Beta | `v2.0-beta.1` | All goals are done. We add only corrections. | Players who help to find faults |
| Release candidate | `v2.0-rc.1` | We know no important fault. It becomes the stable version if nobody finds one. | Players who want to try it first |
| Stable | `v2.0` | The finished version | All players |

- A version such as 2.0 has a minimum of one beta and one release candidate. Versions such as 1.1 and 1.0.1 can be stable immediately.
- A version never goes back to an earlier stage. A new feature goes into the next version.
- In the workflow "Release", select the number and the stage. It selects the last number of the tag, and marks each version before stable as a pre-release. GitHub then continues to show the last stable version as "Latest".

### Fixed route
Make one recording of version 1.0 without mods. This is the baseline for all versions.

- Keep SeparateSaves and a loader for `.asi` files. Without them, the game uses the launcher saves.
- Before you start the game, make a copy of the saves and settings of both versions. After the recording, restore those of version 1.0. Make sure that those of the launcher version did not change.
- Use one save for all recordings. Keep a copy of it outside the repository, and do not delete it after a test.
- The baseline shows sharpness and faults. For colours, sky and light, compare with the PS2 game.

Load a save that is after the first mission, with CJ on foot and not in a mission. Then run `python -m tools.auto.fixed_route <process id> <new folder>`. CJ glides along the route at a slow game speed, without traffic and people, so that the pictures of two versions show the same places. The script has the exact places.

| Scene | Hour | Weather |
|---|---|---|
| 1. Grove Street at dusk | 20:00 | 4, cloudy |
| 2. Freeway in Los Santos by day | 12:00 | 4, cloudy |
| 3. City at night in the rain | 23:00 | 8, the rain of San Fierro. Los Santos has no rain of its own. |
| 4. Minimap and weapon icons | 12:00 | 4, cloudy |

- The script records only the weapons that CJ has, and prints their number. For all icons, use a save with a weapon in each slot.
- Use the same resolution for both versions. The game without mods refuses 3840x2160. For the first recording, this limit was removed only in the memory of the running game. Without mods, the picture is stretched on a wide screen.
- Do not use extra-sunny weather, because its heat haze moves the picture.

## Versions
The roadmap gives direction. Other ideas that obey the look rule are welcome.

Versions 1 to 5 are the plan. Versions 6 to 10 are an ambition and can change.

| Version | Name | Result |
|---|---|---|
| 1 | Solid base | The current issues are done or moved to a later version. The picture is correct on a wide screen. |
| 2 | True PS2 look | The colours, sky, lighting and effects that the PC version lost are back. |
| 3 | Sharp screen | The HUD, menus, maps and text are sharp, with their original shapes. |
| 4 | Los Santos | The signs, roads and walls are clean. This proves the method for one city. |
| 5 | The whole state | San Fierro, Las Venturas and the countryside are clean too. |
| 6 | People and cars | Characters are clearer with their original textures. Cars are cleaner on their original models. |
| 7 | Smooth | The game has high frame rates, good controller support, clean sound and the original handling. |
| 8 | Easy for everyone | One simple installer sets up everything. It contains no game files. |
| 9 | Built with fans | Other people add work, and our checks protect the look. |
| 10 | The game as you remember it | The full story is sharp from start to end, with no visible fault. |

### Goals with numbers
Sharpness and quality of life are the main goals. For the PS2 look and for 120 fps, use the results of other projects.

Each goal has a number, and a program measures it. The limits are proposals. Change a limit only with a reason in its issue.

| Version | Goal | Done when |
|---|---|---|
| 2 | [Short haze of the PS2 game](https://github.com/GasperGalic/gtasa-ps2-look/issues/129), as an option that is off by default | Los Santos ends at 450 m with the option. A new issue then has the exact values of all eight zones, which need a disc. |
| 2 | [A score for the PS2 look](https://github.com/GasperGalic/gtasa-ps2-look/issues/130) | 12 fixed views have a colour difference to the PS2 game that repeats within 0.5 (ΔE 2000). This proves the measurement, not the look. After the first scores, set a maximum for version 2 in the issue. The proposal is an average of 3 or less, later for 100 views. |
| 3 to 5 | [Sharp pictures at each size](https://github.com/GasperGalic/gtasa-ps2-look/issues/132), at 1440p and 4K | One program passes all 222 picture files. The minimap has less than 100 false lines and 0 wrong pixels. After that, do the streets of one city. |
| 7 | [120 fps with Renewed120](https://github.com/GasperGalic/gtasa-ps2-look/issues/131) | The game has 120 fps at 1440p, and all test lists pass. Situations that name 30 fps then use 120 fps. With the same inputs, a car stops within 1 m of its place at 30 fps, in 10 of 10 runs. |
| 9 | [Our parts in other games](https://github.com/GasperGalic/gtasa-ps2-look/issues/134), first the GPS line | A release of another project contains one of our parts. |
| 10 | [F6 in each story mission](https://github.com/GasperGalic/gtasa-ps2-look/issues/133), from 11 to 112 | A program starts each mission, lets it fail and presses F6. It finds no fault in three nights. Quick load and autosave come after that. |

- **Order:** First release version 1.0. Then do the haze and 120 fps, because other projects already did most of this work. Then do the score. A release of version 2 does not wait for 120 fps. The check program for the pictures can start at once, but merge it after the release.
- **120 fps:** The user decided on 1 January 2027 that 30 physics steps per second stay, and that the installed game draws 120 pictures per second. To undo it, remove `Renewed120.asi` and `FusionFixStart.asi`, and set `FPSLimit = 30` in `GTASA.FusionFix.cfg`. Our releases do not contain Renewed120. Thus the game tests of a release stay at 30 fps, without Renewed120, until version 7.
- **Blocked:** The exact haze zones, the comparison of the map files and the PS2 pictures need a PS2 disc. We have none. The code of sa_modern has the zones, but we do not copy its code or lines from disc files. The test with 450 m needs no disc. If the score is the only open goal of version 2, the user decides if it moves to a later version.
- **After the score, the user decides:** Does version 1.0 of the PC game stay the base? Is the short haze on by default?

### Work with other projects
- Use only published facts, measurements of the running game and data from the player's own disc.
- Do not decompile the PS2 game. Do not copy code from sa_modern, `gtasa-ps2-matching` or `gtasa-windows-matching`, because it comes from decompiled code.
- Our licence is GPL-3.0. Thus we can use code from [Renewed120](https://github.com/rxmii6z/Renewed120) and from the [PS2 recompilation](https://github.com/batinium/gta-sa-ps2-recompiled), which have the same licence. Use only code that their authors wrote, not code that a tool made from the program of the game.
- Do not write in other projects without the approval of the user.

### Limits and decisions
- **Versions 4 and 5:** The original world textures stay the default. Sharper textures are optional, in their own Mod Loader folder.
- **Version 6:** Car interiors are part of this version. Remove blur from their original textures and use anti-aliasing. Do not upscale them or add new detail.
- **Version 7:** The physics stay at 30 steps per second. Only the number of pictures changes.

### Story co-op
Two people play the story together on two PCs, with the existing mod SA:COOP. [Issue 48](https://github.com/GasperGalic/gtasa-ps2-look/issues/48) has the findings and the plan.

1. After version 1, do a small trial.
2. If the trial passes, add co-op to the installer in version 8. Keep it off by default.
