/* See color_layer.h. Rules follow Gargoyle's Quest DX (src/bank0.asm, bank8.asm, ink, strip, lava,
 * places, letters, cast; MIT). This native version was built with Claude under supervision. */
#include "color_layer.h"
#include "color_data.h"
#include "ppu.h"
#include "hero_red.h"
#include <string.h>
#include <stdio.h>

int gq_color_on = 1;
int gq_no_sprite_limit = 0;
uint32_t gq_src = 0;

int gq_dx_on = 1;
static const uint8_t *dx;                                  /* the player's DX image */
static uint8_t bank1[384][16];                             /* DX's redrawn tiles for the present tile set */
static int bank1_set = -1, busy;
void gq_order_reset(void);
#define B8(a)  (0x20000 + (a) - 0x4000)                    /* places in that image: ROM banks 8, 9, 11 */
#define B11(a) (0x2C000 + (a) - 0x4000)
#define LETTERS 16                                         /* class: READY, GAME OVER */
void gq_dx_set(const uint8_t *image) { dx = image; bank1_set = -1; }
int gq_dx_active(void) { return dx && gq_dx_on && gq_color_on; }

#define FONT 0x80000000u
static struct {
    uint32_t wram[0x2000];    /* ROM offset + 1 each work RAM byte was copied from */
    uint32_t tile[384];       /* ROM address + 1 of each tile in video memory; FONT = letters */
    int32_t  scene;           /* number of the tile set, as in DX: +$60 for the second halves */
    int32_t  cast;            /* a list of the ending's scenes set the scene */
} S;

static uint8_t bgc[384], obc[384];
static int dirty = 1;
static int cam_x, cam_y;
static const GQPlace *place;

void gq_color_reset(void) { memset(&S, 0, sizeof S); gq_src = 0; dirty = 1; busy = 0; gq_order_reset(); }
size_t gq_color_state_size(void) { return sizeof S; }
void gq_color_state_get(void *o) { memcpy(o, &S, sizeof S); }
void gq_color_state_set(const void *i) { memcpy(&S, i, sizeof S); gq_src = 0; dirty = 1; bank1_set = -1; gq_order_reset(); }
void gq_color_refresh(void) { dirty = 1; bank1_set = -1; }
int gq_scene_now(void) { return S.scene; }
uint32_t gq_tile_from(int slot) { return S.tile[slot]; }

void gq_note_read(GBContext *ctx, uint16_t a) {
    if (a >= 0xC760 && a < 0xC770) gq_src = 0;         /* moving fire, lava, grass: the next picture of a tile keeps its palette */
    else if (a < 0x4000) gq_src = a + 1u;
    else if (a < 0x8000) gq_src = (uint32_t)ctx->rom_bank * 0x4000u + a - 0x4000u + 1u;
    else if (a >= 0xC000 && a < 0xE000) gq_src = S.wram[a - 0xC000];
    else gq_src = 0;
}

void gq_note_write(GBContext *ctx, uint16_t a) {
    (void)ctx;
    if (a >= 0xC000 && a < 0xE000) { S.wram[a - 0xC000] = gq_src; return; }
    if (a < 0x8000 || a >= 0x9800 || !gq_src) return;
    uint32_t rom = gq_src - 1, off = a & 15; int slot = (a - 0x8000) >> 4; uint32_t v;
    if (rom >= 0x14000 && rom < 0x14200) { if (slot < 0xC0 || slot > 0xFF) return; v = FONT; }  /* letters: one bit a dot in the ROM */
    else if (rom >= off && ((rom - off) & 15) == 0) v = rom - off + 1;
    else return;
    if (S.tile[slot] != v) { S.tile[slot] = v; dirty = 1; }
}

void gq_on_scene_load(GBContext *ctx) {
    int s = gb_read8(ctx, 0xDF00);
    if ((ctx->hl & 0xFF) == 0xA5) s += 0x60;
    s &= 0xFF;
    if (s != S.scene || S.cast) { S.scene = s; S.cast = 0; dirty = 1; }
}

static int in(uint32_t a, uint32_t lo, uint32_t n) { return a >= lo && a < lo + n; }

/* a list of tiles: address (high, low), 16 bytes; 0 ends */
static void take(const uint8_t *q, const uint8_t *end) {
    while (q + 18 <= end && *q) {
        int slot = ((q[0] << 8 | q[1]) - 0x8000) >> 4;
        if (slot >= 0 && slot < 384) memcpy(bank1[slot], q + 2, 16);
        q += 18;
    }
}
static void redrawn(int set) {
    if (!dx || set == bank1_set) return;
    if (bank1_set < 0) { memset(bank1, 0, sizeof bank1); take(dx + 0x24000, dx + 0x28000); }     /* tiles of earlier sets stay, as in DX */
    const uint8_t *t = dx + B8(0x7A50) + 2 * set; int a = t[0] | t[1] << 8;
    if (a >= 0x4000 && a < 0x8000) take(dx + B8(a), dx + 0x24000);
    bank1_set = set;
}

static int hero_tile(uint32_t n) { for (int i = 0; i < (int)(sizeof HERO_RED / sizeof *HERO_RED); i++) if (HERO_RED[i].tile == n) return 1; return 0; }
static void classes(void) {
    int set = GQ_SCENE_SET[S.scene & 0xFF], sc = S.scene;
    for (int s = 0; s < 384; s++) {
        uint32_t t = S.tile[s]; int b = 0, o = 0;
        if (t == FONT) { b = 0; o = 7; }
        else if (t) {
            uint32_t a = t - 1;
            if (a >= 0x18000 && a < 0x20000) { 
                int i = (a - 0x18000) >> 4, c = GQ_CLASS[i]; b = c & 7; o = c >> 4;
                if (dx && gq_dx_on) { c = dx[B8(0x5800) + i]; b = c & 15; o = c >> 4; }     /* 8: redrawn */
                if (o == 8 && in(a, 0x1cc00, 0x90)) o = LETTERS;
            }
            else if (a >= 0x14200 && a < 0x14400) { int i = (a - 0x14000) >> 4; if (i >= 0x20 && i < 0x27) b = o = 2; else { b = 5; o = 4; } }
            else b = o = 2;
            /* what one tile set needs beyond the common table */
            if (set == GQ_SET_CITY) {
                if ((b & 7) == 5 && !in(a, 0x1ef40, 0x40)) b = 0;
                if (gq_dx_active() && in(a, 0x1d000, 0x20)) b = 8;
                if (in(a, 0x1ea80, 0x40) || in(a, 0x1eb00, 0x40)) b = 5;
                if (in(a, 0x1d020, 0x20)) b = 0;
            } else if (set == GQ_SET_TOWER) { if (sc < 2 && in(a, 0x1ed40, 0x40)) b = 4; }
            else if (set == GQ_SET_ROAD) { if (in(a, 0x1ea80, 0x40) && s >= 256) b = 3; if (gq_dx_active() && in(a, 0x1d000, 0x20)) b = 14; }
            else if (set == GQ_SET_CAVE) { if (in(a, 0x1a6c0, 0x40)) b = 6; }
            else if (set == GQ_SET_TOWN || set == GQ_SET_ROOM || set == GQ_SET_DEN) { if (sc < 0x37 && in(a, 0x198c0, 0x40)) b = 4; }
        }
        if ((o == 9 || o == 15) && t > 0x1C000 && t <= 0x1C900 && hero_tile(0x40 + (t - 1 - 0x1C000) / 16)) o = 1;      /* Firebrand is all red (user, 2026-12-30): color/hero_red.h instead of DX's blue wings; the urn's tiles lie among his and keep DX's drawing */
        bgc[s] = (uint8_t)b; obc[s] = (uint8_t)o;
    }
    if (S.cast && sc == 0) bgc[0xD0] = bgc[0xD1] = 0;               /* D and E of FIREBRAND in the ending */
    if (obc[0x40] == LETTERS) obc[0xC8] = LETTERS;                              /* the blank between READY's blinks */
    else if (obc[0xC8] == LETTERS) obc[0xC8] = (sc >= 0x24 && sc < 0x60) ? 7 : 0;
    if (sc == 0x25) obc[0x9F] = 7;
    redrawn(set);
    dirty = 0;
}

/* Firebrand's own drawing without the light line round him. A tile used in several poses has other dots in some: another tile of the pose, on the screen too, tells which */
static const uint8_t *hero(const GBContext *ctx, int slot) {
    for (int i = 0; i < (int)(sizeof HERO_RED / sizeof *HERO_RED); i++) if (HERO_RED[i].tile == slot) {
        if (!HERO_RED[i].with) return HERO_RED[i].x;
        for (int k = 0; k < 160; k += 4) if (ctx->oam[k] && ctx->oam[k] < 160 && ctx->oam[k + 2] == HERO_RED[i].with) return HERO_RED[i].x;
    }
    return NULL;
}
void gq_tile_row(GBContext *ctx, int slot, int obj, int row, uint8_t *lo, uint8_t *hi) {
    if (!gq_dx_active()) return;
    if (obj && slot >= 0x40 && S.tile[slot] == 0x1C001u + 16u * (uint32_t)(slot - 0x40)) { const uint8_t *x = hero(ctx, slot); if (x) { *lo ^= x[row * 2]; *hi ^= x[row * 2 + 1]; return; } }
    int c = obj ? obc[slot] : bgc[slot]; uint32_t a = S.tile[slot] - 1;
    if (c & 8) {
        const uint8_t *t = bank1[slot] + row * 2;
        int fire = S.scene == 5 ? 0x178 : S.scene == 0 || S.scene == 0x60 ? 0x168 : 1000;
        if (!obj && slot >= fire && slot < fire + 4) t = dx + B8(0x7F00) + ((ctx->wram[0x26A] - 1 - (slot - fire)) >> 3 & 3) * 64 + (slot - fire) * 16 + row * 2;
        *lo = t[0]; *hi = t[1]; return;
    }
    if (slot >= 256 || a < 0x18000 || a >= 0x20000) return;
    int i = (a - 0x18000) >> 4, m = dx[B11(0x5800) + i];    /* the light line round the characters */
    if (!m) return;
    if (m >= 0x7C && m < 0x80) { const uint8_t *t = dx + B11(0x4DC0) + (m - 0x7C) * 16 + row * 2; *lo = t[0]; *hi = t[1]; return; }
    const uint8_t *base = dx + B11(0x57F0) + (i >> 8) * 2; int at = (base[0] | base[1] << 8) + ((m & 127) - 1) * 8 + row;
    if (at < 0x4000 || at >= 0x8000) return;
    *lo &= dx[B11(at)]; if (!(m & 128)) *hi &= dx[B11(at)];
}

/* world map: a tuft of grass in the sand of two places is sand in DX (there the map itself is changed, tools/build.py); here only the picture */
int gq_sand(int tile, int x, int y) {
    int col = (cam_x + x) >> 4 & 127, row = (cam_y + y) >> 4 & 127;
    return gq_dx_active() && GQ_SCENE_SET[S.scene & 0xFF] == GQ_SET_WORLD && ((row == 39 && col == 55) || (row == 47 && col == 49)) ? tile + 0x50 : tile;
}

/* Slopes: their empty half shows the wall behind them going on, not a triangle of its own (user, 2026-12-30).
 * Takes the place of a cell in the tile map and a dot in its block of 16; returns the place the dot is to be taken from: the same dot of the block beside or above. */
int gq_behind(GBContext *ctx, int map, int col, int row, int x, int y) {
    static const uint8_t RISE[16] = {16,16,14,11,9,8,8,7,6,4,3,3,2,1,0,0}, FALL[16] = {0,0,3,5,6,7,8,8,10,12,13,14,14,15,16,16}, RAMP[16] = {11,10,10,9,9,8,7,6,5,4,3,2,1,0,0,0};
    int at = map + row * 32 + col, lcdc = ((GBPPU *)ctx->ppu)->lcdc; const uint8_t *v = ctx->vram;
#define SLOT(t) ((t) >= 128 || lcdc & 0x10 ? (t) : 256 + (t))
    uint32_t a = (S.tile[SLOT(v[at])] - 1) & ~0x3Fu; int fall = a == 0x1EBC0;
    if (!gq_dx_active() || (a != 0x1EA40 && !fall && a != 0x19500)) return at;
    if (fall ? x < FALL[y] : x >= (a == 0x19500 ? RAMP : RISE)[y]) return at;
    for (int k = 0; k < 2; k++) {              /* beside, on the empty side, or above: only a far wall goes on, not a bridge, a plant or rock */
        int n = k ? map + ((row - 2) & 31) * 32 + col : map + row * 32 + ((col + (fall ? 2 : -2)) & 31), s = SLOT(v[n]);
        if (bgc[s] == (a == 0x19500 ? 1 : 5)) return n;
    }
#undef SLOT
    return at;
}

/* an eight by eight tile has three colours: where arm and folded wing share one, DX puts the wing in a second sprite */
int gq_wing_behind(GBContext *ctx, int slot) { (void)ctx; return gq_dx_active() && obc[slot] == 9 ? dx[B11(0x4F00) + slot] : 0; }
void gq_wing_row(int t, int row, uint8_t *lo, uint8_t *hi) { *lo = bank1[t][row * 2]; *hi = bank1[t][row * 2 + 1]; }

/* DX's redrawn figure wants one order of drawing. The game turns the order of its things round every four pictures, so that sprites lost
 * on a full line take turns. Here the game keeps its list; only the drawing takes the entries thing by thing, in the order of their numbers.
 * 2:69C4 begins the list, 2:6A1F adds the thing $C692 at $C7CB, 2:6A0A ends it; it is shown from the next copy to the sprite memory on. */
static uint8_t order_next[40], order_now[40], list_tile[40]; static int turned_next, turned_now;
static struct { uint8_t thing, at; } added[24]; static int adds = -1;
void gq_order_reset(void) { turned_next = turned_now = 0; adds = -1; }
void gq_order_at(GBContext *ctx) {
    const uint8_t *w = ctx->wram;
    if (ctx->pc == 0x69C4) { adds = 0; return; }
    if (adds < 0) return;
    if (ctx->pc == 0x6A1F) { if (adds < 24) { added[adds].thing = w[0x692]; added[adds++].at = w[0x7CB]; } return; }
    if (ctx->pc != 0x6A0A) return;
    if ((w[0x26A] & 3) == 3) {
        int most = 0; int8_t n[176] = {0};
        for (int i = 0; i < 40; i++) { int y = w[i * 4]; if (y > 0 && y < 160) for (int k = y; k < y + 8; k++) if (++n[k] > most) most = n[k]; }
        busy = w[0x7CB] >= 0xA0 || (most > 10 && !gq_no_sprite_limit);
    }
    int out = adds ? added[0].at / 4 : 40, end = w[0x7CB] / 4; if (end > 40) end = 40;
    for (int i = 0; i < 40; i++) order_next[i] = (uint8_t)i;
    for (int t = 0; t < 24; t++) for (int i = 0; i < adds; i++) if (added[i].thing == t)
        for (int e = added[i].at / 4, z = i + 1 < adds ? added[i + 1].at / 4 : end; e < z && e < 40 && out < 40; e++) order_next[out++] = (uint8_t)e;
    for (int i = 0; i < 40; i++) list_tile[i] = w[i * 4 + 2];
    turned_next = !busy; adds = -1;
}
void gq_on_dma(GBContext *ctx) {
    int same = turned_next;                                         /* pictures without this list (title, panels) keep the game's order */
    for (int i = 0; i < 40 && same; i++) same = ctx->wram[i * 4 + 2] == list_tile[i];
    memcpy(order_now, order_next, sizeof order_now); turned_now = same;
}
const uint8_t *gq_draw_order(void) { return turned_now && gq_dx_active() ? order_now : NULL; }

static const uint8_t CAST[][2] = {{0x14,0x24},{0x2f,0},{0x2d,2},{0x2c,3},{0x2b,4},{0x2a,0x21},{0x31,0},{0x32,0},{0x30,0x24}};

void gq_line_begin(GBContext *ctx, uint8_t scx, uint8_t scy) {
    const uint8_t *w = ctx->wram;
    int list = w[0x7AF] & 0x7F;      /* $c7af: the ending loads its scenes by a list of graphics */
    if (list) for (unsigned i = 0; i < sizeof CAST / sizeof *CAST; i++)
        if (CAST[i][0] == list && (S.scene != CAST[i][1] || !S.cast)) { S.scene = CAST[i][1]; S.cast = 1; dirty = 1; }
    if (dirty) classes();
    int x = w[0x364] | w[0x365] << 8, y = w[0x362] | w[0x363] << 8;
    cam_x = x + (int8_t)(scx - (x & 255)); cam_y = y + (int8_t)(scy - (y & 255));
    place = NULL;
    for (unsigned i = 0; i < sizeof GQ_PLACES / sizeof *GQ_PLACES; i++)
        if (S.scene >= GQ_PLACES[i].lo && S.scene <= GQ_PLACES[i].hi) { place = &GQ_PLACES[i]; break; }
}

/* the game fades by its palette registers; in colour the picture goes to white in the same steps */
/* every colour goes through here: rounded to the Game Boy Color's 32 steps as DX does it (tools/build.py), so that both look the same */
static uint32_t lighter(uint32_t c, int step) {
    static const int K[4] = {0, 40, 72, 100}; uint32_t r = 0xFF;
    for (int b = 16; b >= 0; b -= 8) { int v = c >> b & 255, q = ((v * 100 + (255 - v) * K[step]) * 31 * 2 + 25500) / 51000; r = r << 8 | (uint32_t)(q << 3 | q >> 2); }
    return r;
}
static int fade(uint8_t p) { return p == 0x18 || p == 0x08 ? 1 : p == 0x04 ? 2 : p == 0x00 ? 3 : 0; }

uint32_t gq_color_bg(GBContext *ctx, int slot, uint8_t raw, uint8_t bgp, int window, int x, int y) {
    (void)ctx;
    int set = GQ_SCENE_SET[S.scene & 0xFF], cls = bgc[slot] & 7, step;
    if (bgp == 0x93 && (S.scene == 0 || S.scene == 0x22) && !ctx->wram[0x57F]) bgp = 0x6C;    /* the lightning in the ending is over */
    step = fade(bgp);
    if (window && slot >= 256) cls = 0;                             /* blank spaces of the window */
    int shade = (step ? 0x6C : bgp) >> (raw * 2) & 3;
    const uint32_t *p = GQ_BG_SETS[set][cls];
    if (bgp == 0x93 && set == GQ_SET_TITLE) p = GQ_FLASH[cls];
    if (cls == 3 && (S.scene == 0x0F || S.scene == 0x10)) p = GQ_LAVA;
    if (cls == 1 && shade == 0 && (S.scene == 8 || S.scene == 9)) return lighter(GQ_BG_SETS[set][0][0], step);      /* over the sinking sand: as the cave around it, in a fade too */
    if (cls == (S.scene == 0x36 ? 3 : 5) && place && !window) {
        int col = (cam_x + x) >> 4 & 255, row = (cam_y + y) >> 4 & 255;
        for (int i = place->first; i < place->first + place->count; i++)
            if (GQ_BLOCKS[i][0] == row && ((col - GQ_BLOCKS[i][1]) & place->mask) < GQ_BLOCKS[i][2]) { p = place->col; break; }
    }
    return lighter(p[shade], step);
}

uint32_t gq_color_obj(GBContext *ctx, int slot, uint8_t raw, uint8_t obp0, uint8_t obp1, int number) {
    int cls = obc[slot];
    if (number < 2 && ctx->oam[6] == 0xC9 && slot >= 0xC8) return lighter(slot == 0xC9 ? GQ_OBJ[1][1] : GQ_OBJ[1][0], fade(obp0));   /* the moving end of the wing bar */
    if (cls == LETTERS) raw = raw == 2 ? 2 : 4 - raw;               /* READY, GAME OVER: white on black */
    cls &= 7;
    uint8_t obp = cls == 6 ? obp1 : obp0; int step = fade(obp);
    int shade = 4 - raw;                                            /* 1 black, 2 dark, 3 light */
    if (cls == 6 && in(S.tile[slot] - 1, 0x1D000, 0x20))      /* a stone that falls out of a bridge keeps the greys it had in the bridge (DX: src/stones.asm) */
        return lighter(raw == 1 ? 0x000000 : raw == 2 ? 0x666666 : 0xADADAD, step);
    if (cls == 6 && (obp == 0xBC || obp == 0xFC)) shade = obp >> (raw * 2) & 3;
    if (shade == 0) return 0xFFFFFFFFu;
    if (cls == 7 && !(S.scene >= 0x24 && S.scene < 0x60)) return gq_wing_color(raw, obp0);
    return lighter((cls == 7 ? GQ_INK : GQ_OBJ[cls])[3 - shade], step);
}
uint32_t gq_wing_color(uint8_t raw, uint8_t obp0) {
    uint32_t c = GQ_OBJ[7][raw - 1];
    if (raw == 3 && (S.scene == 0 || S.scene == 0x22)) c = 0x5a739c;     /* before the grey bricks of the burning city: a little lighter */
    return lighter(c, fade(obp0));
}
/* for tests: class of each tile as sprite (256) and background (384), and where it came from */
void gq_color_dump(FILE *f) {
    if (dirty) classes();
    for (int i = 0; i < 384; i++) fprintf(f, "%d %d %x\n", obc[i] == LETTERS ? 8 : obc[i], bgc[i], (unsigned)S.tile[i]);
}
