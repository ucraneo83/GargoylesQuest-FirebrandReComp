#!/usr/bin/env python3
"""Every place of the game: this program's picture beside Gargoyle's Quest DX's (in the DX project's own core).
usage: compare_dx.py PROGRAM ROM OUTDIR [DX PATCH]   (needs ~/gq with build/gq-dx.gb). Differences are expected where DX redraws tiles."""
import sys, os, subprocess
prog, rom, out = map(os.path.abspath, sys.argv[1:4]); os.makedirs(out, exist_ok=True)
G = os.path.expanduser("~/gq"); os.chdir(G); sys.path[:0] = [G + "/core", G + "/test"]
import numpy as np
from PIL import Image
from gb import GB, sheet
from warp import boot, warp
P = [(0, n, 0) for n in range(0x23)] + [(0, n, 1) for n in range(5)] + [(1, n, 0) for n in range(0x15)]
PLAY = [(90, ""), (12, "right"), (20, "right+a"), (3, "b"), (6, "")] if "play" in os.path.basename(out) else []
s = ["BOOT", "SAVE %s/boot.state" % out]
for t, n, h in P: s += ["LOAD %s/boot.state" % out, "WARP %d %x %d" % (t, n, h), "RUN 150", *(["RUN %d %s" % x for x in PLAY] if not t else []), "SHOT %s/n_%d_%02x_%d.ppm" % (out, t, n, h), "CLASSES %s/c_%d_%02x_%d.txt" % (out, t, n, h)]
r = subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", out] + (["--dx", os.path.abspath(sys.argv[4])] if len(sys.argv) > 4 else []), input="\n".join(s) + "\n", text=True, capture_output=True)
print(r.stdout.splitlines()[0], r.stderr[-300:]); assert r.returncode == 0
g = boot("build/gq-dx.gb", 1); st = g.save(); import collections, ctypes as C; from gb import L; cls = collections.defaultdict(list); ims = []; bad = []; tot = []
for t, n, h in P:
    g.load(st); warp(g, t, n, h); [g.run(*x) for x in PLAY if not t]; a = np.asarray(g.img()).astype(int); m = Image.open("%s/n_%d_%02x_%d.ppm" % (out, t, n, h)).convert("RGB"); b = np.asarray(m).astype(int)
    d = (abs(a - b).max(-1) > 12); pc = 100 * (1 - d.mean()); tot.append(pc); k = "%d:%02x.%d" % (t, n, h)
    if pc < 97: bad.append((round(pc, 1), k))
    w = C.string_at(L.gb_wram(g.p), 0x3000)[0x2000:]; mine = [l.split() for l in open("%s/c_%d_%02x_%d.txt" % (out, t, n, h))]
    M = np.frombuffer(g.vram(0), np.uint8); used = {int(v) for v in M[0x1800:]}; spr = {g.oam()[i * 4 + 2] | j for i in range(40) if 0 < g.oam()[i * 4] < 160 for j in (0, 1)}
    for v in range(256):
        x = mine[v if v >= 128 else v + 256]
        if v in used and int(x[1]) != (w[0x100 + v] & (15 if len(sys.argv) > 4 else 7)): cls[("bg", x[2], int(x[1]), w[0x100 + v])].append(k)
        if v in spr and (int(mine[v][0]) & 7, mine[v][0] == "8") != (w[v] & 7, False) and not w[v] & 8: cls[("spr", mine[v][2], int(mine[v][0]), w[v])].append(k)
    both = Image.new("RGB", (322, 144)); both.paste(g.img(), (0, 0)); both.paste(m, (162, 0)); ims.append(("%s  DX | native  %.1f%%" % (k, pc), both))
sheet(ims, out + "/all.png", 4)
print("places %d, mean equal %.2f%%, below 97%%: %s" % (len(P), sum(tot) / len(tot), sorted(bad)))
for a, b in sorted(cls.items(), key=lambda z: -len(z[1]))[:60]: print("class differs: %s tile rom+1 %s native %d DX %02x in %s" % (*a, " ".join(b[:8])))
