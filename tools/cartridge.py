#!/usr/bin/env python3
"""The cartridge of the start and ROM screens, 68x76: our own drawing of a Game Boy cartridge, without the maker's names or logos, and a label of our own.
Nothing comes from the game or its box. The cartridge itself is from FF Legend ReComp (tools/cartridges.py, MIT, ours). Written with Claude. MIT.
usage: cartridge.py [OUT.png]      writes host/cartridge.h, and a picture four times as large"""
import sys, os
import numpy as np
W, H = 68, 76; LX, LY, LW, LH = 6, 19, 56, 46
Y, X = np.mgrid[0:H, 0:W]; y, x = np.mgrid[0:LH, 0:LW]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
rgb = lambda s: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in s.split()])
GREY = rgb("4C4C54 74747C 94949C A8A8B0 BCBCC4 D4D4DC")          # edge, shade, recess, body, light, highlight
TINY = {"G": "011 100 101 101 011", "A": "010 101 111 101 101", "R": "110 101 110 101 101", "O": "010 101 101 101 010", "Y": "101 101 010 010 010", "L": "100 100 100 100 111",
        "E": "111 100 110 100 111", "S": "011 100 010 001 110", "Q": "010 101 101 110 011", "U": "101 101 101 101 111", "T": "111 010 010 010 010", "'": "010 010 000 000 000"}
def round_box(X, Y, l, t, w, h, r):
    dx = np.maximum(np.maximum(l + r - X, X - (l + w - 1 - r)), 0); dy = np.maximum(np.maximum(t + r - Y, Y - (t + h - 1 - r)), 0)
    return (X >= l) & (X < l + w) & (Y >= t) & (Y < t + h) & (dx * dx + dy * dy <= r * r + .5 * r)
def body():
    """picture and mask: grey plastic, a corner cut at the top right, grooves, a raised field, the arrow that points into the machine"""
    m = round_box(X, Y, 0, 0, W, H, 3) & ~((X >= W - 5) & (Y < 7)); p = np.zeros((H, W, 3), int); p[:] = GREY[3]
    inner = m.copy()
    for a, s in ((0, 1), (0, -1), (1, 1), (1, -1)): inner &= np.roll(m, s, a)
    inner &= (X > 0) & (X < W - 1) & (Y > 0) & (Y < H - 1)
    p[(X == 1) | (Y == 1)] = GREY[5]; p[(X == W - 2) | (Y == H - 2)] = GREY[1]
    for k in range(3, 16, 3):                                    # grooves to the left and right of the raised field
        g = (Y == k) & (((X >= 3) & (X < 9)) | ((X >= W - 9) & (X < W - 3 - (4 if k < 8 else 0)))); p[g] = GREY[1]; p[np.roll(g, 1, 0)] = GREY[4]
    f = round_box(X, Y, 11, 4, W - 22, 11, 5); p[f] = GREY[2]; p[f & ~np.roll(f, 1, 0)] = GREY[1]; p[f & ~np.roll(f, -1, 0)] = GREY[5]
    f = round_box(X, Y, LX - 2, LY - 2, LW + 4, LH + 4, 3); p[f] = GREY[2]; p[f & ~np.roll(f, 1, 0)] = GREY[1]; p[f & ~np.roll(f, -1, 0)] = GREY[5]
    for k in range(4): p[(Y == 69 + k) & (np.abs(X - W / 2 + .5) < 4.6 - k)] = GREY[1]
    p[m & ~inner] = GREY[0]; return p, m
def ramp(p, where, colours, v, dither=1.0):
    c = rgb(colours); n = len(c); v = np.clip(v, 0, 1) * (n - 1) * np.ones((LH, LW)); i = np.floor(v + (BAYER[y % 4, x % 4] - .5) * dither * .98 + .5).clip(0, n - 1).astype(int); p[where] = c[i][where]
def puffs(p, spots, colours):
    for cx, cy, q in spots: ramp(p, ((x - cx) / 1.7) ** 2 + (y - cy) ** 2 < q * q, colours, 1 - (y - cy + q) / (2 * q), .7)
def paint(p, m, c, edge):
    e = m.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): e |= np.roll(np.roll(m, a, 0), b, 1)
    p[e] = rgb(edge)[0]; p[m] = rgb(c)[0]
def words(p, s, l, t, c, edge):
    m = np.zeros((LH, LW), bool)
    for ch in s:
        for j, line in enumerate(TINY[ch].split()):
            for i, b in enumerate(line):
                if b == "1": m[t + j, l + i] = 1
        l += 3 if ch == "'" else 4
    paint(p, m, c, edge)
# a horned one with spread wings, half of him: B body, W wing, E eye; the other half is its mirror image
HALF = """
...............B
..............BB
.W............BB
.WW..........BBB
.WWW........BBBB
.WWWW.......BBEB
WWWWWW......BBBB
WWWWWWW......BBB
WW.WWWWW....BBBB
W..WWWWWWW.BBBBB
W..WW.WWWWBBBBBB
...W..WWWWBB.BBB
...W..W.WWB..BBB
......W..W...BBB
.........W..BBBB
............BBB.
...........BBB..
...........BB...
..........BBB...
""".split()
def label():
    """night over a burning tower, and he before it"""
    p = np.zeros((LH, LW, 3), int); ramp(p, x >= 0, "180828 301048 582058 983850 E07038", (y - 4) / 40)
    d = np.hypot(x - 28, y - 21); ramp(p, d < 13.5, "E8A048 F8D078 FFF0B8", 1.1 - d / 14, .7)
    for l, w, t in ((3, 7, 24), (45, 9, 18), (38, 6, 30), (11, 6, 31)):          # towers, their windows alight
        q = (x >= l) & (x < l + w) & (y >= t); p[q] = rgb("140818")[0]; p[(x >= l) & (x < l + w) & (y == t - 1) & ((x - l) % 2 == 0)] = rgb("140818")[0]; p[q & ((x - l) % 3 == 1) & ((y - t) % 4 == 2)] = rgb("F8A030")[0]
    ramp(p, y >= 41 + np.sin(x * .9) * 1.5 + np.sin(x * .37) * 1.2, "B02818 E86820 F8C040", (y - 38) / 8)
    for j, line in enumerate(HALF):
        for i, ch in enumerate(line):
            for k in (12 + i, 43 - i):
                if ch != ".": p[13 + j, k] = rgb({"B": "C83020" if (i + j) % 5 else "F07058", "W": "A02818" if (i * 2 + j) % 5 else "E05840", "E": "FFF8D0"}[ch])[0]
    words(p, "GARGOYLE'S", 9, 2, "FFE8B0", "280818"); words(p, "QUEST", 18, 8, "FFB050", "280818"); return p
def cartridge():
    p, m = body(); q = label(); r = round_box(x, y, 0, 0, LW, LH, 2); p[LY:LY + LH, LX:LX + LW][r] = q[r]; return p, m
if __name__ == "__main__":
    p, m = cartridge(); v = p[..., 0] << 16 | p[..., 1] << 8 | p[..., 2]; pal = sorted(set(v[m].tolist())); assert len(pal) < 64
    ix = np.where(m, np.searchsorted(pal, v) + 1, 0).reshape(-1)              # 0: nothing there
    o = ["/* Written by tools/cartridge.py: our own drawing. MIT. */", "#define CART_W %d" % W, "#define CART_H %d" % H, "static const uint32_t CART_PAL[] = {0," + ",".join("0xFF%06Xu" % c for c in pal) + "};", "static const uint8_t CART[CART_W * CART_H] = {"]
    o += [",".join(map(str, ix[k:k + W])) + "," for k in range(0, W * H, W)] + ["};", ""]
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host", "cartridge.h"), "w").write("\n".join(o))
    if len(sys.argv) > 1:
        from PIL import Image
        im = np.zeros((H, W, 3), np.uint8); im[:] = (24, 12, 28); im[m] = p[m]; i = Image.fromarray(im); i.resize((i.width * 6, i.height * 6), 0).save(sys.argv[1])
