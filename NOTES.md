# Facts and test results

This file has only facts that are true now. The Git history has the earlier versions.

## Version 1.0: mods
- Fusion Fix crashes at startup with `dinput8.dll` as the loader. It works with its own `vorbisFile.dll`. The original files are in `_replaced files`.
- Fusion Fix: HUD scale 1.0, original text shadow, key names as text, `LockRadioStation` = 1.
- The minimap uses the original size of 94 x 76. At 2560x1440 its ring is 301 x 265 pixels, so Fusion Fix does not stretch it to 16:9.
- `AnimatedCutsceneBorders` is 0, so the cutscene borders appear at once.
- SilentPatch: `SunSizeHack` is 0, because 1 makes the sun larger than in the original game.
- Project2DFX: `ViewDistance` is 0, because each metre of it moves the haze one metre away. With 300, the haze starts at 278 m and not at -22 m, and most of it is gone. With 0, buildings come out of the haze softly at 60 m/s, by day and at night.
- The other settings of Project2DFX: draw distance 1.5, detail 1.3, shadows 2.0, light size 0.7. There are no light pools. `DistantTraffic` is 0, because it drew car lights as specks at noon.
- SkyGfx: PS2 preset with `usePCTimecyc=0`. `modloader\PS2 colours\timecyc.dat` is a copy of the `data\timecycp.dat` of the game.
- To go back to the PC look, remove `skygfx.asi` and the folder `modloader\PS2 colours`.
- The 8x anti-aliasing is active at 2560x1440 with SkyGfx. A plugin for 16x anisotropic filtering changed no pixels, so it was removed.
- Real-ESRGAN uses the graphics card. The game went down to 23 fps during a build, so do not measure the frame rate then.
- CJ at the marker on Grove Street (2495, -1687) starts the cutscene of the first mission. Do not use this place for pictures.
- Extra-sunny weather has heat haze. It can look like ghost lines in a picture.
- The first weapon cheat code does not work in this game. For a test, change the cheat table at `0x8A5B58`.
- `stream.ini` has no effect: the game writes 50 MB over its value.

## Version 1.0: tests
- Save and load, sound output, menus, map, scope, moon, driving, jetpack and jet: pass.
- Opening cutscene: correct shape, letterbox bars and sound. Subtitles are correct.
- Saves 1 and 2 of the launcher version crash version 1.0.
- A save that is forced during a mission crashes on load, also without mods.
- Long run of 16 minutes over the full map: 30.0 fps, longest pause 55 ms, 1.29 GB from minute 6, map cache 412 MB, 2.4 GB free.
- Long run of 16 minutes over Los Santos with the sharper textures, at 3840x2160: 30.0 fps, longest pause 68 ms, 1.54 GB at most, map cache 667 of 1024 MB, 2.1 GB free. The memory is different in each run: another run had 314 MB in the map cache.
- Flight of 2.5 hours over the full map at 3840x2160: 30 fps, longest pause 186 ms, 986 MB, map cache 333 MB, 2.6 GB free, no hang. CJ died one time, so the flight had two parts.
- CJ dies sometimes in a long flight, because the police and the army attack the jet. `long_run` then stops.
- Without mods, the game closed in 1 of 10 starts, in the part of Windows that plays the intro film (`quartz.dll`, `apphelp.dll`). A new copy with only our plugins and Mod Loader closed in 2 of 7 starts, at the same place. The full installation had no such fault in 6 starts.
- With the 2 GB exe, only 422 MB of address space stayed free in the same run.
- Not tested: complete missions, sound by ear.

## Edges and resolution
- The game also runs at 3840x2160 with 8x anti-aliasing on a 1440p monitor, if Windows offers this resolution (DSR of the NVIDIA driver). A run of 16 minutes had 30 fps, a longest pause of 209 ms, 1968 MB of memory and a card load of 42% at most. The card used 2.9 GB of its memory. The HUD keeps its size. After five changes to another program, the picture, the resolution and the sound came back.
- At 4K, strong flicker of a far fence and palms decreased from 9.2% to 2.9% of the pixels. In still pictures, only far fences, leaves and wires are clearly better. Near trees and CJ are equal or a little softer.
- `zwriteThreshold` in `skygfx1.ini` stays at 128. The blue lines between leaves come from the depth of the edge pixels. With 176, the lines are a little weaker, but fence wires in front of palms get small gaps. From 224, parts of fences and tree trunks disappear.
- Alpha to coverage does not make leaves and wires better. With blending on, the outlines are double. With blending off and the second pass of SkyGfx hidden, most blue lines between leaves go away, but leaves and wires become thinner. For all draws, it makes the clock transparent and removes smoke.
- The game turns alpha test on and off together with blending. SkyGfx draws trees, fences and people in two passes: alpha of 128 or more with depth write, then the other pixels without it.
- CleanLeaves changes the two passes of SkyGfx for normal trees and pines only. The first pass draws pixels with an alpha of 200 or more without blending. The second pass draws all pixels with 255 / 200 times the alpha, with its own copy of the SkyGfx shader. It does not change SkyGfx. With `dualPass=0`, SkyGfx draws one time with the test "greater than 100". CleanLeaves does not change such a draw. The limit 200 is the nearest to the original: near trees are 7% darker and pines 9%, and they cover 3 to 4% more of the sky. With 128, they are 11 and 18% darker and cover 5 to 6% more. Palms stay as they are, because they become 13 to 18% darker and hard. Bushes near CJ get larger light patches, so they also stay. A higher limit shows more small light patches where leaves are in front of other leaves.
- The tree type of the game (flag `0x2000` in the `.ide` files) is also on grass, ferns, bushes and desert plants. `gta_tree_bevhills` has trees and palms, and `vgsn_nitree` has only palms. Thus CleanLeaves has a list of texture files and models.
- The game draws a tree that fades in through a different function, so CleanLeaves does not change it. At the end of the fade, the brightness changes by approximately 3%.

## Differences to the PS2 game
We have no PS2 disc, so we did not compare the files or the picture ourselves. The facts about the PS2 game in this file come from other projects:
- A list of the differences: https://new.tcrf.net/Grand_Theft_Auto:_San_Andreas/Version_and_Platform_Differences
- sa_modern has a list of 104 differences: https://github.com/Almamu/sa_modern/issues/5791. It compared the European disc v1.03 with PC 1.0. Its code comes from decompiled code, so use only its facts.
- Its results for the [colours and the filter](https://github.com/Almamu/sa_modern/blob/main/docs/journal/2026-12-24-1300-ps2fx1-ps2-visuals-post-effects.md), the [haze and the size of the sun](https://github.com/Almamu/sa_modern/blob/main/docs/journal/2026-12-26-0205-ps2lit1-sun-size-night-shine.md), the [shape of the sun](https://github.com/Almamu/sa_modern/blob/main/docs/journal/2026-12-25-1639-ps2fx2-ps2-visuals-coronas-fog-grass.md) and the [map files](https://github.com/Almamu/sa_modern/blob/main/docs/journal/2026-12-26-0900-ps2img2-ps2-asset-set.md).

What we know:
- The haze is shorter in the PS2 game. Its file `SEABED.IPL` has eight more zones (`tcyc` lines) for the view distance than the PC file. One zone is over all of Los Santos and ends the view at 450 m. At Grove Street at 18:00, the PC value is 800 m. The PC game has space for 32 zones and uses 8.
- A zone for the view distance has two corners, the distance in metres, a colour set with its strength, the length of the fade outside the zone, and a factor for the distance of objects. A zone can only make the view shorter. It does not move the start of the haze, so the haze becomes thicker. `short_haze.py` uses the limits of `LA` in `info.zon`. Only the 450 m come from the PS2 game: we do not know its limits, its fade and its factor. With a zone up to 900 m, the haze hides almost the full city from 300 m above it. Thus our zone ends at 150 m. The fade above a zone is one third of its length at the sides: it ends at 250 m, and 300 m outside the city.
- `STREAM.INI` of the PS2 game has `pe_bRadiosity` 1, `pe_lightchangerate` 0.0008 and `pe_lightingbasemult` 0.4. The PC file has no glow, 0.0005 and 0.5.
- SilentPatch already corrects the phases of the moon, the parachute, the double rear wheels of trucks and the blur of rotors.
- Radio icons in the audio menu: the game draws the stations that are not selected with an opacity of 30 of 255. It switches blending on only if the picture has the mark for transparency (the lowest bit of the flags in the `.txd` file), also when each pixel is opaque. A changed picture must keep this mark, or it cannot fade.
- Keep `explicitBuildingPipe=0` in SkyGfx. With 1, only 46 model parts with night colours get the PS2 look, and 12858 do not.
- 23 model parts have day colours, night colours and a material effect or a skin. The game without mods draws those with an effect as buildings. With `explicitBuildingPipe=0`, SkyGfx keeps their effect pipeline, and it also switches off the mixing of day and night colours of the game (`0x5D7200`). Thus they keep their bright day colours. Examples are the gym (`int_boxing07`), the shooting range (`range_main`) and the hotel `flamingo01_lvs`. The day/night balance (`0x8D12C0`) is correct indoors and outdoors.
- NightColours corrects this when a model loads. It changes the three calls of the check `0x5D7F40` and not the check itself, because SkyGfx replaces the check. Thus the order in which the two load is not important.
- NightColours does not change models with a skin. Only the parachute (`PARACHUTE`) and `MTSafe` have a skin and both sets of colours. `skygfx1.ini` tells that the building pipeline breaks the animation of the parachute.
- The original `.ipl` files have 1045 places for parked cars, but none in the 13 files `countrye_stream*.ipl` of Red County. The mod pack "PS2 Features to PC" has 65 places there. Nobody compared them with a PS2 disc. The other places in the `.ipl` text files are the same on the PS2 disc. The places in the streamed files were not compared: the PS2 archive has 221 of these files and the PC archive has 164.
- The part "PS2 Map + Fix" of the pack has 2 more places on a car park in Los Santos, at (2065, -1920) and (2059, -1904). It also has a truck at (-31, 1076), but in the place of a plane of our game. This is a change by the pack, so the tool does not add it.
- Two of the 65 places show no car: a motorbike at (2165, -105) and a car at (855, -581). In the pack, they are 1.5 m below the ground.
- A parked car appears only when the player comes from farther away.
- The game permits 5 parked cars by day, 10 from 22:00 to 06:59, and 12 cars in total. It permits 25 people. The PS2 game has [approximately the same limits](https://github.com/batinium/gta-sa-ps2-recompiled/blob/main/docs/SETTINGS.md): 12 cars and up to 25 people in a town. Thus the limits are not the reason for fewer people. The PS2 game has its own `cull.ipl`, and sa_modern takes the number of people from it. Nobody compared it with the PC file ([issue 99](https://github.com/GasperGalic/gtasa-ps2-look/issues/99)). In Jefferson, only 4 parked cars were there, by day and at night. A higher limit alone does not add cars there.
- Sandking: the picture `sultan92stickers128` in `sandking.txd` is fully white and has no transparency. `sultan.txd` and `stratum.txd` have the same picture with the transparency. The tool keeps the smooth filter of the Sandking, because the Sultan uses a rough one.
- Bloodring Banger (`bloodra.txd`): the picture `bloodra92numbers` has no transparency. The doors get a white plate, and the number on the roof is a black area. The lost shape is not in the PC files. The tool takes this picture from the mod "SA Bloodring&Sandking TXD fixes", which has the transparency of the PS2 game. All six numbers then agree, on the doors and as handwriting near the roof. The second car `bloodrb` is only in the archive: `vehicles.ide` does not have it, so the game cannot show it.
- 29 models of Las Venturas are in the files, but no `.ipl` file places them. Seven are for the Four Dragons Casino and The Visage: `vgsEdragon`, `trdflwrbedq`, `triadbush`, `trdpillar01`, `trdlamp01`, `visagesign04` and `lodagesign04`. The PC files do not have their positions.
- A sharper world texture must have all its small sizes, down to 1x1 pixel. If a small size is not in the file, the game shows black there. The model `roads14_lan` at Pershing Square shows this: an error in the original model repeats the texture `easykerb` so often that the game always uses the 1x1 size.

## Sun and colours
- The sun has the same size in memory as in the game without mods, at 07:00, 12:00, 17:00 and 19:00. At 07:00 and 19:00, its height on the screen is the same within 3%. At 12:00 the white disc is 10% smaller and the glow 8% larger, and at 17:00 the sun is 3 to 9% larger. The reason is not known. The limit for this test is 10%, because the size in memory is the same and one pixel is up to 5% of the white disc in the game without mods.
- The game without mods at 640x480 stretches the sun to an oval, 1.33 times wider than high. Our sun is almost round. In the PS2 game, it is also about as high as wide.
- In Los Santos, the sun of the PS2 game is larger than ours. The game draws the sun near the end of the view, so a shorter view makes it larger. At Grove Street at 18:00, it is 1.78 times larger (800 m / 450 m).
- The colours in memory agree with `timecycp.dat` in four types of weather, by day and at night. Some values are 1 or 2 of 255 lower, also in the game without mods. The column `Dir` was not compared.
- In clouds in San Fierro, the view distance is 1000 and not the 1150 of the table. This is the same in the game without mods.
- The colour filter of SkyGfx agrees with the calculation for the PS2 game (filter colour x alpha / 128²) and not with the one for PC. The measured values are up to 8% higher, with the glow on. The filter makes noon warmer, and rain at night greener. The two calculations do not come from the source code of SkyGfx. sa_modern found the same calculation in the PS2 game. It has one more detail: the second part of the filter is half a pixel to the side. `timecycp.dat` of PC 1.0 is the same file as on the European PS2 disc v1.03, byte for byte. Nobody compared our colours with pictures of a PS2 ([issue 130](https://github.com/GasperGalic/gtasa-ps2-look/issues/130)).

## Fixed route
- The first recording is of version 1.0 without mods and of our version on 30 December 2026, both at 3840x2160. The path and the direction of the camera are the same. Our version shows more at the sides, because the game without mods stretches the picture.
- The second recording is of our version on 31 December 2026. It has 30.0 fps in all three scenes, and the slowest frame took 35 ms. The haze on the freeway is the same as in the game without mods. At night in the rain, our version is brighter and greener because of the PS2 colour filter. Nobody compared this scene with the PS2 game ([issue 130](https://github.com/GasperGalic/gtasa-ps2-look/issues/130)).

## Our plugins
- The game copies exactly 28 bytes of the save folder name (`0x745039`). The name of SeparateSaves needs 32, so the plugin also changes the length. SilentPatch replaces this function and copies the full name.
- QuickSave refuses in a mission, in a vehicle, in the air and indoors. The plugin looks at the mission flag and for an active mission script.
- RestartMission runs a short script with the commands of the game: mission flag, control off, fade, place, load the scene, start the mission. The marker script of the game also reacts to CJ at the start. Without the mission flag, the mission ran two times at the same time.
- A save while the restart script runs is damaged, because this script is not in the script memory of the game: the file has 49,152 bytes and does not load. Thus F6 does nothing when the save menu is requested (`0xBA67A7`). The plugin also runs its script immediately (`0x469F00`), so the mission flag is set before QuickSave looks at it. This works in each load order of the two plugins: 33 tries, 20 saves, all correct.
- After a load of an earlier or a later save, F6 does nothing. The limit of 30 seconds: pass.
- F6 after a death, an arrest and a failure while CJ is alive, in "Nines and AKs": weapons, ammo, health, armour and the hospital or police cost come back. Money that CJ spent does not come back. More money or ammo from the mission stays. F6 from a car and from a bicycle: pass.
- "Nines and AKs" after an F6 restart, played to its end: pass. After that, F6 does nothing, and a save loads.
- For a test of an arrest, write 63 to the state of CJ at `+0x530`. The game then does the full arrest. The value 2 at `0xB7CD98 + 0xDC` alone does not end.
- During an arrest, CJ is alive and has control. The value 2 at `0xB7CD98 + 0xDC` shows the arrest.
- The limit adjuster moves the memory of the scripts. The function at `0x464D50` reads the mission flag at the correct place.
- Missions 11 to 112 are story missions. Before 98 of them, the screen becomes dark. Missions 41 to 44 follow a mission that ends with a dark screen. The plugin skips the markers of the Race Tournament (mission 35), which start on a visible screen: most of their failures show no large text.
- In missions 35 and 73, a death or an arrest shows no "Mission failed". Only for these two, the plugin also counts it as a failure. "Mission passed" ends this, and a story race also ends it when its result shows: the local variable 49 of the script is then 14 or more. Races 7 and 8 show "Winner!" and not "Mission passed".
- `restart_each_mission` keeps the handle of its game open. Windows then does not give the process number to another program, so `taskkill` closes only the game of the test.
- `tools.auto.restart_each_mission` starts each story mission, lets CJ die and presses F6. 94 of 102 missions pass with one early save. Mission 72 is in this number, but CJ had to die in the attack. Not tested: 36 and 48 (they start in a car), and 56, 59, 71, 78, 83 and 87 (they end by themselves with this save). The program skips each scene with Enter.
- If "New Model Army" (mission 74) starts again a few seconds after a death, its opening scene can hang in an empty room, also without F6. Enter skips the scene. After a second death, or after a wait of 20 seconds, it did not occur.
- SmoothTextOutline draws 32 outline copies in place of 8. Each copy has a lower opacity, so a fade keeps its strength.
- The game waits without a limit until a sound track stops (`0x507240` and four more loops) or is ready (`0x4DC100`). The answer -8 means that no file is open. The radio at `0x4EBEE4` accepts it, but the ambience at `0x4D7823` and the cutscene track at `0x4DC07A` do not. SoundWaitFix corrects both.
- After a file that did not open, the answer stays -8 until the next file is open (flag at `0xB5F8B8 + 0xE29`). Thus -8 can also mean a slow open. The open failed only if there is no open request and the sound thread does not hold its lock. In the game, a sound file that opened after 3 seconds then played.
- In the background (`0x8D621C` is 0), the sound thread does no work. A wait then blocks the messages of Windows, so the game does not learn that it is in front again. SoundWaitFix sets the value when the window is really in front.
- After a wait of one second, SoundWaitFix turns off the "Not responding" copy of the window. Windows shows this copy in front, and the plugin would not find the game window.
- When a cutscene continues without its sound, SoundWaitFix removes the request to play it. The sound would start too late or be the wrong one.
- CollectibleFinder in the game: the 244 numbers of a save agree with the tags and pickups in memory, in 100 districts. The number goes down when CJ collects a tag, snapshot, horseshoe or oyster. A new game shows 100 tags and 50 of each other kind. The menu text stays the same with F8 on. F8 also works with the route of F7.
- Eight zones are full cities or counties with an area of more than one square kilometre. CollectibleFinder ignores them, because their centre is far from the collectibles.
- Fusion Fix changes the menu unit at `0x859520` from 1/640 to 1/853.3 for a wide large map. Use this value, not the screen width, for a place on the large map.
- The game does not draw a letter that starts outside the screen. The outline of a number at the edge can then stay without its colour.
- `/Brepro` gives identical files for identical source with the same compiler. GitHub has a newer compiler, so the workflow compares hashes in `build-record.json`.

## 120 fps with Renewed120
Installed in the game since 1 January 2027 ([issue 131](https://github.com/GasperGalic/gtasa-ps2-look/issues/131)). Most results below come from a copy of the game folder.

To switch it off, close the game, move `Renewed120.asi` and `FusionFixStart.asi` out of the game folder, and set `FPSLimit = 30` in `scripts\GTASA.FusionFix.cfg`. To switch it on, move them back and set `FPSLimit = 0`.

Results in the installed game, 1 January 2027:
- Four starts with a load of a save: no crash, all 18 plugins load, and Renewed120 finds no conflict.
- At 3840x2160, 3 minutes of driving had 120.0 pictures per second on average. One second was just below 119, the longest pause was 22 ms, and the graphics card had a load of 76 % at most.
- At 2560x1440, 6 minutes had no second below 119.
- NightColours works together with Renewed120: the gym is dark at 23:00 and bright at 12:00. F5 to F8 and save and load pass.
- The Windows compatibility setting `DWM8And16BitMitigation` for `gta_sa.exe` hides the fast rates of the monitor, at 3840x2160 and at 2560x1440. The monitor then does not show all pictures. At 3840x2160, it runs at 60 Hz with the setting, and the copy without the setting runs at 144 Hz. The installed game still has the setting.

Results of 31 December 2026 and 1 January 2027 with Renewed120 1.0.2 at 2560x1440 and 143 Hz:
- With `EffectTiming=1`, which is the normal setting, the copy crashed in 3 of 3 starts, inside Fusion Fix (`GTASA.FusionFix.asi+0x5C15C`). With FusionFixStart, it started without a crash in 3 of 3 starts, and the change of Renewed120 was back in the running game.
- The cause: Renewed120 replaces the bytes `40 25 FF FF 00 00` at `0x45C223` in the function for the word "REPLAY". When the game first reaches its message loop, Fusion Fix searches for these bytes and uses the empty result. The version of 27 December 2026 still searches for them. FusionFixStart puts the original bytes there before the game starts its graphics, and gives the change back at the first script update.
- With `EffectTiming=1`, the flash of a new mission timer, rain grain, the fade-in of models, clouds and heat haze have approximately the same speed as at 30 fps. With `EffectTiming=0`, the first three are 4 times too fast at 120 fps, and the clouds are 4 to 5 times too fast.
- Car test with `EffectTiming=0`, 10 runs: the stop places are 0.40 m at most from the places at 30 fps. The 10 runs at 30 fps alone are also 0.40 m apart at most.
- Car test with `EffectTiming=1` and `Telemetry=1`: three recordings of 10 runs were up to 0.90, 1.84 and 1.06 m away. In the last one, 4 runs had more than 50 ms between two physics steps, and the 6 other runs were 0.40 m away at most. Of 32 more runs, 16 with the log and 16 without it, all were 0.40 m away at most. Thus the pauses move the car, not `EffectTiming`.
- `Telemetry=1` writes a log file each second, and this probably makes the pauses. Set `Telemetry=0` for normal play.
- Runs of 16 minutes over the full map, with `EffectTiming=1`: without the log, 120.0 pictures per second on average, no second below 119, and 19 ms for the longest pause. With the log, 119.8 on average, 30 seconds below 119, and 122 ms for the longest pause. No run crashed.
- The memory at the end was 1874 MB, and 1945 MB at 30 fps without Renewed120. The map cache was 748 and 793 of 1024 MB.
- Save and load, F5, F7 and F8: pass, with `EffectTiming` on and off. The save folder is correct.
- F6 with `EffectTiming=0`: pass after a death with `hoods5`, `scrash2` and `casino1`, and after an arrest with `scrash2`. After a load of an earlier save, F6 does nothing. With `EffectTiming=1`, one failed mission started again.
- After five changes to another program with `EffectTiming=0`, and three with `EffectTiming=1`, the picture rate, the resolution and the sound came back.
- Trees, fences, water, distant city lights, heat haze, HUD and minimap look the same. The dark weeds near a house on Grove Street are random, also without Renewed120. The bright mist in the rain comes at a different time, and we have only one recording of it.
- "Sweet's Girl" ran from its start to "Mission passed". Its cutscene has the same length, subtitle times and sound as at 30 fps. Near the mission start, 3 of 316 seconds were below 119, and the longest picture took 80 ms.
- With the same inputs, these are the same as at 30 fps: run, sprint, jump, swim, motorbike, boat, jetpack, fall damage, the fire rate of a pistol and an SMG, the turn of the lock-on mark, the turn of the camera for each mouse count, and the time until a burning car explodes.
- Five flights of a plane at each rate do not separate, but they also vary at 30 fps. The time of fires after an explosion varies at both rates: 22 to 35 s at 120 fps, and 20 to 33 s at 30 fps.
- Plane trails, the sun flare, rain streaks and the light on the edge of the radar look the same. The pause menu, the large map, the radio stations, a shop, a garage and an arrest work. The menu and the map have 60 pictures per second.
- Not tested: the five situations of `game-tests/mod-settings.json` at 120 fps, a second mission, climbing out of the water at a wall, the fade of removed objects, the flares of lamps and cars, a session longer than 16 minutes, and play by a person.
- All plugins of the copy load. The log of Renewed120 shows no conflict with another mod.

These facts come from the source code of [Renewed120 1.0.2](https://github.com/rxmii6z/Renewed120):
- It skips the update of the game (call at `0x53E981`) on the pictures between two physics steps. Thus our script updates (F5, F6, F7, F8) still run 30 times per second.
- It changes the frame counter `0xB7CB4C` for a short time, only for the water. It puts the value back before the scripts run. Thus F6 does not lose its offer.
- After a load of a save, the counter keeps the value from before the load. RestartMission then finds the other game only with the game clock `0xB7CB84`.
- The frame counter shows physics steps, not pictures. Thus `inspect_game fps` and `long_run` show 30 also at 120 fps. Set `Telemetry=1` and `FpsCap=120` in `Renewed120.ini`, and use `picture_rate` for the pictures.
- It hooks none of the addresses of our plugins. It uses the text functions of the game only for its own menu, which is off.
- RoadGuide draws its line on each picture, but it searches for the route only after a fixed time.
- `Renewed120.log` shows each function that another mod changed first. Read it after each change of a mod.
- `repeat_drive` stops the control function of the game (`0x541DD0`) and writes the controls for each physics step. The delay of the keyboard then has no effect on the result. Compare two files of 10 runs: one without Renewed120 and one with it.
- Fusion Fix also limits the frame rate. For 120 fps, set `FPSLimit = 0` in `GTASA.FusionFix.cfg`.

## GPS
- The road files are `nodes0.dat` to `nodes63.dat` in `gta3.img`. The game keeps only the areas near CJ in memory, so RoadGuide reads the files itself.
- In a lane record, the first lane number is for traffic to its target point, and the second is for traffic away from it. On divided roads, 87% of 9957 pairs agree with right-hand traffic.
- The traffic data has no legal way to some places, for example Mount Chiliad. The route goes the wrong way there.
- 27083 road points are connected. Small separate networks, for example airports, are not used.
- The marker of the player is icon 41 and has no height.
- The game draws the map first, then the ring and the icons. The route is drawn between them.
- Do not test with a teleport to Grove Street during the first mission: a cutscene starts and removes the vehicle.
- The cheat for weapons is `lxgiwyl`. On a keyboard with Y and Z in exchanged positions, the tool must send `lxgiwzl`.

## Sharp HUD
- The map combines two Real-ESRGAN models and gets the original colours again. One model only made brown tunnels and wavy roads.
- `compare_map.py` shows each of the 144 map squares next to the original. The only fault was the helipad letter H. It keeps its original shape.
- The Real-ESRGAN models read the soft grey pixels at building edges as real lines. `false_lines.py` removes each thin line that is stronger than the original permits. A line can have two times the contrast of the original, because the original is blurred. The tool tries light lines first and dark lines first, and keeps the result that is nearer to the original. One fixed order made real edges soft. It corrects a short mark only if the map gets nearer to the original, because the tip of a turned building looks the same as a short line. Beside a real narrow road, the gain must be two times larger. So some faint marks stay.
- `check_pictures.py` compares the 222 finished files with the originals. It finds missing sizes, small sizes with a wrong colour, a lost mark for transparency, wrong colours, damaged small text, more than 99 false lines and each wrong pixel on the map. It also examines `Sharp Los Santos`, if that folder is there. It stops with an error if it finds a problem.
- The check measures the agreement of the detail in each window of 12x12 original pixels. The limit is 0.70. The title screens with the damaged faces have 0.68 and 0.69, and all pictures without a visible fault have 0.72 or more. The largest colour change of a good picture is 24, and the limit is 25. Icons and letters that are drawn new have their own window of 32 pixels and a limit of 0.60. The check does not find the old fault in the logo on the gold bars, because the logo has too little contrast.
- With the pictures from before the check, it found 503 problems: small sizes were missing in 451 pictures, 48 small sizes had a wrong colour, the back of the cards had gaps, a line on `race04` had steps, the flamethrower icon had no upper line, and the map had 464 false lines. `small_text.py` now puts the original detail back where the agreement is below the limit. The trace of the flamethrower icon loses a faint line, so `sharpen_weapon_icons.py` draws that line again as a sharp grey line. No other icon needs this.
- All pictures now have all sizes down to 1x1 pixel. DXT1 stores blocks of 4x4 pixels, and a size of 2x2 uses only the first two rows and columns of its block. Pillow changed the colour of small sizes by up to 54, so `dxt1.py` compresses all pictures. `roadsignfont` has the smaller sizes after its original letters, and SharpLetters does not read them.
- Count the lines in the finished tiles, not in the sharp picture, because DXT1 compression can bring false lines back. With the compression of Pillow, 357 lines in the picture became 1180 in the tiles. `dxt1.py` looks longer for the two colours of each block, and the file size is the same.
- `repair_lines.py` corrects the false lines that are left after `false_lines.py`. It tries four repairs, and keeps the best one without a wrong colour. The map of version 1.0 had 464 false lines. Now it has 57, and 0 wrong pixels. The compression brings some lines back: without a second repair, a build had 226. Thus the repair runs two more times on the compressed map. A repair with the smooth original left only 19 lines, but it made the edges of some houses soft. The check also counts the corners of some turned houses as lines, so do not try to reach 0.
- A full trace of the flat colours of the map gave smoother roads, but 2400 false lines and 1745 wrong pixels, so the map does not use it.
- Where a false line goes away, the road edge can have small steps. A median filter removes them, but only where the map stays near the original, because it also makes corners round.
- After a long jump, the map circle is empty until the tiles load.
- Player, north, waypoint, border, pistol, AK and Tec-9 are drawn as geometry, because their enlarged lines were not straight.
- In the original game, all 48 weapon icons, with the fist, have the same frame: x 2 to 61, y 5 to 59, 4 of 64 pixels thick. `weapon_frame.py` draws it one time for all icons, because a trace of the frame and the weapon together bent the frame.
- `card_back.py` draws the back of the cards (`cdback`) as geometry, because both the enlarged picture and a mix with the original had a bent net and soft lines. The positions come from the original picture of 128x128 pixels. The lions, the figure, the knuckles and the long shape on the shield are too small to draw again, so the tool traces them. The two lions are mirror images, so their average removes compression faults. The star and its ring are fitted to the pixels. The agreement with the original is 0.72. The drawing replaces only the exact picture of the game, which a checksum finds. The model enlarges each other card back.
- The smooth Real-ESRGAN model damaged the thin text in the Track Player logo. The faithful model keeps it.
- The smooth model invented lines in the small faces of the title screen (`title_pc_US`), which are about 40 pixels wide. This picture uses the faithful model. The faces of `loadsc1` to `loadsc14` are larger and stay good with the smooth model.
- The smooth model changed the logo on the gold bars of the slot machine into loose strokes. The logo has only 10x10 pixels, so `small_text.py` puts the original logo, enlarged without a model, on the sharp bars.
- The moon is `coronamoon` in `particle.txd`, and `lunar` is its phase shadow. The game day at `0xB70154` sets the phase. The moon is in the south at night.
- The sharp moon uses half of the new detail, because the full detail looked painted. Three phases are the same as the original at the same place and time.
- The edge pixels of the original moon are half dark. The moon tool replaces them with an average of the clean pixels near them, because copied edge pixels become dark marks.
- `roadsignfont` in `particle.txd` has the letters of the freeway signs, and `platecharset` in `vehicle.txd` has the letters of the license plates. The game copies each letter as 8x16 pixels from a picture that is 32 pixels wide. SharpLetters replaces the functions at `0x6FECA0` and `0x6FDEA0`, which make these textures, and accepts larger pictures. With the original pictures, it runs the code of the game. The letters are 4 times larger than the original. With sign letters 8 times larger, Los Santos had pauses of 70 to 127 ms and used up to 330 MB more memory; now it has no pauses, and the letters use 30 to 50 MB more. The original texture of a sign has no smaller copies and a linear filter. The game does not draw its pixels with a low opacity, so averaged copies lose thin lines. Thus the picture tool makes the copies of the letters, and the smallest copy is the original picture. A far sign then has the same pixels as in the original game. The game gives the loaded letter picture all possible sizes, also if its file has only three. Thus the plugin calculates the number of copies from the width. A sign without a picture crashes the game at `0x53388E`.
- The signs use letters, arrows, the airplane and the fractions. The other symbols of `roadsignfont` are on no sign.
- The letters of the signs come from the typeface Bahnschrift. The letters of the plates are drawn as geometry, because no typeface has their shapes. The tool compares each one with the original.
- Mod Loader replaces the `LD_*.txd` pictures (cards, race maps, slot machine) only from a folder `models\txd` in the mod. In another folder it loads them, but the game shows the originals. `check_used_pictures.py` finds such files in `modloader.log`.
- The game shows `title_pc_US` first and then six of `loadsc1` to `loadsc14`. It never loads `loadsc0`.
- The arcade games keep their original pictures, because the large pixels are a part of their look. The enlarger changes details in the video poker, the horse bets, the driving medals and the tattoos, so they also stay original.
- Texture trial on Grove Street: 30 fps, six files grow from 5 MB to 63 MB.

## ScriptFixSA
- Not installed. It cannot use saves from the original scripts, so the user must decide before a playthrough.

## Launcher version: ClassicWide
- Version 3 is installed in the launcher version. The game folder needs admin rights. To remove it, delete its two files.
- Exe: 1.0.0.22, PE timestamp `0x5D66AE66`, base `0x400000`. The plugin does nothing on another exe.
- `0x8A1A88` holds 640.0, the HUD width. `hudrefs.h` lists the places that use the corrected value.
- Do not redirect these map and menu positions: `0x5A14FE`, `0x5A0B6E`, `0x5A0C7E`, `0x5A2D2E`, `0x5A2314`, all of `0x59FED0`, `0x59F3A0` and `0x586A80`. The first one moved the player marker to a wrong place.
- `SetFOV` `0x733AA0`, aspect `0x733AB0`, draw FOV `0x94BC04`, aspect value `0xCCDF30`, screen size `0xCA2DB0`.
- Detail distance `0xBFB538`, spawn distance `0xBFB53C`, crosshair `0xBFB050` and `0xBFB054`. `0x7667A0` sets the detail distances of vehicles and people.
- Map cache limit `0x913074`, used `0x95B898`. `tan()` at `0x856810` uses st(0).
- Not tested: flying, cutscenes, missions, subtitles.
- `tools/launcher` uses `dis.txt`. Make it with `dumpbin /DISASM:NOBYTES gta_sa.exe > dis.txt`.
- In the load menu, Delete Game is directly below Load Game. Check the selection before you press Enter.
