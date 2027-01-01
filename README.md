# Gargoyle's Quest, native (Firebrand ReComp)

The Game Boy game *Gargoyle's Quest* (Capcom, 1990) as a program for the Steam Deck, Linux, Windows and Android, in the colours of our
Gargoyle's Quest DX. **You supply your own ROM**; there is no ROM, no game data and no code made from the ROM in here.

ROM: Gargoyle's Quest (USA, Europe), 131,072 bytes, CRC32 `0030E61F`. Player's guide: [docs/release/README.txt](docs/release/README.txt).

## How it works
- `runtime/`: processor, picture and sound from [gb-recompiled](https://github.com/sp00nznet/gb-recompiled) (MIT), commit in
  `framework_pins.txt`, written by `tools/make_runtime.py` with our changes marked `GQ`. Used interpreter-only: the program reads the
  player's ROM while it runs, so nothing derived from the game is shipped and nothing is compiled on the player's machine.
- `color/`: every byte the game copies is followed from the ROM to video memory, so each tile is known by its ROM address; tables from
  Gargoyle's Quest DX (`tools/gen_color_data.py`) give its palette.
- Firebrand is all red, the original drawing without the light line round him: `color/hero_red.h` (by `tools/gen_hero_red.py`) keeps only the dots that change.
- The redrawn tiles of DX (scenery) are made in memory from the player's ROM: `color/dx_delta.h` (by `tools/gen_dx_delta.py`)
  keeps for each only the number of the nearest ROM tile and the dots that change. The DX setting must look exactly like the DX ROM: `tests/dx_exact.py`.
- `host/`: window, sound, controllers, buttons on the screen, menu, save states, reduced flashing, God mode for testing.

## Build and test (WSL)
    python3 tools/make_runtime.py gbrecomp      # only after a change of the pinned commit or of our changes
    tools/build.sh                              # build-rc (Deck, Linux) and build-win; uses compilers in fixed folders of our machine
    cmake -S . -B build && cmake --build build  # elsewhere: any Linux with SDL2, for that machine only
    android/build.sh                            # build-android/GargoylesQuest-Android.apk (NDK, SDL2 sources, Gradle: see the script)
    tests/check.sh build-rc/GargoylesQuest ROM
    python3 tests/dx_exact.py build-rc/GargoylesQuest ROM DX.gbc out/exact 0/2   # every place beside the DX ROM, dot for dot (and 1/2)
    (in play/) python3 dx_things.py ...     # every tile and figure of two whole recorded games, bosses and ending included (see its head)
    python3 tests/dx_boot.py build-rc/GargoylesQuest ROM DX.gbc out/boot        # the same from power-on
    python3 tests/compare_shades.py build-rc/GargoylesQuest ROM out/shades  # the original's shades beside our Game Boy core
    python3 tests/seams.py build-rc/GargoylesQuest ROM DX.gbc out/seams     # every background drawn whole, with a list of colour seams
    (in play/) python3 places.py PROGRAM ../out/seams ../out/places        # the recorded journey, with pictures of the towns' changed places
    python3 tests/lockstep.py build-rc/GargoylesQuest ROM 12000 1           # memory and picture after every frame beside the reference core
    python3 tests/god.py build-rc/GargoylesQuest ROM                        # God mode
    python3 tests/suspend.py build-rc/GargoylesQuest ROM                    # sleep and wake, as on the Steam Deck
    python3 tools/pack.py ROM                   # both packages in dist/

The reference core for `lockstep.py` and `clock.py` is in `tests/core` (from Gargoyle's Quest DX, MIT); build it there with
`g++ -O2 -shared -fPIC -w -o gbcore.so gb.cpp`. `play/` plays the whole game by script on that core
(`run.py`), and `play/replay.py` gives the same buttons to the program from power-on and compares memory and picture after every press.
`play/whole.py` does it with the DX pictures and reduced flashing, tries save places in a new run and pits with God mode, and counts flashes;
`play/sound.py` compares the sound with mGBA.
`tests/pad.py` works the real menu with a virtual controller; `android/test/run.sh` tests the choosing of files, `android/emulator_test.py` the app on an emulator.

Credits and licences: [CREDITS.md](CREDITS.md), [LICENSE](LICENSE).

## AI disclosure
What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

Code by others that is quoted or followed here, with its notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
