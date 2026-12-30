#!/usr/bin/env python3
"""The whole journey with the DX pictures and reduced flashing on: the game itself must run exactly as without them.
Work RAM after every press beside the play core; save places taken on the way must show the same picture in a new run of the program;
from the places in stages he is dropped into a pit with God mode on; pictures every 300 frames; brightness as made and as shown.
usage (from play/): python3 whole.py PROGRAM DX.ips OUT_DIR   needs roms/gq1.gb and out/S (run.py)"""
import sys, os, re, subprocess, zlib, tempfile, time, shutil
import numpy as np
PROG, DX, OUT = map(os.path.abspath, sys.argv[1:4]); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT + "/pics"); os.makedirs(OUT + "/st"); bad = []
sys.argv = ["x"]; from tr import *
I = chain(pickle.load(open("out/S/c50.pkl", "rb"))); p = P(); g = p.g; L.gb_god(1); L.gb_skip(1); ref = []; S = ["LOG %s/log\n" % OUT]; PL = []; T = 0; nx = 0; keep = []; t0 = time.time()
for k, (b, n) in enumerate(I):
    while n:
        m = min(n, 300); n -= m; g.run(m, b); T += m; S.append("RUN %d %s\nMARK\n" % (m, b)); PL.append("RUN %d %s\n" % (m, b)); ref.append((zlib.crc32(g.wram()), p.place, k))
        if T >= nx: S.append("SHOT %s/pics/p%06d.ppm\n" % (OUT, T)); nx = T + 300
        if k % 170 == 0 and n == 0: keep.append((k, p.place, g.rd(0xc200), g.rd(0xc20a), g.rd(0xc20e))); S.append("SAVE %s/st/%d.state\nRUN 3 %s\nHASH\nLOAD %s/st/%d.state\n" % (OUT, k, b, OUT, k))
print("play core", round(time.time() - t0), "s,", T, "frames,", len(keep), "save places", flush=True)
def run(s, *o):
    r = subprocess.run([PROG, "--script", "-", "--color", "0", "--dx", DX, "--rom", "roms/gq1.gb", "--data-dir", tempfile.gettempdir(), *o], input=s, text=True, capture_output=True); assert r.returncode == 0 and "DX pictures" in r.stderr, r.stderr; return r.stdout.split("\n")
t0 = time.time(); o = run("".join(S), "--god", "--reduced-flashing"); M = [x.split()[0] for x in o if re.match("[0-9A-F]{8} [0-9A-F]{8} ", x)]; H = [x for x in o if x.startswith("hash")]
assert len(M) == len(ref) and len(H) == len(keep), (len(M), len(ref), len(H), len(keep)); d = [i for i in range(len(M)) if int(M[i], 16) != ref[i][0]]
print("program", round(time.time() - t0), "s; work RAM different after", len(d), "of", len(M), "presses", [ref[i][1:] for i in d[:5]], flush=True); bad += d
if os.environ.get("QUICK"): sys.exit(bool(bad))      # only the memory check, about 9 minutes
run("LOG %s/log0\n" % OUT + "".join(PL), "--god"); print("again without the option, for its flashes", flush=True)
# the same places in a new run, one program each time (nothing left over from before)
w = 0
for (k, *_), h in zip(keep, H):
    q = [x for x in run("LOAD %s/st/%d.state\nRUN 3 %s\nHASH\n" % (OUT, k, I[k][0]), "--god") if x.startswith("hash")][0]
    if q != h: w += 1; print("  another picture after loading in a new run: press", k, q, h) if w < 9 else None
print("save places in a new run:", len(keep) - w, "of", len(keep), "same picture and memory (filter off)", flush=True); bad += [1] * w
# pits: his place far below the picture, two seconds after the load. He must be back alive in the same stage, or the stage begins again; no try is lost
n = ok = again = none = 0
for k, pl, o0, life, mv in keep:
    if pl[0] != 2 or pl[1] >= 0x19: continue
    n += 1; q = run("LOAD %s/st/%d.state\nRUN 130 \nRAM %s/a\nPOKE c203 f0\nPOKE c204 f\nRUN 420 \nRAM %s/b\nGOD\n" % (OUT, k, OUT, OUT), "--god"); a, b = (open(OUT + "/" + f, "rb").read() for f in "ab"); os.remove(OUT + "/a"); os.remove(OUT + "/b")
    st = lambda r: (r[0x1f02], r[0x1f17]); y = b[0x203] | b[0x204] << 8; c = q[[x[:3] for x in q].index("god")].split(); good = st(a) == st(b) and b[0x1f01] & 3 == 2 and b[0x200] & 1 and y < 0x800 and b[0x20a] and int(c[4]) + int(c[6]); ok += bool(good); again += int(c[6]) > 0 and int(c[4]) == 0
    if st(a) == st(b) and not int(c[4]) + int(c[6]) or pl[2] & 2 and st(a) == st(b): n -= 1; none += 1; continue          # a boss's room has no pit: nothing happens, or the game goes on by itself
    if not good: print("  press", k, "place", pl, "before", st(a), "after", b[0x1f01] & 3, st(b), "y", y, "life", b[0x20a], c)
print("pits:", ok, "of", n, "in the stage again, alive, no try lost; of these", again, "from its beginning (no safe ground since the load); in rooms without a pit", none, flush=True); bad += [1] * (n - ok)
# flashing: flashes in the worst second over a quarter of the picture (swings of 10 % in linear light), without the option and with it
def ev(f):
    b = np.fromfile(OUT + "/" + f, np.uint8).reshape(-1, 90); lin = (b / 255.) ** 2.2; lo = lin[0].copy(); hi = lin[0].copy(); dr = np.zeros(90); e = np.zeros(lin.shape, bool)
    for t in range(1, len(lin)):
        v = lin[t]; hi = np.maximum(hi, v); lo = np.minimum(lo, v); up = (v - lo >= .1) & (dr <= 0) & (lo < .8); dn = (hi - v >= .1) & (dr >= 0) & (v < .8); z = up | dn; e[t] = z; hi = np.where(z, v, hi); lo = np.where(z, v, lo); dr = np.where(up, 1, np.where(dn, -1, dr))
    c = np.vstack([np.zeros((1, 90), int), np.cumsum(e, 0)]); f = c[60:] - c[:-60]; return np.partition(f, 67, 1)[:, 67] / 2
A, B = ev("log0"), ev("log"); top = lambda x: [int(i) for i in np.flatnonzero((x > 3) & (np.r_[0, x[:-1]] <= 3))][:20]
print("flashes in the worst second: option off %.1f, on %.1f; pictures in a second with more than 3: %d / %d; where still, with the option on: %s" % (A.max(), B.max(), (A > 3).sum(), (B > 3).sum(), top(B)))
print("OK" if not bad else "NOT OK"); sys.exit(bool(bad))
