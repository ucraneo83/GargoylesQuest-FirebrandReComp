#!/usr/bin/env python3
"""A controller in the real window code (SDL's virtual one): works at once in menu and game, every button can be changed, the choice is kept.  usage: pad.py PROGRAM ROM"""
import sys, os, subprocess, tempfile, shutil, random
prog, rom = map(os.path.abspath, sys.argv[1:3]); env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SDL_RENDER_DRIVER="software"); d = tempfile.mkdtemp(); bad = 0
A, B, X, Y, BACK, START, L3, R3, L1, R1, UP, DOWN, LEFT, RIGHT = 0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14
NAME = ["up", "down", "left", "right", "select", "start", "a", "b"]; BIT = [1 << i for i in (6, 7, 5, 4, 2, 3, 0, 1)]      # the lines of the page, and the game's buttons
OK, NO = A, B          # in the menus: the lower button accepts, the right one goes back
def tap(b, w=8): return ["vb:%d:1" % b, "wait:%d" % w, "vb:%d:0" % b, "wait:%d" % w]
MENU = ["vb:%d:1" % BACK, "wait:6"] + tap(L3) + ["vb:%d:0" % BACK, "wait:8"]      # Select + L3
def ask(b): return ["vb:%d:1" % b, "wait:6", "held", "vb:%d:0" % b, "wait:6"]
def run(*c):
    o = subprocess.run([prog, "--rom", rom, "--data-dir", d, "--ui", ",".join(["vpad", "wait:30"] + sum(c, []) + ["quit"])], env=env, text=True, capture_output=True, timeout=100).stdout
    r = []
    for l in o.split("\n"):
        if l.startswith("held"): w = l.split(); r.append((int(w[1], 16), "fast" in w, int(w[w.index("menu") + 1]), int(w[w.index("row") + 1])))
    return r
def ok(t, c):
    global bad; print("ok   " if c else "FAIL ", t); bad += not c
start = tap(OK) + ["wait:40"]; start_menu = run(["held"])[0][2]
r = run(start, *[ask(b) for b in (A, X, BACK, START, RIGHT, LEFT, UP, DOWN)], ["va:0:30000", "wait:6", "held", "va:0:0", "wait:6", "va:5:32000", "wait:6", "held", "va:5:0", "wait:6"])
ok("out of the box: the menu, then all eight buttons, stick and fast forward", len(r) == 10 and all(x[2] == 0 for x in r) and [x[0] for x in r[:8]] == [1 << i for i in range(8)] and r[8][0] == 1 << 4 and r[9][1])
os.remove(d + "/resume.state") if os.path.exists(d + "/resume.state") else None
r = run(start, MENU, ["held"], MENU, ["held", "vb:%d:1" % BACK, "wait:4"], tap(START), ["vb:%d:0" % BACK, "wait:6", "held"], tap(DOWN), tap(DOWN), ["held"], tap(NO), ["held"])
ok("the settings open with a stick button or Back + Start, are walked through and closed", [x[2] for x in r] == [1, 0, 1, 1, 0] and r[3][3] == 2)
# every button changed: Settings > Controls > Controller, line i, A, the new button
new = [Y, L1, L3, R1, UP, DOWN, LEFT, RIGHT]; os.remove(d + "/resume.state")
go = MENU + tap(DOWN) * 3 + tap(OK) + tap(DOWN) + tap(OK); c = []
for i, b in enumerate(new): c += tap(OK) + ["wait:6"] + tap(b) + ["held"] + tap(DOWN)
r = run(start, go, c, tap(NO) * 3, ["wait:10"], *[ask(b) for b in new])
ok("while a button is chosen the line stays where it is", [x[3] for x in r[:8]] == list(range(8)))
ok("all eight buttons changed", len(r) == 16 and [x[0] for x in r[8:]] == BIT)
s = dict(l.strip().split("=", 1) for l in open(d + "/settings.ini") if "=" in l); ok("written to the settings", [int(s["pad_" + n]) for n in NAME] == new)
# a full disk while the settings are written: the old ones stay
if os.path.exists("/dev/full"):
    old = open(d + "/settings.ini").read(); os.symlink("/dev/full", d + "/settings.ini.new"); run(start)
    ok("a full disk leaves the settings as they were", open(d + "/settings.ini").read() == old and not os.path.lexists(d + "/settings.ini.new"))
# the left stick in the menu: one push, one line - with a stick that trembles, springs back, or is pushed at a slant
os.remove(d + "/resume.state"); V = lambda y, x=0, w=1: ["va:1:%d" % y, "va:0:%d" % x, "wait:%d" % w]; H = ["held"]
push = V(9000) + V(16000) + V(24000) + V(32000, 0, 8) + V(15000) + V(3000) + V(0, 0, 8)
shake = V(9000) + V(12500) + V(11000) + V(12500) + V(11500) + V(19000) + V(17000) + V(19000) + V(16500) + V(30000, 0, 6) + V(13000) + V(11600) + V(12200) + V(11000) + V(0, 0, 8)
spring = V(32000, 0, 6) + V(0) + V(-13000, 0, 2) + V(4000) + V(0, 0, 8)
slant = V(6000, 13000) + V(14000, 15000) + V(30000, 16000, 6) + V(12000, 14000) + V(0, 0, 8)
r = run(start, MENU, H, push, H, shake, H, spring, H, slant, H, V(-32000, 0, 6), V(0, 0, 8), H, tap(DOWN), H, V(32000, 0, 45), V(0, 0, 8), H)
got = [x[2:] for x in r]
ok("the left stick moves one line a push, also a shaky one; held, it goes on slowly", [x[3] for x in r[:7]] == [0, 1, 2, 3, 4, 3, 4] and all(x[2] == 1 for x in r) and 5 <= r[7][3] <= 8)
# the Steam Deck's desktop: every push comes as a key too, a little before or after
os.remove(d + "/resume.state"); W = ["wait:20"]
r = run(start, MENU, W, ["key:Down"] + V(32000, 0, 6) + V(0, 0, 6), W, H, V(32000, 0, 3) + ["key:Down", "wait:4"] + V(0, 0, 6), W, H, tap(DOWN, 1) + ["key:Down"], W, H,
        ["vb:%d:1" % OK, "key:Return", "wait:4", "vb:%d:0" % OK], W, H, ["key:Escape", "vb:%d:1" % NO, "wait:4", "vb:%d:0" % NO], W, H, ["vb:%d:1" % NO, "wait:2", "key:Escape", "vb:%d:0" % NO], W, H)
ok("sent as keys as well, a push or a button still counts once", [x[3] for x in r[:3]] == [1, 2, 3] and [x[2] for x in r[:3]] == [1, 1, 1] and r[3][2] not in (0, 1) and r[4][2] == 1 and r[5][2] == 0)
os.remove(d + "/resume.state"); r = run(start, *[ask(b) for b in new]); ok("still so after the next start", [x[0] for x in r] == BIT)
# the standard menu: order, the volume in the hub, Back, standard buttons
os.remove(d + "/resume.state") if os.path.exists(d + "/resume.state") else None; SET = lambda: dict(l.strip().split("=", 1) for l in open(d + "/settings.ini") if "=" in l)
v0 = int(SET()["volume"]); r = run(start, MENU, tap(DOWN), tap(DOWN), tap(LEFT), tap(LEFT), H, tap(DOWN), tap(OK), H, tap(UP), H, tap(OK), H, tap(OK), tap(DOWN), tap(OK), tap(UP), tap(UP), H, tap(OK), tap(DOWN), H, tap(OK), H, tap(UP), tap(UP), H)
s = SET(); std = dict(pad_a=0, pad_b=2, pad_select=4, pad_start=6)
ok("standard menu: volume in the hub, Back as the last line, standard buttons for the controller", int(s["volume"]) == v0 - 20 and [(x[2], x[3]) for x in r] == [(1, 2), (4, 0), (4, 4), (1, 3), (6, 9), (6, 10), (4, 1), (4, 4)] and all(int(s[k]) == w for k, w in std.items()))
# without a ROM: the list of files has settings and an exit
e = tempfile.mkdtemp(); shutil.copy(prog, e + "/game"); open(e + "/other.gb", "wb").write(bytes(1000)); os.mkdir(e + "/sub")
def bare(*c):
    p = subprocess.run([e + "/game", "--data-dir", e, "--ui", ",".join(["vpad", "wait:30"] + sum(c, []))], env=env, text=True, capture_output=True, timeout=30); return p.returncode, [(int(l.split()[l.split().index("menu") + 1]), int(l.split()[l.split().index("row") + 1])) for l in p.stdout.split("\n") if l.startswith("held")]
c, h = bare(H, tap(UP), tap(UP), H, tap(UP), tap(OK), H, tap(DOWN), tap(OK), H, tap(NO), H, tap(NO), H, tap(NO), H, tap(OK))
ok("before a game: settings and Quit game in the list of files, the back button leads to it, OK ends the program", c == 0 and [y for x, y in h] == [3, 1, 0, 0, 1, 3, 1] and h[0][0] == h[1][0] == h[5][0] and h[2][0] == 1 and h[3][0] == 7)
c, h = bare(tap(DOWN), H, tap(OK), H, tap(OK), H, ["quit"]); ok("into a folder and out again: the line stands on .. or on the first ROM", [y for x, y in h] == [4, 2, 3])
# a switch of older versions, saved as Off, must not take the redrawn pictures away
q = tempfile.mkdtemp(); subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", q], input="BOOT\nWARP 0 0 0\nRUN 300\nSAVE %s/slot1.state\n" % q, text=True, capture_output=True); P2 = []
for old in ("", "dx_pictures=0\ncolor=0\n"):
    open(q + "/settings.ini", "w").write(old); subprocess.run([prog, "--rom", rom, "--data-dir", q, "--window", "320x288", "--ui", "wait:10,ok,wait:20,key:F8," % () + ",".join("wait:4,shot:%s/p%d.ppm" % (q, z) for z in range(8)) + ",quit"], env=env, capture_output=True, timeout=60); f = open(q + "/p7.ppm", "rb").read(); P2.append((f.count(b"\xff\x84\x73"), f.count(b"\x5a\x73\x9c")))       # his light red dots (more of them without DX: the light line round him) and blue ones; the fires move by the clock
ok("DX is one look: an old 'DX pictures: Off' is ignored", P2[0] == P2[1] and P2[0][0] > 100 and P2[0][1] == 0 and "dx_pictures" not in open(q + "/settings.ini").read()); shutil.rmtree(q)
# the save slots: twelve, with a picture; Reset and Quit ask first
q = tempfile.mkdtemp(); keep, d = d, q; page = tap(OK) + ["wait:40"] + MENU + tap(DOWN) * 5 + tap(OK)
r1 = run(page, tap(RIGHT), tap(RIGHT), tap(DOWN), tap(OK), ["wait:4"], tap(UP), tap(LEFT) * 4, tap(DOWN), tap(OK), ["wait:4"], tap(DOWN), tap(OK), ["wait:4"], H)
f = sorted(x for x in os.listdir(q) if x.startswith("slot")); m = os.stat(q + "/slot3.state").st_mtime_ns if "slot3.state" in f else 0; size = [os.path.getsize(q + "/" + x) for x in f if x.endswith(".pic")]
r2 = run(tap(DOWN), page, tap(RIGHT), tap(RIGHT), tap(DOWN), tap(OK), H); same = m and os.stat(q + "/slot3.state").st_mtime_ns == m
ok("save slots: 3 and 12 saved with a picture, loaded again; a full one is replaced only after a second push", f == ["slot12.pic", "slot12.state", "slot3.pic", "slot3.state"] and size == [17280] * 2 and r1[0][2] == 0 and same and r2[0][3] == 1)
p1 = subprocess.run([prog, "--rom", rom, "--data-dir", d, "--ui", ",".join(["vpad", "wait:30"] + tap(DOWN) + tap(OK) + ["wait:40"] + MENU + tap(UP) + tap(OK) + H + tap(OK) + H + H)], env=env, text=True, capture_output=True, timeout=60)
ok("Quit game asks once more while a game runs", p1.returncode == 0 and p1.stdout.count("held") == 1); d = keep; shutil.rmtree(q)
# the start screen can be skipped: chosen there, kept; the game goes on where it was; without the ROM the screen is back
q = tempfile.mkdtemp(); keep, d = d, q; r1 = run(tap(UP), tap(UP), tap(OK), H, tap(DOWN), tap(DOWN), tap(OK), ["wait:200"], H, MENU, tap(NO)); s1 = SET(); r2 = run(H, MENU, tap(OK), tap(UP) * 2, tap(OK), H); s2 = SET(); r3 = run(H); d = keep
subprocess.run([prog, "--data-dir", q, "--rom", q + "/nothing.gb", "--ui", "quit"], env=env, capture_output=True, timeout=60); open(q + "/settings.ini", "a").write("skip_start_screen=1\nrom=%s/nothing.gb\n" % q)
p1 = subprocess.run([prog, "--data-dir", q, "--ui", "wait:20,held,quit"], env=env, text=True, capture_output=True, timeout=60).stdout
ok("the start screen is skipped on request, brought back from Picture, and there when the ROM is missing", r1[0][2:] == (start_menu, 3) and r1[1][2] == 0 and s1["skip_start_screen"] == "1" and r2[0][2] == 0 and s2["skip_start_screen"] == "0" and r3[0][2] == start_menu and "menu 0" not in p1 and "menu" in p1); shutil.rmtree(q)
# a phone: the buttons of the screen in the menu, upright and sideways. Places as in host/touch.c for 1080 x 2340
def touch(w, h, at, c):
    q = tempfile.mkdtemp(); go = []
    for x in c:
        if x == "held": go.append(x)
        elif isinstance(x, tuple): go += ["down:1:%.4f:%.4f" % x, "wait:4", "up:1:%.4f:%.4f" % x, "wait:8"]
        elif isinstance(x, str): px, py = at[x]; go += ["down:1:%.4f:%.4f" % (px / w, py / h), "wait:4", "up:1:%.4f:%.4f" % (px / w, py / h), "wait:8"]
        else: go += ["wait:%d" % x]
    o = subprocess.run([prog, "--rom", rom, "--data-dir", q, "--touch", "--window", "%dx%d" % (w, h), "--ui", ",".join(["wait:10"] + go + ["quit"])], env=env, text=True, capture_output=True, timeout=100).stdout; shutil.rmtree(q)
    return [(int(l.split()[1], 16), int(l.split()[l.split().index("menu") + 1]), int(l.split()[l.split().index("row") + 1])) for l in o.split("\n") if l.startswith("held")]
UP_ = dict(A=(907, 1665), B=(680, 1815), MENU=(178, 1186), UP=(291, 1590), DOWN=(291, 1890), RIGHT=(440, 1740), LEFT=(140, 1740)); SIDE = dict(A=(2170, 561), B=(1960, 712), MENU=(178, 97), UP=(285, 400), DOWN=(285, 680), RIGHT=(430, 540), LEFT=(140, 540))
for name, w, h, at in (("upright", 1080, 2340, UP_), ("sideways", 2340, 1080, SIDE)):
    x = touch(w, h, at, ["held", "DOWN", "held", "UP", "A", 40, "held", "MENU", "held", "DOWN", "DOWN", "LEFT", "DOWN", "A", "held", "B", "held", "B", "held", "MENU", "MENU", "held"])
    ok("on the phone, %s: cross, A, B and MENU work the start screen and the menu" % name, [y[1] for y in x] == [start_menu, start_menu, 0, 1, 4, 1, 0, 0] and x[1][2] == 1 and x[5][2] == 3 and all(y[0] == 0 for y in x)); print("    ", x) if bad else None
# the right button accepts instead: chosen in the menu, kept, and the game's own buttons stay as they are
q = tempfile.mkdtemp(); keep, d = d, q; r1 = run(tap(OK), ["wait:40"], MENU, tap(DOWN) * 3, tap(OK), tap(DOWN) * 3, H, tap(OK), H, tap(OK), H); s1 = SET(); os.remove(q + "/resume.state") if os.path.exists(q + "/resume.state") else None
r2 = run(tap(OK), H, tap(NO), ["wait:40"], H, ask(A), ask(X), MENU, tap(OK), H); d = keep; shutil.rmtree(q)
ok("the option Menu accepts: swaps the two buttons at once and after a restart, not in the game", r1[0][3] == 3 and r1[1][2] == r1[0][2] and r1[2][2] == 1 and s1["menu_right_accepts"] == "1" and r2[0][2] == start_menu and [x[2] for x in r2[1:]] == [0] * 4 and r2[2][0] == 1 and r2[3][0] == 2)
import zipfile
data = open(rom, "rb").read(); wrong = bytearray(data); wrong[5000] ^= 1
def zipped(name, how, *files):
    with zipfile.ZipFile(e + "/" + name, "w", how, compresslevel=9 if how else None) as z: [z.writestr(a, b) for a, b in files]
    raw = open(e + "/" + name, "rb").read(); p = subprocess.run([prog, "--rom", e + "/" + name, "--data-dir", d, "--script", "-"], input="HASH\n", text=True, capture_output=True); return p.returncode == 0, raw
D, S0 = zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED
good = [zipped("a.zip", D, ("game.gb", data))[0], zipped("b.zip", S0, ("x.bin", data))[0], zipped("c.zip", D, ("readme.txt", b"hello" * 99), ("sub/other.gb", bytes(wrong)), ("sub/any name", data))[0]]
none = [zipped("w.zip", D, ("game.gb", bytes(wrong)))[0], zipped("n.zip", D)[0]]; raw = zipped("a.zip", D, ("game.gb", data))[1]; rr = random.Random(4)
for k in range(60):          # damaged and cut zips: refused, no crash
    x = bytearray(raw); [x.__setitem__(rr.randrange(30, len(x)), rr.randrange(256)) for _ in range(3)]; x = x[:rr.randrange(10, len(x))] if k % 3 == 0 else x
    open(e + "/bad.zip", "wb").write(x); p = subprocess.run([prog, "--rom", e + "/bad.zip", "--data-dir", d, "--script", "/dev/null"], capture_output=True); none.append(p.returncode not in (0, 2))
ok("the ROM out of a zip, packed or not, under any name; other and damaged zips do no harm", good == [True] * 3 and not any(none))
[os.remove(e + "/" + n) for n in os.listdir(e) if n.endswith((".zip", ".gb"))]; zipped("My game.zip", D, ("game.gb", data)); c, h = bare(H, ["quit"]); ok("a zip beside the program is found by itself", h[0][0] == start_menu)
shutil.rmtree(e)
if bad: print(r, got, h)
shutil.rmtree(d); print("OK" if not bad else "NOT OK"); sys.exit(bool(bad))
