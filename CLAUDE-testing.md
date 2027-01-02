# Testing rules

- Change one thing at a time and test in the game before calling it done. Record the results in `game-tests/`.
- Before a test for `game-tests/`, switch 120 fps off, and switch it on again after it: `NOTES.md`, section "120 fps with Renewed120". Our releases do not contain Renewed120.
- Check the game isn't already running; the user may be playing. Only close a game you started.
- The game pauses without focus, so tell the user before long tests.
- Never force a save during a mission: that save crashes on load, even without mods.
- Afterwards: delete test saves, check that the launcher saves are unchanged, and restore `gta_sa.set` if a test changed it.
- Long runs: `python -m tools.auto.long_run <process id> <gta_sa.exe>` logs frame rate, memory, map cache and free address space.
- Repeated tests in `tools.auto`: `launcher_saves`, `check_plugins_loaded`, `save_and_load` and `check_keys` (F5, F6, F7). Each one shows its use when you start it without values. `restart_each_mission` tests F6 in all story missions in approximately 2.5 hours. Judge the look and the sound yourself.
- Extra-sunny weather has heat haze, which moves the picture. Use weather 1 for sharpness comparisons.
