#!/usr/bin/env python3
"""The clock of this program beside the reference core, frame by frame: where they part, and by how much.  usage: clock.py PROGRAM ROM FRAMES SEED"""
import sys, os, subprocess
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lockstep.py")).read().split("g = GB(rom, 0)")[0]
exec(src); g = GB(rom, 0); last = None; n = 0
for i, b in enumerate(F):
    g.run(1, b); a = m[i].split(); d = (int(a[2]) - L.gb_cyc(g.p) + 2**31) % 2**32 - 2**31
    if d != last:
        print(i, "clock ahead", d, "pc", a[3], "ref", hex(g.reg("pc")), "place", g.rd(0xdf01) & 3, g.rd(0xdf02), g.rd(0xdf03), "lcdc %02x" % g.io()[0x40]); last = d; n += 1
        if n > 60: break
