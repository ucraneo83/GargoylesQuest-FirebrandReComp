#!/usr/bin/env python3
"""The original's four shades: this program beside the DX project's Game Boy core on the same ROM and buttons, from power-on.
usage: compare_shades.py PROGRAM ROM OUTDIR"""
import sys, os, subprocess, random
prog, rom, out = map(os.path.abspath, sys.argv[1:4]); os.makedirs(out, exist_ok=True)
sys.path.insert(0, os.path.expanduser("~/gq/core")); import numpy as np
from PIL import Image
from gb import GB, sheet
r = random.Random(5); I = [(200, ""), (300, "")] + [(6, "start") if i % 4 == 0 else (24, "") for i in range(40)] + [(6, "a") if i % 2 else (24, "") for i in range(80)]
I += [(r.choice([10, 20, 40]), r.choice(["right", "left", "up", "down", "a", "b", "right+a", ""])) for i in range(160)]
s = []; g = GB(rom, 0); lum = lambda im: np.asarray(im.convert("L")).astype(int); worst = []; ims = []
for i, (n, b) in enumerate(I): s += ["RUN %d %s" % (n, b), "SHOT %s/s%03d.ppm" % (out, i)]
p = subprocess.run([prog, "--script", "-", "--color", "1", "--rom", rom, "--data-dir", out], input="\n".join(s) + "\n", text=True, capture_output=True); assert p.returncode == 0, p.stderr
same = 0; late = []
def drift(i, n, b, m):       # is it the same picture some frames earlier or later?
    k = g.save(); m = np.asarray(m); best = None
    g.load(before)
    for j in range(n + 8):
        g.run(1, b if j < n else I[i + 1][1] if i + 1 < len(I) else "")
        if j >= n - 9 and (np.asarray(g.img()) == m).all() and (best is None or abs(j + 1 - n) < abs(best)): best = j + 1 - n
    g.load(k); return best
for i, (n, b) in enumerate(I):
    before = g.save(); g.run(n, b); m = Image.open("%s/s%03d.ppm" % (out, i)).convert("RGB")
    d = (np.asarray(g.img()).astype(int) != np.asarray(m)).any(-1).mean() * 100; same += d == 0
    if d: worst.append((i, round(d, 1))); late += [drift(i, n, b, m)]
    if i % 20 == 0:
        x = Image.new("RGB", (322, 144)); x.paste(g.img(), (0, 0)); x.paste(m, (162, 0)); ims.append(("%d core | native %.1f%% differ" % (i, d), x))
sheet(ims, out + "/shades.png", 3)
print("pictures", len(I), "identical", same, "same picture up to 8 frames off", sum(x is not None for x in late), "other", [(w, x) for w, x in zip(worst, late) if x is None][:20], "offsets", sorted({x for x in late if x is not None}))
