#!/usr/bin/env python3
"""Every background of the game drawn whole with the real colour layer, and a list of colour seams: neighbouring dots of two tiles
that are the same shade on the Game Boy but get different colours here. usage: seams.py PROGRAM ROM DX.gbc OUT_DIR [GQ_DIR]
The maps are read with the DX project's tools/gqmap.py (needs its folder)."""
import sys, os, subprocess, ctypes, collections, glob
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if os.path.basename(os.path.dirname(os.path.abspath(__file__))) == "tests" else os.getcwd()
PROG, ROM, DX, OUT = map(os.path.abspath, sys.argv[1:5]); GQ = sys.argv[5] if len(sys.argv) > 5 else os.path.expanduser("~/gq"); os.makedirs(OUT, exist_ok=True)
C = r'''
#include "color_layer.c"
static GBContext cx; static uint8_t wr[0x8000];
uint8_t gb_read8(GBContext *c, uint16_t a){(void)c;(void)a;return 0;}
void gb_write8(GBContext *c, uint16_t a, uint8_t v){(void)c;(void)a;(void)v;}
void t_begin(const uint8_t*img,const uint32_t*tile,int scene){static uint8_t oam[256];cx.wram=wr;cx.oam=oam;gq_color_reset();gq_dx_set(img);memcpy(S.tile,tile,sizeof S.tile);S.scene=scene;gq_line_begin(&cx,0,0);cam_x=cam_y=0;}
int t_class(int s){return bgc[s];}
void t_draw(const uint8_t*vram,const uint16_t*map,int w,int h,uint32_t*out,uint8_t*raw){
 for(int y=0;y<h*8;y++)for(int x=0;x<w;x++){int s=map[(y>>3)*w+x];uint8_t l=0,u=0;l=vram[s*16+(y&7)*2];u=vram[s*16+(y&7)*2+1];
  uint8_t l0=l,u0=u;gq_tile_row(&cx,s,0,y&7,&l,&u);
  for(int i=0;i<8;i++){int v=(l>>(7-i)&1)|(u>>(7-i)&1)<<1;out[y*w*8+x*8+i]=gq_color_bg(&cx,s,v,0x6C,0,x*8+i,y);raw[y*w*8+x*8+i]=0x6C>>(2*((l0>>(7-i)&1)|(u0>>(7-i)&1)<<1))&3;}}}
'''
open(OUT + "/t.c", "w").write(C); inc = sorted({os.path.dirname(p) for p in glob.glob(HERE + "/runtime/**/*.h", recursive=True)})
subprocess.check_call(["gcc", "-O2", "-shared", "-fPIC", "-w", "-I" + HERE + "/color", "-I" + HERE + "/host", *["-I" + i for i in inc], "-Wl,--unresolved-symbols=ignore-all", "-o", OUT + "/t.so", OUT + "/t.c"])
L = ctypes.CDLL(OUT + "/t.so"); os.chdir(GQ); sys.path.insert(0, "tools"); import gqmap as G
rom = open(ROM, "rb").read(); dx = open(DX, "rb").read(); total = collections.Counter(); where = {}
def table(a):        # the tiles as the running game has them (blank ones and moving ones are not in the lists of the ROM)
    t, n = a; f = "%s/run%d_%02x" % (OUT, t, n)
    o = subprocess.run([PROG, "--script", "-", "--rom", ROM, "--data-dir", OUT, "--color", "0"], input="BOOT\nWARP %d %x 0\nRUN 260\nCLASSES %s.txt\nSHOT %s.ppm\n" % (t, n, f, f) + "".join("PEEK %x\n" % i for i in range(0x8000, 0x9800)), text=True, capture_output=True, check=True)
    return a, ([int(l.split()[2], 16) for l in open(f + ".txt")], bytes(int(l[5:], 16) for l in o.stdout.split("\n") if l[4:5] == "="))
from concurrent.futures import ThreadPoolExecutor
# one area of each kind: the others have the same map and the same tiles
AREAS = [(0, n, 0) for n in (0, 1, 2, 3, 4, 5, 6, 10, 13, 15, 8, 12, 17, 25, 26, 27, 28, 29, 30, 32)] + [(0, 0, 1), (0, 1, 1), (0, 2, 1)] + [(1, 0, 0), (1, 1, 0), (1, 7, 0), (1, 12, 0)]
if os.environ.get('ONLY'): AREAS = [a for a in AREAS if a[0] == int(os.environ['ONLY'])]      # 1 = towns, rooms and the world map
RUN = dict(ThreadPoolExecutor(2).map(table, sorted({(t, n) for t, n, _ in AREAS})))
for t, n, sub in AREAS:
    try: M = G.region(t, n, sub); T = G.tileset(t, n, sub)
    except Exception as e: print("no map", t, n, sub, e); continue
    sc = n + (0x30 if t else 0) + (0x60 if sub else 0); m = np.where(M >= 128, M, M + 256).astype(np.uint16); h, w = m.shape
    tile = np.zeros(384, np.uint32)
    tile[:] = RUN[t, n][0]; vram = bytearray(RUN[t, n][1]); assert len(vram) == 6144
    for k, a in T.items() if sub else ():
        if 0 <= k < 384: tile[k] = a + 1; vram[k * 16:k * 16 + 16] = rom[a:a + 16]
    p = np.zeros((h * 8, w * 8), np.uint32); r = np.zeros((h * 8, w * 8), np.uint8)
    L.t_begin(dx, tile.ctypes.data_as(ctypes.c_void_p), sc); L.t_draw(bytes(vram), m.ctypes.data_as(ctypes.c_void_p), w, h, p.ctypes.data_as(ctypes.c_void_p), r.ctypes.data_as(ctypes.c_void_p))
    im = np.stack([p >> 16 & 255, p >> 8 & 255, p & 255], -1).astype(np.uint8); Image.fromarray(im).save("%s/%02x.png" % (OUT, sc))
    g = np.array([255, 170, 85, 0], np.uint8)[r]; Image.fromarray(g).save("%s/%02x_gb.png" % (OUT, sc))
    c = collections.Counter(); mk = im.copy()
    for ax in (0, 1):
        q, s = (p, r) if ax else (p.T, r.T); mm = m if ax else m.T; e = np.arange(7, q.shape[1] - 1, 8)
        ys, xs = np.nonzero((s[:, e] == s[:, e + 1]) & (q[:, e] != q[:, e + 1]))
        for y, x in zip(ys, xs):
            a, b = int(tile[mm[y >> 3, x]]) - 1, int(tile[mm[y >> 3, x + 1]]) - 1; ca, cb = int(q[y, x * 8 + 7]) & 0xffffff, int(q[y, x * 8 + 8]) & 0xffffff
            c[(int(s[y, x * 8 + 7]), *sorted((ca, cb)))] += 1; k = (sc, int(s[y, x * 8 + 7]), *sorted((ca, cb))); where.setdefault(k, collections.Counter())[tuple(sorted((a, b)))] += 1
    print("scene %02x %4dx%-4d %-6s" % (sc, w * 8, h * 8, sum(c.values())), " ".join("s%d %06x|%06x:%d" % (*k, v) for k, v in c.most_common(6)))
