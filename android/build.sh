#!/bin/bash
# The Android program, in WSL: NDK, SDL2 sources and Gradle are in ~/android (env.sh). Result: build-android/GargoylesQuest-Android.apk
# For the emulator: OUT=$PWD/build-emu ABIS=x86_64 android/build.sh
set -e; cd "$(dirname "$0")/.."; T=$PWD; . ~/android/env.sh; NDK=$ANDROID_HOME/ndk/27.3.13750724; SDL=~/android/src/SDL2-2.32.10; B=${OUT:-$T/build-android}; A=$B/project; N="nice -n 15"; J=${JOBS:-1}
grep -q 'versionCode' android/app/build.gradle; mkdir -p "$B"; rm -rf "$A"; cp -r android "$A"; rm -rf "$A/native" "$A/build.sh"; cp VERSION "$A/"
L="$A/app/src/main/assets/licenses"; mkdir -p "$L"; cp LICENSE "$L/LICENSE.txt"; cp LICENSE-GargoylesQuestDX.txt CREDITS.md runtime/LICENSE-gb-recompiled.txt "$L/"; cp $SDL/LICENSE.txt "$L/LICENSE-SDL2.txt"      # the licences travel inside the package
mkdir -p "$A/app/src/main/java/org/libsdl"; cp -r $SDL/android-project/app/src/main/java/org/libsdl/app "$A/app/src/main/java/org/libsdl/"      # SDL's own window classes (zlib licence)
python3 - "$A" <<'P'
import sys, os
from PIL import Image, ImageDraw      # the same flame as a plain picture, for Android before 8
def bez(p, c, n=24): return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*d+t**3*e for a, b, d, e in zip(p, *c)) for t in [i/n for i in range(1, n+1)]]
def path(start, *cs):
    r = [start]
    for c in cs: r += bez(r[-1], c)
    return r
S = 8; im = Image.new("RGBA", (108*S, 108*S)); d = ImageDraw.Draw(im); d.rounded_rectangle((14*S, 14*S, 94*S, 94*S), 16*S, fill="#2A1030")
for col, q in (("#D03A24", path((56,24), ((60,38),(78,46),(78,64)), ((78,78),(67,86),(54,86)), ((41,86),(30,78),(30,64)), ((30,54),(37,48),(40,40)), ((43,45),(45,48),(46,52)), ((52,44),(56,36),(56,24)))),
               ("#F7B548", path((55,46), ((57,55),(67,58),(67,69)), ((67,77),(61,82),(54,82)), ((47,82),(41,77),(41,69)), ((41,63),(45,60),(47,55)), ((49,58),(50,60),(51,62)), ((54,57),(55,52),(55,46))))): d.polygon([(x*S, y*S) for x, y in q], fill=col)
o = sys.argv[1] + "/app/src/main/res/mipmap-xxxhdpi"; os.makedirs(o, exist_ok=True); im.crop((12*S, 12*S, 96*S, 96*S)).resize((192, 192), Image.LANCZOS).save(o + "/ic_launcher.png")
P
for abi in ${ABIS:-arm64-v8a armeabi-v7a}; do
  F="-ffile-prefix-map=$HOME=."
  $N cmake -S android/native -B "$B/$abi" -DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake -DANDROID_ABI=$abi -DANDROID_PLATFORM=android-23 -DCMAKE_BUILD_TYPE=Release -DSDL2_SRC=$SDL -DCMAKE_C_FLAGS="$F" -DCMAKE_CXX_FLAGS="$F" >/dev/null
  $N cmake --build "$B/$abi" -j$J --target main
  D="$A/app/src/main/jniLibs/$abi"; mkdir -p "$D"; cp "$B/$abi/libmain.so" "$D/"; find "$B/$abi/SDL2" -name libSDL2.so -exec cp -L {} "$D/" \;
  $NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip "$D"/*.so
done
cd "$A"; $N gradle --offline --no-daemon --max-workers=1 --console=plain -q assembleRelease
rm -f "$B/GargoylesQuest-Android.apk"
# signed with the maintainer's one key (kept outside this repository), or an update could not be installed over the old version
if [ -f ~/android/keys/sign.sh ]; then sh ~/android/keys/sign.sh "$PWD/app/build/outputs/apk/release/app-release.apk" "$B/GargoylesQuest-Android.apk"; else echo "not signed for release: test build only"; cp app/build/outputs/apk/release/app-release.apk "$B/GargoylesQuest-test.apk"; exit 0; fi
$ANDROID_HOME/build-tools/34.0.0/apksigner verify "$B/GargoylesQuest-Android.apk"; ls -l "$B/GargoylesQuest-Android.apk"
