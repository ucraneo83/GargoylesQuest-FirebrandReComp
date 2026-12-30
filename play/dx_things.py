#!/usr/bin/env python3
"""Every tile of scenery and figures with its colours, met in a whole recorded game, bosses and ending included: this program beside the DX ROM.
Both games were played for themselves, so nothing needs to happen at the same time: what the program shows in a scene must be among what DX shows there.
usage: dx_things.py native PROGRAM OUT        (from play/; the recorded journey, 14 minutes beside another run; keeps a state at each step in OUT)
       dx_things.py dx DX.gbc OUT PART/PARTS  (the DX project's journey ~/gq/out/play/c50.pkl)
       dx_things.py compare OUT DX.gbc"""
import sys, os, subprocess, pickle, zlib, collections, glob, time
import numpy as np
mode = sys.argv[1]; Q = os.path.expanduser("~/gq")
if mode == "native":
    PROG, OUT = map(os.path.abspath, sys.argv[2:4]); sys.argv = ["x"]; from tr import *; import story
    I = []; S = []; f = 0
    for n, _ in story.STEPS:
        c = chain(pickle.load(open("out/S/%s.pkl" % n, "rb"))); assert c[:len(I)] == I or not I
        for b, k in c[len(I):]:
            while k:
                m = min(k, 12 - f % 12); S.append("RUN %d %s" % (m, b)); f += m; k -= m
                if f % 12 == 0: S.append("THINGS %s/native.bin" % OUT)
        I = c; S.append("SAVE %s/%s.state" % (OUT, n))
        if n == "c50": break
    r = subprocess.run([PROG, "--script", "-", "--god", "--color", "0", "--rom", "roms/gq1.gb", "--data-dir", OUT], input="\n".join(S) + "\n", text=True, capture_output=True); print("frames", f, "exit", r.returncode, os.path.getsize(OUT + "/native.bin") // 264, "things")
elif mode == "dx":
    dx, OUT = map(os.path.abspath, sys.argv[2:4]); part, parts = map(int, sys.argv[4].split("/")); os.chdir(Q); sys.path[:0] = ["out/play/tools", "core", "test", "tools"]; sys.argv = ["x"]
    from pl import *; import ctypes
    n = pickle.load(open("out/play/c50.pkl", "rb")); N = []
    while n: N.append(n); n = n.up
    N = N[::-1]; F = [0]
    for m in N: F.append(F[-1] + sum(c for b, c in m.inp))
    lo, hi = F[-1] * part // parts, F[-1] * (part + 1) // parts; g = GB(open(dx, "rb").read(), 1); g.brk(-1); out = set(); cache = {}; t = time.time(); f = 0; fresh = True
    def pal(o): p = np.frombuffer(g.pal(o), "<u2").reshape(8, 4); return p
    def tile(data, p, obj):
        k = (data, p.tobytes(), obj); v = cache.get(k)
        if v is None:
            d = np.frombuffer(data, np.uint8); b = np.unpackbits(d.reshape(8, 2), axis=1).reshape(8, 2, 8); c = b[:, 0] | b[:, 1] << 1; q = p[c].astype(np.uint16)
            if obj: q = np.where(c == 0, 0xFFFF, q & 0x7FFF).astype(np.uint16)
            else: q = q & 0x7FFF
            v = cache[k] = q.astype(np.uint16).tobytes()
        return v
    def look():
        io = g.io(); r = g.rd
        if not io[0x40] & 0x80 or r(0xC669) != 0x6C or r(0xC66A) != 0x1C: return
        V = [g.vram(0), g.vram(1)]; O = g.oam(); sc = r(0xFF8B); ob1 = r(0xC66B); po, pb = pal(1), pal(0)
        for j in range(0, 160, 4):
            if 0 < O[j] < 160 and 0 < O[j + 1] < 168: s, a = O[j + 2], O[j + 3]; out.add((111, sc, s, ob1, tile(V[a >> 3 & 1][s * 16:s * 16 + 16], po[a & 7], 1)))
        M = 0x1C00 if io[0x40] & 8 else 0x1800; X, Y = io[0x43] // 8, io[0x42] // 8; H = 18 if not (io[0x40] & 0x20 and io[0x4A] < 144) else io[0x4A] // 8
        for v, a in {(V[0][z], V[1][z]) for y in range(H + 1) for z in [M + ((Y + y) & 31) * 32 + ((X + x) & 31) for x in range(21)]}: q = v if v >= 128 or io[0x40] & 0x10 else 256 + v; out.add((98, sc, v, 0, tile(V[a >> 3 & 1][q * 16:q * 16 + 16], pb[a & 7], 0)))
    for i, m in enumerate(N):
        if F[i + 1] <= lo or F[i] >= hi: continue
        if m.up and m.up.snap: g.load(zlib.decompress(m.up.snap))
        for b, c in m.inp:
            while c: k = min(c, 12); g.run(k, b); c -= k; f += k; look()
    pickle.dump(out, open("%s/dx%d.pkl" % (OUT, part), "wb")); print("part", part, "frames", f, "things", len(out), round(time.time() - t), "s")
else:
    OUT = sys.argv[2]; new = open(sys.argv[3], "rb").read(); DX = set().union(*(pickle.load(open(f, "rb")) for f in glob.glob(OUT + "/dx*.pkl"))); K = collections.defaultdict(set); ANY = collections.defaultdict(set)
    for a in DX: K[a[:4]].add(a[4]); ANY[a[0]].add(a[4])
    A = np.fromfile(OUT + "/native.bin", np.dtype([("h", "u1", 4), ("from", "<u4"), ("dot", "<u4", 64)])); C = collections.Counter(); rest = set()
    obj = np.frombuffer(new[0x21400:0x21440], "<u2").reshape(8, 4) & 0x7FFF; bg = lambda s: np.frombuffer(new[0x22000 + new[0x21000 + s] * 512:][:64], "<u2").reshape(8, 4) & 0x7FFF
    for r in A:
        k = tuple(int(v) for v in r["h"]); k = k if k[0] == 111 else (k[0], k[1], k[2], 0); d = r["dot"]; q = np.where(d >> 24, 0xFFFF, (d >> 19 & 31) | (d >> 11 & 31) << 5 | (d >> 3 & 31) << 10).astype(np.uint16); b = q.tobytes(); a = int(r["from"]) - 1
        if b in K.get(k, ()): C["the same in the same scene of DX"] += 1; continue
        if b in ANY[k[0]]: C["the same in another scene of DX"] += 1; continue
        t = new[0x21800 + (a - 0x18000) // 16] if 0x18000 <= a < 0x20000 else 0; p = obj[t >> 4 & 7] if k[0] == 111 else bg(k[1])[t & 7]
        if {int(v) for v in q if v != 0xFFFF} <= {int(v) for v in p}: C["not met in DX's game (or met in an older build's drawing), colours as in the ROM's table"] += 1; continue
        C["OTHERS"] += 1; rest.add(("sprite" if k[0] == 111 else "scenery", "%02x" % k[1], "%05x" % a, " ".join("%04x" % v for v in sorted({int(v) for v in q if v != 0xFFFF}))))
    print(dict(C)); print("others (expected: his wings in the burning city, 4dcb, and the falling stones, 318c 56b5):"); [print(" ", *x) for x in sorted(rest)]
