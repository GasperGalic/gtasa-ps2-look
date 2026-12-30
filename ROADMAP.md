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
2. All checks pass on `main`.
3. Each situation in `game-tests/` has passed with the version of the release, and no issue has the label `not tested`. The PS2 look and feel stays.
4. If the picture changed, the fixed route is recorded with the same save, time of day and weather as before.
5. The workflow "Release" makes the release. It stops if a part is not tested. It contains only the plugins for version 1.0, not ClassicWide. Do not make a release or a version tag by hand.
6. The release has a version tag and short change notes. If there is a new recording, it also has the comparison video.

### Version numbers
| Number | Contents |
|---|---|
| 2.0 | All results of roadmap version 2 are done. The other versions use the same system. |
| 1.1, 1.2 | A new batch of changes |
| 1.0.1 | Corrections only |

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

### Limits and decisions
- **Versions 4 and 5:** The original world textures stay the default. Sharper textures are optional, in their own Mod Loader folder.
- **Version 6:** Car interiors are part of this version. Remove blur from their original textures and use anti-aliasing. Do not upscale them or add new detail.
- **Version 7:** The game stays at 30 fps until we have a solution for the physics that depend on it.

### Story co-op
Two people play the story together on two PCs, with the existing mod SA:COOP. [Issue 48](https://github.com/GasperGalic/gtasa-ps2-look/issues/48) has the findings and the plan.

1. After version 1, do a small trial.
2. If the trial passes, add co-op to the installer in version 8. Keep it off by default.
