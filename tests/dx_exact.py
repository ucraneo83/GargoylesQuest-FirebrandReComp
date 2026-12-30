#!/usr/bin/env python3
"""The DX colours and pictures of this program beside the DX ROM itself, dot for dot (the ROM runs in the DX project's Game Boy Color core).
The two do not need the same time for a frame's work, so for every picture of the program the DX picture of the same moment is looked for:
the same sprites, camera and frame counter in work RAM, now and one frame before.   usage: dx_exact.py PROGRAM ROM DX.gbc OUT_DIR [PART/PARTS]   (needs ~/gq)"""
import sys, os, subprocess, collections, shutil, tempfile
import numpy as np
from PIL import Image
prog, rom, dx, out = map(os.path.abspath, sys.argv[1:5]); part, parts = map(int, (sys.argv[5] if len(sys.argv) > 5 else "0/1").split("/")); os.makedirs(out, exist_ok=True)
G = os.path.expanduser("~/gq"); sys.path[:0] = [G + "/core", G + "/test"]; from gb import GB; from warp import warp
A = [(8, ""), (30, "right"), (24, "right+a"), (3, "b"), (14, ""), (20, "left"), (12, "down")]; T = [(8, ""), (24, "down"), (20, "right"), (8, "a"), (16, ""), (16, "up"), (12, "start")]
P = ([(0, n, 0) for n in range(0x23) if n not in (0x1f, 0x21)] + [(0, n, 1) for n in (2, 3, 4)] + [(1, n, 0) for n in range(0x2c)])[part::parts]
if os.environ.get('ONLY'): P = [tuple(int(v, 16) for v in x.split(':')) for x in os.environ['ONLY'].split(',')]      # kind:number:half, with every differing picture named
D = tempfile.mkdtemp(dir="/dev/shm"); p = subprocess.Popen([prog, "--script", "-", "--color", "0", "--rom", rom, "--data-dir", D], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
def say(s, end):
    p.stdin.write(s); p.stdin.flush()
    while True:
        l = p.stdout.readline(); assert l, "the program ended"
        if l.startswith(end): return l
say("BOOT\nSAVE %s/b.state\n" % D, "save"); g = GB(dx, 1); g.brk(0x01e1)
for i in range(400):
    if g.run(5, "start" if i % 4 == 0 else ""): break
g.brk(-1); st = g.save()
sys.path.insert(0, G + "/tools"); _c = os.getcwd(); os.chdir(G); import gqmap; os.chdir(_c); SL = {}
def slopes(k, w):          # dots where DX (build 27) cannot show the wall behind a slope: all but the first tile of the blocks 1EA40 and 19500
    if k[0] or k[1] not in (0, 4): return None
    if k not in SL: _c = os.getcwd(); os.chdir(G); M, T = gqmap.region(*k), gqmap.tileset(*k); os.chdir(_c); SL[k] = np.vectorize(lambda v: T.get(v if v >= 128 else 256 + v, 0) or 0)(M)
    A = SL[k]; y = np.arange(144) + (w[0x362] | w[0x363] << 8); x = np.arange(160) + (w[0x364] | w[0x365] << 8); a = A[np.ix_(y // 8 % A.shape[0], x // 8 % A.shape[1])]; return np.isin(a & ~0x3F, (0x1EA40, 0x19500)) & (a & 0x3F > 0)
def key(w):      # DX keeps palette and tile bank in the four low bits of a sprite's last byte
    return b"".join(w[i:i + 3] + bytes([w[i + 3] & 0xF0]) for i in range(0, 0xA0, 4) if 0 < w[i] < 160) + b"|" + w[0x362:0x366] + w[0x7AF:0x7B0]
tot = same = miss = known = 0; per = []; pairs = collections.Counter(); left = collections.Counter()
for k in P:
    I = A if k[0] == 0 else T; F = [b for n, b in I for _ in range(n)]; N = len(F)
    if os.path.exists(D + "/ram"): os.remove(D + "/ram")
    say("LOAD %s/b.state\nWARP %d %x %d\nRUN 420\nRAM %s/ram\nSCENE\n" % (D, *k, D), "scene"); at = open(D + "/ram", "rb").read(); os.remove(D + "/ram")
    say("".join("RUN 1 %s\nSHOT %s/%d.ppm\nRAM %s/ram\n" % (b, D, i, D) for i, b in enumerate(F)) + "SCENE\n", "scene")
    ram = open(D + "/ram", "rb").read(); g.load(st); warp(g, *k, 420); hold = g.save(); hit = 0
    for i in range(80):              # DX loads more slowly: on to the moment where the program stood
        if key(g.wram()) == key(at): hit = 1; break
        g.run(1, "")
    if not hit: g.load(hold)
    for i in range(0x100, 0x1F00): g.wr(0xC000 + i, at[i])      # all counters and things as in the program (not the sprite list and the stack)
    seen = collections.defaultdict(list); u = b''
    for i in range(N + 12):
        g.run(1, F[i] if i < N else ""); v = u; u = key(g.wram()); seen[v + b'/' + u + g.wram()[0x26A:0x26B]].append((i, np.asarray(g.img()) >> 3))
    K = [key(ram[i * 8192:i * 8192 + 8192]) for i in range(N)]; ok = m = 0; worst = (0, None)
    for i in range(12, N):            # the picture shows the list of one frame before: both must be the same. The first ones, while moving tiles catch up, do not count
        q = seen.get(K[i - 1] + b'/' + K[i] + ram[i * 8192 + 0x26A:i * 8192 + 0x26B])
        if not q: m += 1; continue
        a = np.asarray(Image.open("%s/%d.ppm" % (D, i)).convert("RGB")); free = slopes(k, ram[i * 8192:i * 8192 + 8192]); d = [(a >> 3 != b).any(-1) & (True if free is None else ~free) for _, b in q]; known += int(free is not None and ((a >> 3 != q[0][1]).any(-1) & free).any()); z = min(range(len(d)), key=lambda j: d[j].sum()); n = int(d[z].sum())
        if not n: ok += 1; continue
        b = q[z][1] << 3
        if os.environ.get('ONLY'): Y, X = np.nonzero(d[z]); print(k, 'picture', i, 'counter %02x' % ram[i * 8192 + 0x26A], n, 'dots, x %d-%d y %d-%d' % (X.min(), X.max(), Y.min(), Y.max()), collections.Counter('%02x%02x%02x>%02x%02x%02x' % (*u, *v) for u, v in zip(a[d[z]] & 248, b[d[z]])).most_common(3), flush=True)
        for u, v in zip(a[d[z]][:400] & 248, b[d[z]][:400]): pairs["%02x%02x%02x>%02x%02x%02x" % (*u, *v)] += 1
        if n > worst[0]: worst = (n, i, a, b, d[z])
    tot += N - 12; same += ok; miss += m; per.append((k, ok, N - 12 - m, m, worst[0]))
    if worst[0]:
        im = Image.new("RGB", (486, 144)); im.paste(Image.fromarray(worst[2]), (0, 0)); im.paste(Image.fromarray(worst[3]), (163, 0)); im.paste(Image.fromarray((worst[4] * 255).astype(np.uint8)), (326, 0)); im.save("%s/%d_%02x_%d.png" % (out, *k))
p.stdin.close(); shutil.rmtree(D)
print("pictures with the known difference at slopes:", known); print("pictures %d, moment found in DX %d, all dots the same %d (%.2f%%)" % (tot, tot - miss, same, 100 * same / max(1, tot - miss)))
for k, ok, f, m, w in per:
    if ok < f or m > 20: print("%d:%02x.%d same %d of %d, not found %d, most dots different %d" % (*k, ok, f, m, w))
print("program>DX", pairs.most_common(24)); sys.exit(same != tot - miss)
