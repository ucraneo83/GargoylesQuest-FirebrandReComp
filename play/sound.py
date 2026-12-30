#!/usr/bin/env python3
"""The sound beside mGBA's in situations both reach by themselves (exact buttons drift apart between emulators): the title left alone, the opening's
room, the first stage with him standing still. Pitch by pitch: spectrum and loudness, ten pieces a second, best shift.
usage (from play/): python3 sound.py PROGRAM OUT_DIR   needs ~/ff4/test/retro.py and libretro-mgba"""
import sys, os, subprocess, tempfile, wave, ctypes as C
import numpy as np
PROG, OUT = map(os.path.abspath, sys.argv[1:3]); os.makedirs(OUT, exist_ok=True); FPS = 4194304 / 70224; sys.path.insert(0, os.path.expanduser("~/ff4/test")); import retro
# ours: a loop in the program's script; UNTIL is not needed, the reference core tells how long each part takes with the same presses
sys.path.insert(0, "core"); from gb import *
talk = [("a", 4), ("", 26)] * 38; begin = [("", 700), ("start", 5), ("", 200), ("start", 5), ("", 150)]
def first_stage(run, place):
    for b, n in begin + talk: run(b, n)
    for _ in range(80):
        if place() == 2: break
        run("down", 8)
    assert place() == 2, place(); run("", 1500)
S = []; g = GB("roms/gq1.gb", 0); 
def ours(b, n): S.append((b, n)); g.run(n, b)
def rec(parts, name):
    subprocess.run([PROG, "--script", "-", "--color", "1", "--rom", "roms/gq1.gb", "--data-dir", tempfile.gettempdir(), "--wav", OUT + "/" + name], input="".join("RUN %d %s\n" % (n, b) for b, n in parts), text=True, check=True, capture_output=True)
    w = wave.open(OUT + "/" + name); return w.getframerate(), np.frombuffer(w.readframes(1 << 30), np.int16).reshape(-1, 2).astype(float)
def mgba(play):
    p = OUT + "/gq1.gb"; open(p, "wb").write(open("roms/gq1.gb", "rb").read()); e = retro.Retro("/usr/lib/x86_64-linux-gnu/libretro/mgba_libretro.so", p, OUT); buf = []; cnt = [0]
    @C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
    def batch(q, n): buf.append(C.string_at(q, n * 4)); return n
    e.lib.retro_set_audio_sample_batch(batch); e.cb_keep = batch
    def run(b, n): e.held = {retro.BUTTONS[x] for x in b.split("+") if x}; e.run(n); cnt[0] += n
    play(run, lambda: e.read(0xdf01, 1)[0] & 3); os.remove(p); d = np.frombuffer(b"".join(buf), np.int16).reshape(-1, 2).astype(float); return len(d) / (cnt[0] / FPS), d
ed = np.geomspace(60, 9000, 41); F = 10.
def spec(x, r):
    k = int(len(x) / r * F) - 1; n = int(r / F); W = np.hanning(n); f = np.fft.rfftfreq(n, 1 / r); q = np.stack([x[int(i * r / F):int(i * r / F) + n] for i in range(k)])
    X = np.abs(np.fft.rfft((q - q.mean(1, keepdims=True)) * W)) ** 2; return np.stack([X[:, (f >= lo) & (f < max(hi, lo + r / n))].sum(1) for lo, hi in zip(ed, ed[1:])], 1), q.std(1)
def compare(nm, a, ra, b, rb):          # the last part of both, shifted against each other in hundredths until they fit best
    bad = 0
    for ch, side in ((0, "left"), (1, "right")):
        A, la = spec(a[:, ch], ra); best = (-1,)
        for d in np.arange(-150, 151, 2) / 100.:
            z = b[max(0, int(d * rb)):, ch]; y = a if d >= 0 else a[int(-d * ra):]; A, la = spec(y[:, ch], ra); B, lb = spec(z, rb); k = min(len(A), len(B)); X, Y = np.sqrt(A[:k]), np.sqrt(B[:k]); lim = .05 * max(la.max(), 1), .05 * max(lb.max(), 1); on = (la[:k] > lim[0]) & (lb[:k] > lim[1])
            if not on.any(): continue
            c = (X * Y).sum(1) / np.sqrt((X ** 2).sum(1) * (Y ** 2).sum(1) + 1e-9); s = c[on].mean()
            if s > best[0]: best = (s, d, int(on.sum()), (c[on] < .8).mean(), np.corrcoef(la[:k], lb[:k])[0, 1], ((la[:k] > lim[0]) != (lb[:k] > lim[1])).mean(), np.median(lb[:k][on] / la[:k][on]))
        print("%-12s %-5s shift %+.2f s, sounding pieces %d, alike %.3f, unlike pieces %.0f %%, loudness follows %.3f, sound in only one %.0f %%, level %.2f" % ((nm, side) + best[1:3] + (best[0], best[3] * 100, best[4], best[5] * 100, best[6]))); bad += best[0] < .9
    return bad
ra, a = rec([("", 3600)], "title.wav"); rb, b = mgba(lambda run, place: run("", 3600)); print("rates", ra, round(rb)); bad = compare("title", a, ra, b, rb)
first_stage(ours, lambda: g.rd(0xdf01) & 3); ra, a = rec(S, "stage.wav"); rb, b = mgba(first_stage); w = int(24 * ra), int(24 * rb); bad += compare("first stage", a[-w[0]:], ra, b[-w[1]:], rb)
t0 = sum(n for x, n in begin) / FPS; bad += compare("opening room", a[int(t0 * ra):int((t0 + 18) * ra)], ra, b[int(t0 * rb):int((t0 + 18) * rb)], rb)
print("OK" if not bad else "LOOK AT IT")
