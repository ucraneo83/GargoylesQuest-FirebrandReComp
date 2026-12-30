# Credits
- **Gargoyle's Quest**: Capcom, 1990. Not included; bring your own copy. This project is not affiliated with Capcom or Nintendo.
- **gb-recompiled** by arcanite24 and contributors, fork by sp00nznet (MIT): the processor, picture and sound of the Game Boy
  (`runtime/`, with our changes marked `GQ`; made by `tools/make_runtime.py`). Licence: `LICENSE-gb-recompiled.txt`.
- **Gargoyle's Quest DX** (MIT, `LICENSE-GargoylesQuestDX.txt`): palettes, colour classes and the rules for scenes, fades and letters. Its redrawn tiles are kept as
  differences to tiles of the player's ROM.
- The Game Boy core used only for tests (`tests/core`, `play/core`) and the scripts in `play/` come from Gargoyle's Quest DX (MIT).
- **SDL2** (zlib): window, sound, controllers; on Android also its Java window classes (`org.libsdl.app`).
- The drawing of the cartridge is ours, after the one in FF Legend ReComp (MIT, ours); no official art.
- The layout of the settings menu follows the Quintet ReComps; none of its code is used.

What this project adds (`host/`, `color/`, `android/`, `tools/`, `tests/`) was built with Claude, from Anthropic, under the maintainer's supervision.
