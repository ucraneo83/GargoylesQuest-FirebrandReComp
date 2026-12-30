#!/usr/bin/env python3
"""From power-on: title, fades, story, password entry, dialogue, pause panel, first steps - this program beside the DX ROM, dot for dot (see dx_exact.py).
The two drift apart by loading times, so each picture is looked for among DX's pictures of the same moment (sprites, camera and the text on the screen).
usage: dx_boot.py PROGRAM ROM DX.gbc OUT_DIR [game|password]"""
import sys, os, subprocess, collections, shutil, tempfile, random
import numpy as np
from PIL import Image
prog, rom, dx, out = map(os.path.abspath, sys.argv[1:5]); kind = sys.argv[5] if len(sys.argv) > 5 else "game"; os.makedirs(out, exist_ok=True)
G = os.path.expanduser("~/gq"); sys.path[:0] = [G + "/core", G + "/test"]; from gb import GB
r = random.Random(3)
if kind == "game": I = [(420, ""), (5, "start"), (120, ""), (5, "start"), (260, "")] + [(5, "a"), (35, "")] * 14 + [(40, "right"), (5, "start"), (50, ""), (6, "down"), (12, ""), (6, "down"), (20, ""), (5, "start"), (30, ""), (30, "right+a"), (4, "b"), (40, "")]
else: I = [(300, ""), (5, "start"), (90, ""), (5, "down"), (15, ""), (5, "start"), (150, "")] + [(4, b) if i % 2 == 0 else (10, "") for i in range(60) for b in [r.choice(["right", "down", "a", "left", "up"])]] + [(5, "start"), (120, "")]
F = [b for n, b in I for _ in range(n)]; N = len(F); D = tempfile.mkdtemp(dir="/dev/shm")
def key(w): return b"".join(w[i:i + 3] + bytes([w[i + 3] & 0xF0]) for i in range(0, 0xA0, 4) if 0 < w[i] < 160) + b"|" + w[0x362:0x366] + w[0x669:0x66C]
g = GB(dx, 1); seen = collections.defaultdict(list); u = b""
for i in range(N + 90): g.run(1, F[i] if i < N else ""); v = u; u = key(g.wram()); seen[v + b"/" + u].append((i, (np.asarray(g.img()) >> 3).astype(np.uint8)))
ok = miss = 0; bad = []; K = b""
for a0 in range(0, N, 300):          # the program goes on where it stopped: pictures of 300 frames at a time
    s = ("LOAD %s/s\n" % D if a0 else "") + "".join("RUN 1 %s\nSHOT %s/%d.ppm\nRAM %s/ram\n" % (F[i], D, i, D) for i in range(a0, min(N, a0 + 300))) + "SAVE %s/s\n" % D
    p = subprocess.run([prog, "--script", "-", "--color", "0", "--rom", rom, "--data-dir", D], input=s, text=True, capture_output=True); assert p.returncode == 0
    m = open(D + "/ram", "rb").read(); os.remove(D + "/ram")
    for i in range(a0, min(N, a0 + 300)):
        f = "%s/%d.ppm" % (D, i); a = np.asarray(Image.open(f).convert("RGB")) >> 3; os.remove(f); k = key(m[(i - a0) * 8192:(i - a0 + 1) * 8192]); q = seen.get(K + b"/" + k); K = k
        q = [x for x in q or [] if abs(x[0] - i) < 90]
        if not q: miss += 1; continue
        n = [(int((a != b).any(-1).sum()), j) for j, (_, b) in enumerate(q)]; w = min(n)
        if w[0] == 0: ok += 1
        else: bad.append((i, w[0], a, q[w[1]][1]))
shutil.rmtree(D); print(kind, "pictures", N, "moment found in DX", N - miss, "the same", ok); c = collections.Counter(); runs = []
for i, n, a, b in bad:
    if runs and i - runs[-1][1] <= 2: runs[-1][1] = i; runs[-1][2] = max(runs[-1][2], n)
    else:
        runs.append([i, i, n]); im = np.hstack([a << 3, b << 3, np.repeat(((a != b).any(-1) * 255)[..., None], 3, 2)]).astype(np.uint8); Image.fromarray(im).save("%s/%s_%05d.png" % (out, kind, i))
    d = (a != b).any(-1); c.update("%02x%02x%02x>%02x%02x%02x" % (*(x << 3), *(y << 3)) for x, y in zip(a[d][:300], b[d][:300]))
print("differing, from..to (most dots):", [tuple(x) for x in runs][:40]); print(c.most_common(12))
