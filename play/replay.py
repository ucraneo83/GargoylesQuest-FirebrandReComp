#!/usr/bin/env python3
"""The whole journey of play/ again from power-on: its buttons in this program with God mode, beside the play core, work RAM and picture after every press.
usage (from play/): python3 replay.py PROGRAM [STEP] [SHOTS_DIR]    needs the player's ROM (roms/gq1.gb) and the saved steps in out/S"""
import sys, os, re, subprocess, zlib, tempfile, time, ctypes
PROG = os.path.abspath(sys.argv[1]); UPTO = sys.argv[2] if len(sys.argv) > 2 else "c50"; SHOTS = sys.argv[3] if len(sys.argv) > 3 else None
sys.argv = ["x"]; from tr import *
import story
names = [n for n, _ in story.STEPS]; at = {}; I = []
for n in names[:names.index(UPTO) + 1]:
    c = chain(pickle.load(open("out/S/%s.pkl" % n, "rb"))); assert c[:len(I)] == I or not I, n; I = c; at[len(I)] = n
print("steps", len(at), "presses", len(I), "frames", sum(n for b, n in I), "= %.1f min of play" % (sum(n for b, n in I) / 59.73 / 60), flush=True)
def crc(b): return "%08X" % zlib.crc32(b)
p = P(); g = p.g; ref = []; S = ["GOD\n"]; L.gb_god(1); keep = []; seen = set(); t = time.time()
def ink():       # dark dots in the lower text box
    q = g.pix(); return sum(1 for i in range(112 * 160, 144 * 160) if q[i] & 3) if False else zlib.crc32(q[112 * 160:])
for k, (b, n) in enumerate(I):
    if SHOTS and n > 0 and p.win() and b == "a" and g.rd(0xdf01) & 1:       # the page as it stands before he goes on
        h = crc(g.pix()[104 * 160:])
        if h not in seen: seen.add(h); f = "%s/t%06d.ppm" % (SHOTS, k); S.append("SHOT %s\n" % f); keep.append(f)
    elif SHOTS and k % 60 == 0 and not p.win(): S.append("SHOT %s/p%06d.ppm\n" % (SHOTS, k))
    g.run(n, b); S.append("RUN %d %s\nMARK\n" % (n, b)); ref.append((crc(g.wram()), crc(g.img().convert("L").tobytes()), p.place))
print("play core done", round(time.time() - t), "s", p.stat(), flush=True); t = time.time()
r = subprocess.run([PROG, "--script", "-", "--god", "--color", "1", "--rom", "roms/gq1.gb", "--data-dir", tempfile.mkdtemp()], input="".join(S) + "GOD\n", text=True, capture_output=True)
M = [x.split() for x in r.stdout.split("\n") if re.match("[0-9A-F]{8} [0-9A-F]{8} ", x)]; G = [x for x in r.stdout.split("\n") if x.startswith("god")]
print("program done", round(time.time() - t), "s, exit", r.returncode, G[-1:], r.stderr[-300:], flush=True); assert len(M) == len(I), (len(M), len(I))
ram = [k for k in range(len(I)) if M[k][0] != ref[k][0]]; pic_ = [k for k in range(len(I)) if M[k][1] != ref[k][1]]
where = lambda k: next((v for q, v in sorted(at.items()) if k < q), "?")
print("work RAM different after", len(ram), "of", len(I), "presses; picture after", len(pic_))
for t_, l in(("RAM", ram), ("picture", pic_)):
    for k in l[:12]: print(" ", t_, "press", k, "of", where(k), ref[k][2], I[k])
sys.exit(bool(ram or pic_))
