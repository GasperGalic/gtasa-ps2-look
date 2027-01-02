# Architecture

The user decided on 2 January 2027: each feature stands alone, and features share only small libraries. The open issues with the numbers 172 to 176 bring the code there.

## Rules
- A feature is one plugin, one set of sharp pictures or one part of the PS2 game. It must not use code of another feature.
- If two features need the same code, move it to a shared library: access to the game, file formats, picture processing, or rules for the installation.
- A shared library must not use code of a feature.
- Each plugin stays one `.asi` file, so that a player can remove it alone.
- Put the decisions of a plugin in `.logic.h` files, and the game addresses in `plugin-1.0/game/`.

## Names
Use these names for the areas in code, issues and documents: saves and missions, map, world view, sound, sharp screen, setup.

## Before you move code
A game test result belongs to the content and the path of its files. Thus a move makes results old. Look at the cost first, and move shared code immediately before the game tests of a release.

## Not now
- Full domain-driven design: it is for software with much business data.
- One plugin for all features: each change would make the results of all plugins old. Look at it again for the installer of version 8.
