#!/usr/bin/env python3
"""Writes color/hero_red.h: Firebrand all red, the original drawing without the light line round him, as the user chose it pose by pose (2026-12-30).
Every pose of Firebrand three times: as this program draws him now (blue wings, DX drawings), in the original's drawing with red wings, and in the shades of the Game Boy.
It reads the clean outline from the blue-winged drawing, so BLUE must name a checkout of version 0.4.8 (commit 301790b, with its runtime/ made).
usage: BLUE=DIR gen_hero_red.py DX.gbc (build 26 or 27: its clean outline) PICTURE.png   (needs ~/gq for the list of poses, and Sprite Marker's helper)"""
import sys, os, subprocess, ctypes, glob, tempfile
import numpy as np; from PIL import Image, ImageDraw
H = os.path.expanduser("~/FirebrandReComp/GQ1"); DX, OUT = map(os.path.abspath, sys.argv[1:3]); sys.path.insert(0, "/mnt/d/ClaudeCode/SpriteMarker"); import spritemarker as sm
C = r'''
#include "color_layer.c"
static GBContext cx; static uint8_t wr[0x8000], oam[256];
uint8_t gb_read8(GBContext*c,uint16_t a){(void)c;(void)a;return 0;} void gb_write8(GBContext*c,uint16_t a,uint8_t v){(void)c;(void)a;(void)v;}
void t_begin(const uint8_t*img,int on){static GBPPU p;cx.ppu=&p;cx.wram=wr;cx.oam=oam;gq_color_reset();gq_dx_set(img);gq_dx_on=on;for(int i=0;i<0x90;i++)S.tile[0x40+i]=0x1c000+16*i+1;S.scene=4;gq_line_begin(&cx,0,0);}
void t_tile(const uint8_t*rom,int s,uint32_t*o){for(int y=0;y<8;y++){uint8_t l=rom[S.tile[s]-1+y*2],h=rom[S.tile[s]+y*2];gq_tile_row(&cx,s,1,y,&l,&h);for(int x=0;x<8;x++){int c=(l>>(7-x)&1)|(h>>(7-x)&1)<<1;o[y*8+x]=c?gq_color_obj(&cx,s,c,0x1C,0x6C,9):0;}}}
int t_wing(int s,uint32_t*o){int w=gq_wing_behind(&cx,s);if(w)for(int y=0;y<8;y++){uint8_t l,h;gq_wing_row(w,y,&l,&h);for(int x=0;x<8;x++){int c=(l>>(7-x)&1)|(h>>(7-x)&1)<<1;o[y*8+x]=c?gq_wing_color(c,0x1C):0;}}return w;}
'''
T = tempfile.mkdtemp(); open(T + "/t.c", "w").write(C); subprocess.check_call(["gcc", "-O1", "-shared", "-fPIC", "-w", "-I" + os.environ.get("BLUE", H) + "/color", "-I" + H + "/host", "-I" + H + "/runtime", "-Wl,--unresolved-symbols=ignore-all", "-o", T + "/t.so", T + "/t.c"]); L = ctypes.CDLL(T + "/t.so")
os.chdir(os.path.expanduser("~/gq")); sys.path[:0] = ["tools"]; sys.argv = ["x"]; from sprites import frame, anim, R, gfx
dx = open(DX, "rb").read(); Z = 6; BG = (92, 112, 96); poses = []; seen = set()
for a in range(0x0a):
    for i, f in enumerate(dict.fromkeys(anim(a))):
        fr = frame(f); k = tuple(fr)
        if k in seen or any(not 0x40 <= p[2] < 0xD0 for p in fr): continue
        seen.add(k); poses.append(("%02x.%d" % (a, i), fr))
def draw(fr, on, W, HH, x0, y0):
    L.t_begin(dx, int(on == 1)); im = np.zeros((HH, W, 3), np.uint8); im[:] = BG
    def put(b, y, x, at):
        q = np.array(b, np.uint32).reshape(8, 8); q = q[:, ::-1] if at & 0x20 else q; q = q[::-1] if at & 0x40 else q
        for j in range(8):
            for i in range(8):
                if q[j, i]: im[y - y0 + j, x - x0 + i] = (q[j, i] >> 16 & 255, q[j, i] >> 8 & 255, q[j, i] & 255)
    b = (ctypes.c_uint32 * 64)()
    if on == 1:
        for y, x, v, at in reversed(fr):
            if L.t_wing(v, b): put(b, y, x, at)
    for y, x, v, at in reversed(fr):
        if on == 2: put(np.array([0, 0xFF000000, 0xFFAAAAAA, 0xFFFFFFFF], np.uint32)[gfx(0x1C000 + 16 * (v - 0x40))], y, x, at)          # OBP0 $1C: black, light grey, white
        else: L.t_tile(bytes(R), v, b); put(b, y, x, at)
    return im
xs = [p[1] for _, f in poses for p in f]; ys = [p[0] for _, f in poses for p in f]; x0, y0 = min(xs) - 1, min(ys) - 1; W, HH = max(xs) - x0 + 9, max(ys) - y0 + 9
LIGHT, DARK, BLACK, OUT_ = (0xFF, 0x84, 0x73), (0xB5, 0x31, 0x21), (0, 0, 0), BG
def is_(a, c): return (np.abs(a.astype(int) - c).max(-1) < 8)
def red_a(now, org):
    """the original drawing in red with the clean outline of today: what is outside today stays outside, and a light dot that lies on the edge and is black or gone today stays so"""
    out = is_(now, OUT_); o = org.copy(); o[out] = BG; e = np.zeros_like(out)
    for dy in (-1, 0, 1):
        for dx_ in (-1, 0, 1): e |= np.roll(np.roll(out, dy, 0), dx_, 1)
    o[e & is_(now, BLACK)] = BLACK; miss = is_(o, OUT_) & ~out; o[miss] = now[miss]; return o
def red_b(now):
    """today's drawing, its blue lines in his light red"""
    o = now.copy(); b = (now[..., 2].astype(int) > now[..., 0] + 20) & ~is_(now, OUT_); o[b] = LIGHT; return o
# --- from the chosen poses back to his tiles. Some tiles are used in several poses and need other dots there: then a second tile of the pose tells which
def val(c): return 0 if (np.abs(c.astype(int) - BG) < 8).all() else 1 if c.max() < 8 else 3 if c[1] > 100 else 2
A = {n: red_a(draw(fr, 1, W, HH, x0, y0), draw(fr, 0, W, HH, x0, y0)) for n, fr in poses}; F = dict(poses); USE = {}
for n, fr in poses:
    top = np.full((HH, W), -1); G = []
    for y, x, v, at in fr: g = gfx(0x1C000 + 16 * (v - 0x40)); g = g[:, ::-1] if at & 0x20 else g; G.append(g[::-1] if at & 0x40 else g)
    for k in range(len(fr) - 1, -1, -1):
        y, x = fr[k][0] - y0, fr[k][1] - x0; q = top[y:y + 8, x:x + 8]; q[(G[k] > 0) | (q < 0)] = k
    for k, (y, x, v, at) in enumerate(fr):
        t = np.array([[val(A[n][y - y0 + j, x - x0 + i]) if top[y - y0 + j, x - x0 + i] == k else -1 for i in range(8)] for j in range(8)]); t = t[::-1] if at & 0x40 else t; t = t[:, ::-1] if at & 0x20 else t
        USE.setdefault(v, []).append((n, t))
OUTT = []           # tile, the other tile that must be on the screen (0: always), dots
for v, L_ in sorted(USE.items()):
    groups = []     # poses that can share one drawing
    for n, t in L_:
        for g in groups:
            m = (g[1] >= 0) & (t >= 0)
            if (g[1][m] == t[m]).all(): g[0].append(n); g[1][t >= 0] = t[t >= 0]; break
        else: groups.append([[n], t.copy()])
    groups.sort(key=lambda g: len(g[0])); o = gfx(0x1C000 + 16 * (v - 0x40))
    for j, (ns, t) in enumerate(groups):
        t = np.where(t < 0, o, t); rest = [n for g in groups[j + 1:] for n in g[0]]
        if not rest: OUTT.append((v, 0, t)); continue
        M = [m for m in {p[2] for p in F[ns[0]]} if m != v and not any(m == p[2] for r in rest for p in F[r])]; todo = set(ns)
        while todo:
            c = {m: {n for n in todo if any(m == p[2] for p in F[n])} for m in {p[2] for n in todo for p in F[n]} if m != v and not any(m == p[2] for r in rest for p in F[r])}
            assert c, ("no second tile tells", hex(v), ns); m = max(sorted(c), key=lambda q: len(c[q])); OUTT.append((v, m, t)); todo -= c[m]
def tile(v, have):
    for a, m, t in OUTT:
        if a == v and (not m or m in have): return t
S = Image.new("RGB", (3 * (W * 12 + 26) + 10, 34 + 6 * (HH * 6 + 30)), (28, 24, 32)); d = ImageDraw.Draw(S); COL = {1: BLACK, 2: DARK, 3: LIGHT}; bad = 0
for k, (n, fr) in enumerate(poses):
    im = np.zeros((HH, W, 3), np.uint8); im[:] = BG; have = {p[2] for p in fr}
    for y, x, v, at in reversed(fr):
        g = tile(v, have); g = g[:, ::-1] if at & 0x20 else g; g = g[::-1] if at & 0x40 else g
        for j, i in np.argwhere(g > 0): im[y - y0 + j, x - x0 + i] = COL[int(g[j, i])]
    e = int((np.abs(im.astype(int) - A[n]).max(-1) > 8).sum()); bad += e; X, Y = 10 + k % 3 * (W * 12 + 26), 34 + k // 3 * (HH * 6 + 30); d.text((X, Y), "%s chosen | in the game: %d dots differ" % (n, e), fill=(255, 255, 255), font_size=13)
    S.paste(Image.fromarray(A[n]).resize((W * 6, HH * 6), 0), (X, Y + 20)); S.paste(Image.fromarray(im).resize((W * 6, HH * 6), 0), (X + W * 6 + 6, Y + 20))
S.save(OUT); assert not bad, bad
D = []          # only the dots that differ from the player's ROM, as XOR of the two bit planes
for v, m, t in OUTT:
    x = t ^ gfx(0x1C000 + 16 * (v - 0x40)); b = [sum(int(x[j, i] >> p & 1) << (7 - i) for i in range(8)) for j in range(8) for p in (0, 1)]
    D.append((v, m, b))          # also the unchanged ones: their list is the list of his tiles
open(H + "/color/hero_red.h", "w").write("/* GENERATED by tools/gen_hero_red.py: dots of Firebrand's tiles that change against the player's ROM (XOR), not tiles. */\n#include <stdint.h>\n/* tile, second tile that must be on the screen (0: always), changes */\nstatic const struct { uint8_t tile, with, x[16]; } HERO_RED[] = {\n" + "\n".join("{0x%02x,0x%02x,{%s}}," % (v, m, ",".join(map(str, b))) for v, m, b in D) + "\n};\n")
print(len(D), "entries for", len({v for v, _, _ in D}), "tiles,", sum(1 for d_ in D if d_[1]), "that depend on the pose; all", len(poses), "poses as chosen; dots changed", sum(bin(c).count("1") for *_, b in D for c in b))
