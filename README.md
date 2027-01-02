# GTA San Andreas: PS2 look, sharp picture, quality of life

This project improves GTA San Andreas for a modern PC. It keeps the look and feel of the PS2 game.
It contains our own plugins and our tools. It does not contain game files, or mods and settings files by other people. `NOTES.md` lists the mod settings that we changed.

Open `docs/guide.html` in a browser to find the correct folder, command and test for a change.
`ROADMAP.md` has the plan to version 10, the rule for the look and the rules for a release.

## Parts
| Folder | Contents |
|---|---|
| `plugin-1.0/` | Plugins for version 1.0 US |
| `plugin-launcher/` | ClassicWide, for the Rockstar launcher version only |
| `tools/sharp-hud/` | Makes a sharp minimap, icons, text, menus, cards, race maps, moon and gang tags from your own game files |
| `tools/install/` | Copies our plugins into the game folder and removes them. Adds the missing parked cars, car decals and short haze of the PS2 game. |
| `tools/auto/` | Controls and measures version 1.0 during tests |
| `tools/launcher/` | Tools for the launcher version |
| `tools/shared/` | Parts that the tools of both versions use |

## Before you install
You need version 1.0 US of the game and Python 3.12 or newer. Keep a copy of the game folder. If you also play the launcher version, keep a copy of its saves and settings: `Documents\GTA San Andreas User Files`. Then install these parts of other people:

1. **Loader for `.asi` files:** without it, the game does not load our plugins, and you see no error. The game then uses the saves of the launcher version, so do not load or save a game before the loader works. Use [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader). Its release `Win32-latest` has the file `vorbisFile-Win32.zip`, which contains `vorbisFile.dll`. In the game folder, rename the original `vorbisFile.dll` to `vorbisHooked.dll`. Then copy the new `vorbisFile.dll` there. If `vorbisHooked.dll` is already there, do not rename a file: replace only `vorbisFile.dll`. Fusion Fix brings this loader, so with Fusion Fix you can skip this step.
2. **Mod Loader:** you need it for the sharp pictures, the parked cars and the car decals. Download `modloader.zip` of version 0.3.10 from [Mod Loader](https://github.com/thelink2012/modloader). Copy `modloader.asi` and the full folder `modloader`, with its folder `.data`, into the game folder. If files are missing, the game closes at once.
3. **4 GB flag:** with it, the game can use 4 GB of memory and not only 2 GB. You need it for 4K and for the sharper textures of Los Santos. Start [4GB Patch](https://ntcore.com/4gb-patch) and select `gta_sa.exe`.

After you install our plugins, examine the loader:

1. Is the folder `Documents\GTA San Andreas 1.0 User Files` already there from an earlier installation? Then rename it to `My 1.0 saves`.
2. Start the game to its main menu. Do not change an option. Then close the game.
3. If the folder `GTA San Andreas 1.0 User Files` is there now, the loader works. If not, do the step for the loader again.
4. If you renamed your folder, rename the new folder to `Test`, and rename `My 1.0 saves` back to `GTA San Andreas 1.0 User Files`.

Sometimes the game closes during the intro film. This also occurs without mods. Start the game again.

## Install the plugins
Close the game. Then run one of these commands from the folder of this project:

| Command | Result |
|---|---|
| `python -m tools.install.plugins check "<game folder>"` | Shows which of our plugins are installed. It changes nothing. |
| `python -m tools.install.plugins install "<game folder>"` | Copies new and changed plugins. Your `.ini` files stay as they are. |
| `python -m tools.install.plugins remove "<game folder>"` | Removes our plugins, but not SeparateSaves. Without it, the game uses the saves of the launcher version. SharpLetters stays until you delete the folders `Sharp moon` and `Sharp plates` in `modloader`. |

If a plugin was different from the one in this repository, its last version is in `_replaced files\our plugins`. To go back, copy it into the game folder.

## QuickSave
Press F5 to open the save menu. You must stand on the ground, outdoors, and not be in a mission.
`QuickSave.ini`: `Key` is a Windows key code. For example, 116 is F5 and 121 is F10. Do not use 117 to 119, because our other plugins use F6, F7 and F8.

## RoadGuide
F7 shows the road route to a target on the minimap while CJ drives. It has three steps: off, your marker (red line), and your marker and missions (gold line for a mission). It is off by default. The large map shows the full route, also when CJ is on foot.

`RoadGuide.ini`: `Key` is a Windows key code, as in `QuickSave.ini`. `Mode` keeps your last choice.

## CollectibleFinder
F8 shows on the large map how many collectibles are left in each district. It is off by default. The number is in the centre of the district and does not show the exact place, so you must still search. A collectible outside all districts counts for the nearest district. A number goes down when you finish a collectible.

| Number | Collectible |
|---|---|
| Green | Gang tags that you did not paint |
| Blue | Snapshots. Take a photo of each one. |
| Gold | Horseshoes |
| White | Oysters |

`CollectibleFinder.ini`: `Key` is a Windows key code, as in `QuickSave.ini`. `Show` keeps your last choice.

## RestartMission
If a story mission fails, the plugin shows "Press F6 to start the mission again." for a short time. You can press F6 for 30 seconds. F6 puts you back at the start and starts the mission.

- It works for story missions that start outdoors with a dark screen. It does not work for the races of the Race Tournament. Go to their marker again.
- It removes your wanted level. It gives back the weapons, ammo, health and armour that you had at the first start, and the money that the hospital or the police took. It does not give back money that you spent.
- It does not change your saves. If you load a save, the offer goes away.

## SeparateSaves
Version 1.0 uses its own folder: `Documents\GTA San Andreas 1.0 User Files`. It cannot change the saves of the launcher version.

Did you use SeparateSaves without SilentPatch before this correction? Then your saves are in `Documents\GTA San Andreas 1.0 User Fi`. Close the game and rename this folder to `GTA San Andreas 1.0 User Files`. If a folder with this name is already there, do not replace it: copy only the saves (`GTASAsf*.b`) that it does not have.

## SmoothTextOutline
The game draws the black outline of its text with 8 copies of the text. At 1440p this shows small steps. The plugin adds copies between them and keeps the same width.

## CleanLeaves
SkyGfx draws the edges of leaves after the leaves. Thus the sky shows as blue lines between them. The plugin removes these lines from normal trees and pines. These trees become a little fuller and darker. Palms and bushes stay as they are, because they become too dark or get light patches. It has no settings, and it works only with SkyGfx 4.2b. With another version or without SkyGfx, it does nothing.

## NightColours
Some models have a shine or a second texture, for example the gym in Ganton. SkyGfx draws them in a different way than buildings. Thus they are too bright, and their windows stay white at night. The plugin lets SkyGfx draw them as buildings, as in the game without mods. It also corrects the shooting range, some shops and some buildings in Las Venturas. It has no settings. Without SkyGfx, nothing changes.

## SoundWaitFix
When a save loads or a cutscene starts, the original game waits for its sound without a time limit. If the sound does not answer, the game hangs. The plugin continues in these cases:

- **The sound file does not open:** the load continues at once. A cutscene starts after one second, without its sound. If a file only opens slowly, its sound still plays.
- **The game does not know that it is in front again:** the plugin corrects this after one second, and the sound works again.
- **No answer for another reason:** the game continues 10 seconds after the start of each wait. A cutscene can have two waits.

The time counts only while the game is in front. It has no settings.

## Sharp HUD
The tool enlarges the original images and keeps their shapes and colours. You need Mod Loader.

1. Install the packages: `pip install -r tools/sharp-hud/requirements.txt`
2. Get [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) and extract it. It enlarges the map and needs a graphics card with Vulkan.
3. Close the game.
4. Build the files: `python tools/sharp-hud/build.py "<game folder>" "<game folder>\modloader" "<Real-ESRGAN folder>\realesrgan-ncnn-vulkan.exe"`
5. Examine the files: `python tools/sharp-hud/check_pictures.py "<game folder>" "<game folder>\modloader"`. This takes approximately 2 minutes. The last line must be `Problems: 0`.

`Sharp menus` also has the cards, the race maps, the slot machine and the dance symbols. The build takes approximately 18 minutes. If you have an older `Sharp menus`, delete it before the build. After the next start of the game, `python tools/sharp-hud/check_used_pictures.py "<game folder>"` shows if the game uses all pictures. To remove a part, delete its folder: `Sharp minimap`, `Sharp weapon icons`, `Sharp text`, `Sharp menus`, `Sharp moon`, `Sharp gang tags` or `Sharp plates`.

`Sharp moon` also has the letters of the freeway signs, and `Sharp plates` has the letters of the license plates. Install the plugin `SharpLetters.asi` with them. Without it, the signs and plates show blocks.

### Optional: sharper Los Santos
This makes the ground and walls of Los Santos two times larger. The files use 659 MB. The build takes approximately 14 minutes:

`python tools/sharp-hud/sharpen_city.py "<game folder>" LA "<Real-ESRGAN folder>\realesrgan-ncnn-vulkan.exe" "<game folder>\modloader\Sharp Los Santos"`

The command in step 5 also examines these files, and then takes some minutes more.

To go back to the original textures, delete the folder `Sharp Los Santos`.

## Parked cars of the PS2 game
In most of Red County, the PC game has no parked cars. A mod pack has the places from the PS2 game. The tool `tools/install/parked_cars.py` adds 65 places for parked cars there and 2 in Los Santos. You need version 1.0 US, Mod Loader and a mod pack.

1. Download the mod pack [PS2 Features to PC](https://steamcommunity.com/sharedfiles/filedetails/?id=1349985839) of 2021. The zip file has 3.4 GB. Do not extract it and do not install it.
2. Close the game.
3. Make the folder: `python tools/install/parked_cars.py "<game folder>" "<zip file of the mod pack>"`

The tool reads only 14 small map files from the zip file. It adds the places to copies of your own map files, in `modloader\PS2 parked cars`. The original files do not change. Then you can delete the zip file. To remove the cars, close the game and delete the folder.

## Decals of two cars
In the PC game, two cars have wrong decals, because their pictures lost the transparency. You need version 1.0 US and Mod Loader.

- **Sandking:** it has white areas in the places of its sponsor names. Another car of the game has the same picture without this fault, so your game files are sufficient.
- **Bloodring Banger:** its numbers are on white plates, and there are black areas near the roof. The lost part is not in the PC game. An old mod has it from the PS2 game.

1. Close the game.
2. For the Bloodring Banger, download [SA Bloodring&Sandking TXD fixes](https://www.gtagarage.com/mods/show.php?id=516). Extract the file with WinRAR or 7-Zip, because the `tar` command of Windows makes damaged files. Do not install the mod.
3. If the folder `modloader\PS2 car decals` is already there from an earlier version, delete it.
4. For the two cars: `python tools/install/car_decals.py "<game folder>" "<bloodra.txd of the mod>"`. For the Sandking only: `python tools/install/car_decals.py "<game folder>"`

The tool writes corrected copies to `modloader\PS2 car decals`. The original files do not change. To go back, close the game and delete the folder.

## Short haze of the PS2 game
In the PS2 game, the view in Los Santos ends at 450 m. In the PC game, it ends at 600 to 800 m in most types of weather. This option brings back the shorter view in Los Santos. Far towers then fade softly into the haze. When you fly higher than 250 m, the view is as long as before, so that you see the city. It is not installed by default. You need version 1.0 US and Mod Loader.

1. Close the game.
2. Make the folder: `python tools/install/short_haze.py "<game folder>"`

The tool makes only the folder `modloader\PS2 short haze`. It calculates the area from your own file `data\info.zon`. To go back to the longer view, close the game and delete the folder.

## Sharper picture: 4K on a 1440p monitor
The game can draw at 3840x2160, and the graphics card then makes the picture smaller for the monitor. Leaves, fences and wires flicker less, and the original textures do not change. Use it together with the 8x anti-aliasing of the game.

First make sure that your `gta_sa.exe` has the 4 GB flag, as in "Before you install". At 4K, the game used almost 2 GB of memory, and without the flag it can close when its memory is full.

1. In the NVIDIA Control Panel, open "Manage 3D settings" and set "DSR - Factors" to 2.25x. Windows then offers 3840x2160 on a 2560x1440 monitor.
2. In the game, open Options, Display Setup, Advanced, and select the resolution 3840x2160.

Windows also uses 3840x2160 while the game runs. If the frame rate goes below 30, go back to the resolution of the monitor.

## ClassicWide settings
| Setting | Function |
|---|---|
| `FixView` | 1 gives a correct widescreen picture |
| `FixHud` | 1 keeps the HUD and radar in their original proportions |
| `StreamingMemoryMB` | Memory for models and textures. The game uses 50. The maximum is 512. 0 makes no change. |
| `VehicleDetailPercent` | Distance for detailed vehicles, 100 to 300 |
| `RoundMoon` | 1 gives a round moon |
| `FixLoadingScreens` | 1 keeps loading screens in 4:3 |

## Build the plugins
Run `plugin-1.0\build.bat` or `plugin-launcher\build.bat`. You need Visual Studio 2022 with C++.

## Licence
Our plugins and tools are free software with the licence [GPL-3.0](LICENSE). You can use, change and distribute them. If you distribute a changed version, you must also publish its source code with the same licence.

The game and the mods of other people are not part of this repository. They have their own licences.
