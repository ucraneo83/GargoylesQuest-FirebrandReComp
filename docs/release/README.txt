Gargoyle's Quest, native (Firebrand ReComp)
===========================================
The Game Boy game as a program for the Steam Deck, Linux, Windows and Android, in
the colours of our Gargoyle's Quest DX. You need your own copy of the game: no ROM
and no game data are in here.

BUILDS (newest first)
  @V@   @D@   Steam Deck / Linux program CRC32 @DECK@
                     Windows program CRC32 @WIN@, Android package @APK@
                     Android: takes the ROM from a zip too. 0.4.0 could end at its start on Android 14 and
                     newer. Controllers without stick buttons open the settings
                     with Back + Start. Saves of the builds before still work.
  0.4.0   2026-12-29   Steam Deck / Linux 30FE984D, Windows 6FD94EBC, Android
                     A312D775. First Android version, with buttons on the screen.
                     With the DX pictures the game runs exactly as without them.
                     Reduced flashing keeps the picture sharp. Full screen at
                     first. Starting from the title keeps the place of Continue.
  0.3.1   2026-12-29   Steam Deck / Linux F1E28ADD, Windows 1CB6FCBA. Takes the DX
                     patch of build 25 too; the crater in its right colours.
  0.3.0   2026-12-29   Steam Deck / Linux B0B9C1A0, Windows 89F5080B. Timing as in
                     our Game Boy test core, loading times included. God mode for testing.
  0.2.0   2026-12-29   Steam Deck / Linux 33B01498, Windows B4BEA7CF. Firebrand's blue
                     wings and DX's redrawn scenery, from your ROM and the DX patch.
  0.1.0   2026-12-29   Steam Deck / Linux 41D06E65, Windows A640CB12. First build.

THE ROM
  Gargoyle's Quest (USA, Europe), 131,072 bytes, CRC32 0030E61F.
  The DX version (.gbc) is not the right file: the program makes the colours.

BLUE WINGS AND REDRAWN SCENERY (optional)
  Put the patch of Gargoyle's Quest DX, gargoyles-quest-dx.ips (build 25 or
  24), beside your ROM; do not apply it. It is on
  https://github.com/ucraneo83/Gargoyles-Quest-DX/releases
  A finished DX file (.gbc) of these builds beside the ROM works too. The start
  screen says "DX pictures: yes" when it was found. Without it the game has the
  DX colours but the original's drawings. Settings > Picture turns it off.

STEAM DECK / LINUX
  1. In Desktop Mode, unpack GargoylesQuest-SteamDeck.tar.gz into your home folder.
  2. Put the ROM into the GargoylesQuest-SteamDeck folder (or choose it later).
  3. Start GargoylesQuest once.
  4. In Steam: Add a Game > Add a Non-Steam Game > Browse, and choose the file
     GargoylesQuest in that folder. Play from Gaming Mode. If the buttons do
     nothing, choose a "Gamepad" layout in Steam.
  SDL2 comes with SteamOS. On another Linux, install the package "SDL2".

WINDOWS
  Unpack the zip, put the ROM beside GargoylesQuest.exe and start it.
  This version was made on Linux and HAS NOT BEEN RUN ON WINDOWS YET.

ANDROID (6.0 or newer)
  1. Copy GargoylesQuest-Android.apk to the device and open it. Android asks once
     whether files from that app (browser, file manager) may be installed.
  2. Start the game, tap "Choose the ROM" and pick your ROM, as it is or in a zip.
     The DX patch can be picked with it, or lie in the same zip, or later under "Choose another file".
  Buttons on the screen, lying or standing: cross, A, B, SEL, START, >> (fast
  forward), = (settings). They go away while a controller is used: Bluetooth or
  USB controllers work at once, in the game and in the menu, and every button can
  be changed (Settings > Controls > Controller). Clearness and size of the buttons
  on the screen: Settings > Controls. In the menu, tap a line; for a volume or a size tap
  its left half for less, its right half for more. Back opens and closes the menu.
  Your place is kept when you leave the app. If you uninstall it, your saves go.
  The app asks for no permissions and does not go online.
  This version HAS NOT BEEN RUN ON AN ANDROID DEVICE YET.

CONTROLS (all can be changed: Settings > Controls)
                     Controller             Keyboard
  Move               pad or left stick      arrows
  A: jump, talk      A (lower button)       X
  B: fire, cancel    X (left button)        Z
  Start / Select     Start / Back           Enter / right Shift
  Fast forward       right trigger, hold    Tab, hold
  Settings           press right stick,     Esc
                     or Back + Start
  Save, load place 1                        F5, F8
  Full screen                               F11

SAVING
  Save anywhere: Settings > Save states, four places. Your place is also kept by
  itself every 30 seconds and when you quit: choose Continue next time. If you
  start from the title instead, that place stays under Save states, last row.
  Saves are files beside the program. A later version may not be able to load
  them (it says so); the game's own passwords always stay valid.

FLASHING LIGHTS
  The original flashes at some points: lightning, bosses. Settings > Accessibility
  > Reduced flashing leaves the lightning and the blinking out. It is off at
  first. It lowers flashing; it cannot promise that the game is safe for you.

GOD MODE (for testing)
  Settings > Testing > God mode. Hits cost no life, and where Firebrand would die
  he is put back on the last safe ground. It is off at first; off, the game is as
  it was made.

KNOWN LIMITS
  - Played from start to end by a script, with God mode on. Not yet played by a
    person, and not yet run on a real Steam Deck, on Windows or on Android.
  - DX's autosave is not in here; this program keeps your place itself.
  - DX patches of other builds than 24 and 25 are not accepted.
  - Other versions of the ROM (Japan) are not supported.

CREDITS
  Game: Capcom, 1990. This is not made or approved by Capcom or Nintendo.
  It runs on gb-recompiled by arcanite24 and contributors, fork by sp00nznet
  (MIT), and SDL2 (zlib). Colours: Gargoyle's Quest DX (MIT).
  What this project adds was built with Claude, from Anthropic, under the
  maintainer's supervision. Licences: folder licenses.
