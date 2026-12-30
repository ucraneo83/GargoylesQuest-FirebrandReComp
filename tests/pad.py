#!/usr/bin/env python3
"""A controller in the real window code (SDL's virtual one): works at once in menu and game, every button can be changed, the choice is kept.  usage: pad.py PROGRAM ROM"""
import sys, os, subprocess, tempfile, shutil
prog, rom = map(os.path.abspath, sys.argv[1:3]); env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SDL_RENDER_DRIVER="software"); d = tempfile.mkdtemp(); bad = 0
A, B, X, Y, BACK, START, L3, R3, L1, R1, UP, DOWN, LEFT, RIGHT = 0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14
NAME = ["a", "b", "select", "start", "right", "left", "up", "down"]
def tap(b, w=8): return ["vb:%d:1" % b, "wait:%d" % w, "vb:%d:0" % b, "wait:%d" % w]
def ask(b): return ["vb:%d:1" % b, "wait:6", "held", "vb:%d:0" % b, "wait:6"]
def run(*c):
    o = subprocess.run([prog, "--rom", rom, "--data-dir", d, "--ui", ",".join(["vpad", "wait:30"] + sum(c, []) + ["quit"])], env=env, text=True, capture_output=True, timeout=100).stdout
    r = []
    for l in o.split("\n"):
        if l.startswith("held"): w = l.split(); r.append((int(w[1], 16), "fast" in w, int(w[w.index("menu") + 1]), int(w[w.index("row") + 1])))
    return r
def ok(t, c):
    global bad; print("ok   " if c else "FAIL ", t); bad += not c
start = tap(A) + ["wait:40"]
r = run(start, *[ask(b) for b in (A, X, BACK, START, RIGHT, LEFT, UP, DOWN)], ["va:0:30000", "wait:6", "held", "va:0:0", "wait:6", "va:5:32000", "wait:6", "held", "va:5:0", "wait:6"])
ok("out of the box: the menu, then all eight buttons, stick and fast forward", len(r) == 10 and all(x[2] == 0 for x in r) and [x[0] for x in r[:8]] == [1 << i for i in range(8)] and r[8][0] == 1 << 4 and r[9][1])
os.remove(d + "/resume.state") if os.path.exists(d + "/resume.state") else None
r = run(start, tap(R3), ["held"], tap(R3), ["held", "vb:%d:1" % BACK, "wait:4"], tap(START), ["vb:%d:0" % BACK, "wait:6", "held"], tap(DOWN), tap(DOWN), ["held"], tap(B), ["held"])
ok("the settings open with a stick button or Back + Start, are walked through and closed", [x[2] for x in r] == [1, 0, 1, 1, 0] and r[3][3] == 2)
# every button changed: Settings > Controls > Controller, line i, A, the new button
new = [Y, L1, L3, R1, UP, DOWN, LEFT, RIGHT]; os.remove(d + "/resume.state")
go = tap(R3) + tap(DOWN) * 3 + tap(A) + tap(DOWN) + tap(A); c = []
for i, b in enumerate(new): c += tap(A) + ["wait:6"] + tap(b) + ["held"] + tap(DOWN)
r = run(start, go, c, tap(B) * 3, ["wait:10"], *[ask(b) for b in new])
ok("while a button is chosen the line stays where it is", [x[3] for x in r[:8]] == list(range(8)))
ok("all eight buttons changed", len(r) == 16 and [x[0] for x in r[8:]] == [1 << i for i in range(8)])
s = dict(l.strip().split("=", 1) for l in open(d + "/settings.ini") if "=" in l); ok("written to the settings", [int(s["pad_" + n]) for n in NAME] == new)
# a full disk while the settings are written: the old ones stay
if os.path.exists("/dev/full"):
    old = open(d + "/settings.ini").read(); os.symlink("/dev/full", d + "/settings.ini.new"); run(start)
    ok("a full disk leaves the settings as they were", open(d + "/settings.ini").read() == old and not os.path.lexists(d + "/settings.ini.new"))
os.remove(d + "/resume.state"); r = run(start, *[ask(b) for b in new]); ok("still so after the next start", [x[0] for x in r] == [1 << i for i in range(8)])
if bad: print(r)
shutil.rmtree(d); print("OK" if not bad else "NOT OK"); sys.exit(bool(bad))
