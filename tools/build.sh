#!/bin/bash
# Steam Deck / Linux and Windows builds, in WSL. Compilers and paths: D:\ClaudeCode\WSL-DIRECTOR\BUILDS-WINDOWS-STEAMDECK.md
set -e; cd "$(dirname "$0")/.."; W=$HOME/quintet/tools/win; C="-include $HOME/FirebrandReComp/build-tools/glibc_compat.h"
N="nice -n 12"
$N cmake -S . -B build-rc -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS="$C" -DCMAKE_EXE_LINKER_FLAGS="-static-libgcc" >/dev/null
$N cmake --build build-rc -j1
$N cmake -S . -B build-win -DCMAKE_TOOLCHAIN_FILE=$W/toolchain.cmake -DCMAKE_PREFIX_PATH=$W/sdl2 -DCMAKE_BUILD_TYPE=Release >/dev/null
$N cmake --build build-win -j1
strip build-rc/GargoylesQuest; $W/llvm-mingw/bin/llvm-strip build-win/GargoylesQuest.exe
ls -l build-rc/GargoylesQuest build-win/GargoylesQuest.exe
