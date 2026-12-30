#!/usr/bin/env python3
"""The recorded journey in the program: memory as in the play core after every press, and pictures of the towns' changed places beside the map drawn by tests/seams.py.
usage (from play/): python3 places.py PROGRAM SEAMS_DIR OUT_DIR"""
import sys, os, re, subprocess, zlib, tempfile, time, pickle
import numpy as np
from PIL import Image, ImageDraw
PROG, SEAMS, OUT = map(os.path.abspath, sys.argv[1:4]); os.makedirs(OUT, exist_ok=True); GQ = os.path.expanduser("~/gq")
c = os.getcwd(); os.chdir(GQ); sys.path.insert(0, "tools"); import gqmap as G
T = G.tileset(1, 1); M = G.region(1, 1); A = np.vectorize(lambda v: T.get(v if v >= 128 else 256 + v, 0))(M)[::2, ::2]; os.chdir(c)
KIND = {0x198c0: "hole", 0x19d80: "tree", 0x19d40: "grave", 0x19e40: "cave", 0x19b40: "boulder", 0x19fc0: "hatch"}
sys.argv = ["x"]; from tr import *
I = chain(pickle.load(open("out/S/c50.pkl", "rb"))); p = P(); g = p.g; L.gb_god(1); L.gb_skip(1); S = []; ref = []; seen = set(); shots = []; t0 = time.time(); n0 = 0
for k, (b, n) in enumerate(I):
    g.run(n, b); S.append("RUN %d %s\nMARK\n" % (n, b)); w = g.wram(); ref.append(zlib.crc32(w)); n0 += n
    if w[0x1f01] & 1 and 1 <= w[0x1f03] <= 0x14 and len(shots) < 48:
        cx, cy = w[0x364] | w[0x365] << 8, w[0x362] | w[0x363] << 8; sc = 0x30 + w[0x1f03]; pal = 0 if sc < 0x37 else 2 if sc in (0x3c, 0x3d) else 1; new = []
        for by in range((cy >> 4) + 1, (cy >> 4) + 8):
            for bx in range((cx >> 4) + 1, (cx >> 4) + 9):
                t = KIND.get(int(A[by & 127, bx & 127]))
                if t in ("cave", "hatch"): key = (pal, t)
                elif t: key = (pal, t, bx & 127, by & 127)
                else: continue
                if key not in seen: new.append(key)
        if new: seen.update(new); S.append("SHOT %s/%05d.ppm\n" % (OUT, k)); shots.append((k, sc, cx, cy, sorted({x[1] for x in new})))
print("play core", round(time.time() - t0), "s", n0, "frames; pictures", len(shots), flush=True); t0 = time.time()
r = subprocess.run([PROG, "--script", "-", "--color", "0", "--rom", "roms/gq1.gb", "--data-dir", OUT, "--god"], input="".join(S), text=True, capture_output=True); assert r.returncode == 0, r.stderr
m = [x.split()[0] for x in r.stdout.split("\n") if re.match("[0-9A-F]{8} [0-9A-F]{8} ", x)]; assert len(m) == len(ref); d = [i for i in range(len(m)) if int(m[i], 16) != ref[i]]
print("program", round(time.time() - t0), "s; memory different after", len(d), "of", len(m), "presses", d[:5], flush=True)
im = Image.new("RGB", (8 * 164, (len(shots) + 7) // 8 * 160)); D = ImageDraw.Draw(im); low = []
for i, (k, sc, cx, cy, new) in enumerate(shots):
    a = Image.open("%s/%05d.ppm" % (OUT, k)).convert("RGB"); f = SEAMS + "/%02x.png" % (0x31 if sc < 0x37 else 0x3c if sc in (0x3c, 0x3d) else 0x37); b = np.asarray(Image.open(f).convert("RGB"))
    q = b[np.ix_([(cy + y) % 2048 for y in range(144)], [(cx + x) % 2048 for x in range(160)])]; s = (np.asarray(a) == q).all(-1).mean() * 100
    if s < 80: low.append((k, hex(sc), round(s)))
    im.paste(a, (i % 8 * 164, i // 8 * 160 + 14)); D.text((i % 8 * 164, i // 8 * 160), "%02x %s %d%%" % (sc, "+".join(new), s), fill="white")
im.save(OUT + "/places.png"); print("same dots as the map below 80 %:", low); sys.exit(bool(d))
