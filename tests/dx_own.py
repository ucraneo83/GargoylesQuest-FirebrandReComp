#!/usr/bin/env python3
"""The DX pictures built into the program beside those from the DX patch itself, in every place of the game: dot for dot the same.  usage: dx_own.py PROGRAM ROM DX.ips"""
import sys, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
prog, rom, dx = map(os.path.abspath, sys.argv[1:4]); P = [(0, n, 0) for n in range(0x23)] + [(0, n, 1) for n in range(5)] + [(1, n, 0) for n in range(0x15)]; t = tempfile.gettempdir()
s = "BOOT\nSAVE %s/own_@.state\n" % t + "".join("LOAD %s/own_@.state\nWARP %d %x %d\nRUN 120 \nHASH\nRUN 25 right+a\nHASH\n" % (t, *p) for p in P)
def run(k, *o): r = subprocess.run([prog, "--script", "-", "--rom", rom, "--data-dir", t, *o], input=s.replace("@", str(k)), text=True, capture_output=True); assert r.returncode == 0, r.stderr; os.remove("%s/own_%s.state" % (t, k)); return [l for l in r.stdout.split("\n") if l.startswith("hash")]
with ThreadPoolExecutor(2) as x: a, b, c = [f.result() for f in (x.submit(run, 1), x.submit(run, 2, "--dx", dx), x.submit(run, 3, "--no-dx"))]
bad = [P[i // 2] for i in range(len(a)) if a[i] != b[i]]; other = sum(u != v for u, v in zip(a, c)); print("pictures", len(a), "different from the patch's:", len(bad), bad[:6], "| different without DX pictures:", other)
ok = len(a) == 2 * len(P) and not bad and other > 60; print("OK" if ok else "NOT OK"); sys.exit(not ok)
