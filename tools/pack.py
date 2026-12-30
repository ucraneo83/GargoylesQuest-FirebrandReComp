#!/usr/bin/env python3
"""Packs the releases as the Quintet ReComps do; the Android package (android/build.sh) is only checked and copied. Stops on a ROM, a save, a wrong version or a too new glibc."""
import os, sys, shutil, zlib, tarfile, zipfile, tempfile, datetime, subprocess, re
H = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(H)
V = open("VERSION").read().strip(); D = datetime.date.today().isoformat(); G = "GargoylesQuest"; ROM = open(sys.argv[1], "rb").read()
assert len(ROM) == 131072 and zlib.crc32(ROM) == 0x0030E61F
SDL = os.path.expanduser("~/quintet/tools/win/sdl2"); crc = lambda p: "%08X" % zlib.crc32(open(p, "rb").read())
sym = subprocess.run(["objdump", "-T", "build-rc/" + G], capture_output=True, text=True, check=True).stdout
top = max(tuple(map(int, x.split("."))) for x in re.findall(r"GLIBC_([0-9.]+)", sym)); assert top <= (2, 35), "asks for glibc %s" % (top,)
deck, win = crc("build-rc/" + G), crc("build-win/%s.exe" % G)
for p in ("build-rc/" + G, "build-win/%s.exe" % G):
    b = open(p, "rb").read(); assert V.encode() in b, p + " is not version " + V
    for o in range(0, len(ROM) - 64, 64):        # no 64 bytes of the game in the program
        k = ROM[o:o + 64]
        assert len(set(k)) < 12 or k not in b, "ROM bytes in " + p
APK = "build-android/%s-Android.apk" % G; apk = crc(APK); ME = os.path.basename(os.path.expanduser("~")).encode()
with zipfile.ZipFile(APK) as z:          # the same checks inside the package
    names = z.namelist(); assert all("lib/%s/lib%s.so" % (a, l) in names for a in ("arm64-v8a", "armeabi-v7a") for l in ("main", "SDL2")), names
    assert V.encode() in z.read("lib/arm64-v8a/libmain.so"), "the Android package is not version " + V
    for n in names:
        b = z.read(n); assert ME not in b or n.startswith("assets/licenses/"), "user name in " + n; assert not re.search(r"\.(gbc?|ips|sav|state|ini)$", n), n
        for o in range(0, len(ROM) - 64, 64): k = ROM[o:o + 64]; assert len(set(k)) < 12 or k not in b, "ROM bytes in " + n
    m = z.read("AndroidManifest.xml"); assert "INTERNET".encode("utf-16le") not in m and b"INTERNET" not in m
fill = lambda s: s.replace("@V@", V).replace("@D@", D).replace("@DECK@", deck).replace("@WIN@", win).replace("@APK@", apk)
readme, testing = (fill(open("docs/release/" + n).read()) for n in ("README.txt", "TESTING.md"))
shutil.rmtree("dist", ignore_errors=True); os.makedirs("dist")
ME = os.path.basename(os.path.expanduser("~")).encode()
def clean(path):         # the builder's user name in source paths: same length, so nothing moves
    b = open(path, "rb").read()
    for sep in (b"/home/", b"\\Users\\", b"/Users/"): b = b.replace(sep + ME, sep + b"x" * len(ME))
    assert ME not in b, "user name left in " + path
    open(path, "wb").write(b)
def nobody(i): i.uid = i.gid = 0; i.uname = i.gname = ""; return i      # no owner name in the archive
def stage(kind, files):
    d = "dist/%s-%s" % (G, kind); os.makedirs(d + "/licenses")
    for a, b in files: shutil.copy(a, d + "/" + b); clean(d + "/" + b)
    open(d + "/README.txt", "w", newline="\r\n" if kind == "Windows" else "\n").write(readme)
    shutil.copy("LICENSE", d + "/licenses/LICENSE.txt"); shutil.copy("runtime/LICENSE-gb-recompiled.txt", d + "/licenses/"); shutil.copy("CREDITS.md", d + "/licenses/"); shutil.copy("LICENSE-GargoylesQuestDX.txt", d + "/licenses/")
    if kind == "Windows": shutil.copy(SDL + "/share/licenses/SDL2/LICENSE.txt", d + "/licenses/LICENSE-SDL2.txt")
    for r, _, fs in os.walk(d):
        for f in fs: assert not re.search(r"\.(gbc?|sav|state|ini)$", f) and os.path.getsize(os.path.join(r, f)) != len(ROM), f
    return d
a = stage("SteamDeck", [("build-rc/" + G, G)]); os.chmod(a + "/" + G, 0o755)
b = stage("Windows", [("build-win/%s.exe" % G, G + ".exe"), (SDL + "/bin/SDL2.dll", "SDL2.dll")])
with tarfile.open("dist/%s-SteamDeck.tar.gz" % G, "w:gz") as t: t.add(a, os.path.basename(a), filter=nobody)
with zipfile.ZipFile("dist/%s-Windows.zip" % G, "w", zipfile.ZIP_DEFLATED) as z:
    for r, _, fs in os.walk(b):
        for f in fs: p = os.path.join(r, f); z.write(p, os.path.relpath(p, "dist"))
open("dist/%s-README.txt" % G, "w").write(readme); open("dist/%s-TESTING.md" % G, "w").write(testing)
shutil.copy(APK, "dist/%s-Android.apk" % G)
with tarfile.open("dist/%s-SteamDeck.tar.gz" % G) as t: assert all((i.uid, i.gid, i.uname, i.gname) == (0, 0, "", "") for i in t)
with tempfile.TemporaryDirectory() as t:
    tarfile.open("dist/%s-SteamDeck.tar.gz" % G).extractall(t, filter="data"); zipfile.ZipFile("dist/%s-Windows.zip" % G).extractall(t)
    assert crc("%s/%s-SteamDeck/%s" % (t, G, G)) == deck and crc("%s/%s-Windows/%s.exe" % (t, G, G)) == win
print("version", V, "| Deck", deck, "glibc", ".".join(map(str, top)), "| Windows", win, "| Android", apk)
for f in sorted(os.listdir("dist")):
    if os.path.isfile("dist/" + f): print("%9d  %s  %s" % (os.path.getsize("dist/" + f), crc("dist/" + f), f))
