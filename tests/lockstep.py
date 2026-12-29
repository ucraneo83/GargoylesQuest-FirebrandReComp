#!/usr/bin/env python3
"""Work RAM and picture after every frame, this program beside the DX project's Game Boy core on the original ROM, same buttons from power-on.
usage: lockstep.py PROGRAM ROM [FRAMES] [SEED]"""
import sys, os, subprocess, random, zlib
prog, rom = map(os.path.abspath, sys.argv[1:3]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 6000; r = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__ if "lockstep" in __file__ or "clock" in __file__ else ".")), "core")); from gb import GB, L, C
I = [(700, ""), (5, "start"), (200, ""), (5, "start"), (150, "")] + [(6, "a") if i % 2 else (24, "") for i in range(80)]
while sum(n for n, b in I) < N: I.append((r.choice([4, 10, 20, 40]), r.choice(["right", "left", "up", "down", "a", "b", "right+a", "right+b", "", "start"] if r.random() < .3 else ["right", "right+a", "a", "b", "down", "left"])))
F = [b for n, b in I for _ in range(n)][:N]
p = subprocess.run([prog, "--script", "-", "--color", "1", "--rom", rom, "--data-dir", "/tmp"], input="".join("RUN 1 %s\nMARK\n" % b for b in F), text=True, capture_output=True); assert p.returncode == 0, p.stderr
m = p.stdout.split("\n"); K = [x[:17] for x in m]; g = GB(rom, 0); bad = []; run = worst = 0; places = set()
for i, b in enumerate(F):
    g.run(1, b); k = "%08X %08X" % (zlib.crc32(C.string_at(L.gb_wram(g.p), 0x2000)), zlib.crc32(b"".join(bytes([255 - 85 * x]) for x in range(0)) + g.img().convert("L").tobytes()))
    places.add((g.rd(0xdf01) & 3, g.rd(0xdf02), g.rd(0xdf03)))
    if k != K[i]: bad.append((i, k[:8] == m[i][:8], k[9:] == K[i][9:], hex(g.reg("pc")), g.rd(0xc26a)))
    run = run + 1 if k[:8] != m[i][:8] else 0; worst = max(worst, run)
    if run > 60: break
print("frames", i + 1, "of", N, "places", sorted(places), "| different", len(bad), "RAM", sum(not b[1] for b in bad), "picture", sum(not b[2] for b in bad), "longest RAM run", worst, "first (frame, RAM same, picture same, pc, counter):", bad[:40])
