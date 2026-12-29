#!/usr/bin/env python3
"""God mode: random play that gets hurt and killed without it must cost no life and no try with it.  usage: god.py PROGRAM ROM [FRAMES]"""
import sys, os, subprocess, tempfile
prog, rom = map(os.path.abspath, sys.argv[1:3]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 12000; tot = [0, 0, 0]; bad = 0; normal = 0
for seed in map(int, os.environ.get("SEEDS", "1 2 3 4 5 6").split()):
    argv, sys.argv = sys.argv, ["x", prog, rom, str(N), str(seed)]; here = os.path.dirname(os.path.abspath(__file__)); __file__ = here + "/lockstep.py"; exec(open(__file__).read().split("p = subprocess")[0]); sys.argv = argv
    for god in ("", "--god"):
        with tempfile.TemporaryDirectory() as t:
            q = t + "/ram"; p = subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", t] + [god] * bool(god), input="".join("RUN 1 %s\nRAM %s\n" % (b, q) for b in F) + "GOD\n", text=True, capture_output=True); assert p.returncode == 0, p.stderr
            d = open(q, "rb").read()
        S = [d[i * 8192:i * 8192 + 8192] for i in range(N)]; st = [(s[0x1f01] & 3, s[0x20a] if s[0x200] & 1 or (s[0x1f01] & 3) != 2 else -1, s[0x1f17], s[0x1f02], s[0x1f06]) for s in S]
        lost = sum(0 <= b[1] < a[1] for a, b in zip(st, st[1:]) if a[0] == b[0] == 2 and a[3] == b[3]); tries = sum(b[2] != a[2] and (b[2] < a[2] or b[2] == 255) for a, b in zip(st[1100:], st[1101:]))
        g = p.stdout.split("god ")[-1].split(); print("seed", seed, god or "normal", "| times life went down", lost, "| tries lost", tries, "|", " ".join(g), "| places", sorted({(x[0], x[3], x[4]) for x in st if x[0] == 2}))
        if god: bad += lost + tries; tot = [a + int(b) for a, b in zip(tot, g[1::2])]
        else: normal += lost + tries
# falls and deaths by force, in the first stage: his place put far below the picture, or he is gone (as when life is out)
def force(god, kind, times, gap, stage):
    with tempfile.TemporaryDirectory() as t:
        L_ = ["BOOT", "WARP 0 %d 0" % stage, "RUN 700 ", "RAM %s/a" % t]
        for k in range(times): L_ += (["POKE c203 f0", "POKE c204 3"] if kind == "fall" else ["POKE c664 1", "POKE c200 0"]) + ["RUN %d " % gap]
        L_ += ["RUN 700 ", "RAM %s/b" % t, "SHOT %s/p.ppm" % t, "RUN 60 right", "RAM %s/c" % t, "GOD"]
        p = subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", t] + ["--god"] * god, input="\n".join(L_) + "\n", text=True, capture_output=True); assert p.returncode == 0, p.stderr
        a, b, c = [open(t + "/" + n, "rb").read() for n in "abc"]
    xy = lambda r: (r[0x206] | r[0x207] << 8, r[0x203] | r[0x204] << 8); return a, b, c, xy, p.stdout.split("god ")[-1].split()
for kind, stage in (("fall", 0), ("gone", 0), ("fall", 6)):
    for god, times, gap in ((0, 1, 60), (1, 1, 60), (1, 3, 50), (1, 14, 50)):
        a, b, c, xy, g = force(god, kind, times, gap, stage); st = lambda r: (r[0x1f01] & 3, r[0x1f02], r[0x1f17], r[0x20a])
        ok = True if not god else st(b)[:3] == st(a)[:3] and b[0x200] & 1 and c[0x200] & 1 and xy(c) != xy(b)
        if god: tot[1] += int(g[3]); tot[2] += int(g[5])
        if god and not ok: bad += 1
        print("stage", stage, kind, "x%d" % times, "god" if god else "normal", "before", st(a), xy(a), "after", st(b), xy(b), "then right", xy(c), " ".join(g), "" if not god else "ok" if ok else "WRONG")
print("hits, put back, stage again:", tot, "| lost without:", normal, "with:", bad); print("OK" if not bad and normal and tot[0] and tot[1] else "NOT OK"); sys.exit(not (not bad and normal and tot[0] and tot[1]))
