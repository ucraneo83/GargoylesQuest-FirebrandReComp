/* See touch.h. Our own code, built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
#include "touch.h"
#include "core.h"
#include "font.h"
#include <string.h>
#include <math.h>
#include <stdlib.h>
typedef struct { int x, y, r, l; } Spot;      /* l: SELECT, START and MENU are longer than round, by this much to each side */
static Spot cross_, spot[6];                    /* A, B, Select, Start, menu, fast */
enum { S_A, S_B, S_SELECT, S_START, S_MENU, S_FAST, SPOTS };
static struct { SDL_FingerID id; int on, x, y; } f[10];

void touch_layout(int w, int h, int size, SDL_Rect *area, int menu) {
    int u = w < h ? w : h, k = u * size / 100, edge = u / 40; if (menu && w >= h && k > w * 48 / 100) k = w * 48 / 100;
    if (w >= h) {               /* lying: the picture in the middle, the buttons beside it, over it where there is no room */
        int side = (w - h * 10 / 9) / 2, cx = side / 2, R = k * 21 / 100, c = k * 21 / 100;
        area->x = 0; area->y = 0; area->w = w; area->h = h;
        cross_.r = R; cross_.x = cx > R + edge ? cx : R + edge; cross_.y = h / 2;
        int bx = w - (cx > c + edge ? cx : c + edge);
        spot[S_A] = (Spot){bx + k * 10 / 100, h * 52 / 100, k * 10 / 100}; spot[S_B] = (Spot){bx - k * 10 / 100, h * 66 / 100, k * 10 / 100};
        spot[S_SELECT] = (Spot){cross_.x, h - k * 9 / 100, k * 6 / 100, k * 7 / 100}; spot[S_START] = (Spot){bx, h - k * 9 / 100, k * 6 / 100, k * 7 / 100};
        spot[S_MENU] = (Spot){k * 14 / 100 + edge, k * 9 / 100, k * 6 / 100, k * 7 / 100}; spot[S_FAST] = (Spot){w - k * 9 / 100 - edge, k * 9 / 100, k * 6 / 100};      /* MENU at the top left in all our games (user, 2026-12-30) */
    } else {                    /* standing: the picture above, the buttons below */
        int ph = w * 9 / 10, least = w * 70 / 100; if (ph > h - least) ph = h - least;      /* a nearly square tablet: a smaller picture, so that the buttons stay large enough */
        int top = h > ph * 2 ? h / 20 : 0, below = top + ph, room = h - below;
        area->x = 0; area->y = top; area->w = w; area->h = ph;
        if (k > room * 9 / 10) k = room * 9 / 10;
        if (k > w * 116 / 100) k = w * 116 / 100;      /* larger, and B would touch the cross */
        int y = below + room * 52 / 100;
        cross_ = (Spot){w * 27 / 100, y, k * 21 / 100}; spot[S_A] = (Spot){w * 84 / 100, y - k * 7 / 100, k * 10 / 100}; spot[S_B] = (Spot){w * 63 / 100, y + k * 7 / 100, k * 10 / 100};
        spot[S_SELECT] = (Spot){w * 32 / 100, h - k * 10 / 100, k * 6 / 100, k * 7 / 100}; spot[S_START] = (Spot){w * 68 / 100, h - k * 10 / 100, k * 6 / 100, k * 7 / 100};
        spot[S_MENU] = (Spot){k * 14 / 100 + edge, below + k * 9 / 100, k * 6 / 100, k * 7 / 100}; spot[S_FAST] = (Spot){w - k * 9 / 100 - edge, below + k * 9 / 100, k * 6 / 100};
    }
}
int touch_panel(int w, int h, int buttons, SDL_Rect *p) {
    int x0 = 0, x1 = w, y1 = h, edge = (w < h ? w : h) / 40;
    if (buttons && w >= h) { x0 = cross_.x + cross_.r + edge; x1 = spot[S_B].x - spot[S_B].r - edge; }
    else if (buttons) y1 = spot[S_MENU].y - spot[S_MENU].r - edge / 2;
    double s = (double)(x1 - x0) / 320, t = (double)y1 / 200; if (t < s) s = t;
    if (s >= 1 && floor(s) >= s * .8) s = floor(s);        /* whole dots where little is lost by it */
    int mh = (int)(y1 / s); if (mh > 340) mh = 340; if (mh < 200) mh = 200;
    p->w = (int)(320 * s); p->h = (int)(mh * s); p->x = x0 + (x1 - x0 - p->w) / 2; p->y = (y1 - p->h) / 2; return mh;
}
static double away(Spot s, int x, int y) { int d = abs(x - s.x) - s.l; return hypot(d > 0 ? d : 0, y - s.y) / (s.r ? s.r : 1); }
static int spot_at(int x, int y) {              /* the nearest button within one and a half times its size; -1 none */
    int b = -1; double d = 1.5;
    for (int i = 0; i < SPOTS; i++) if (away(spot[i], x, y) < d) { d = away(spot[i], x, y); b = i; }
    return b;
}
int touch_what(int x, int y) { int s = spot_at(x, y); return s == S_A ? 1 : s == S_B ? 2 : s == S_MENU ? 3 : 0; }
int touch_finger(SDL_FingerID id, int what, int x, int y) {
    int i = 0; while (i < 10 && !(f[i].on && f[i].id == id)) i++;
    if (what == 0) { if (i < 10) f[i].on = 0; return 0; }
    if (i == 10) { if (what == 2) return 0; for (i = 0; i < 10 && f[i].on; i++) {} if (i == 10) return 0; }
    f[i].on = 1; f[i].id = id; f[i].x = x; f[i].y = y;
    return what == 1 && spot_at(x, y) == S_MENU;
}
void touch_clear(void) { memset(f, 0, sizeof f); }
unsigned touch_held(int *fast) {
    static const int bit[SPOTS] = {B_A, B_B, B_SELECT, B_START, -1, -1}; unsigned h = 0; *fast = 0;
    for (int i = 0; i < 10; i++) if (f[i].on) {
        int s = spot_at(f[i].x, f[i].y); double d = away(cross_, f[i].x, f[i].y);
        if (s == S_FAST) *fast = 1; else if (s >= 0 && bit[s] >= 0) h |= 1u << bit[s];
        else if (s < 0 && d > .18 && d < 1.6) {         /* eight directions, the straight ones wider than the slanting ones */
            double dx = f[i].x - cross_.x, dy = f[i].y - cross_.y, n = hypot(dx, dy);
            if (fabs(dx) > n * .45) h |= 1u << (dx > 0 ? B_RIGHT : B_LEFT);
            if (fabs(dy) > n * .45) h |= 1u << (dy > 0 ? B_DOWN : B_UP);
        }
    }
    return h;
}
static void disc(SDL_Renderer *r, SDL_Texture *t, Spot s, uint32_t c, int alpha) {
    SDL_Rect q = {s.x - s.r, s.y - s.r, s.r * 2, s.r * 2};
    SDL_SetTextureColorMod(t, c >> 16 & 255, c >> 8 & 255, c & 255); SDL_SetTextureAlphaMod(t, (Uint8)alpha);
    if (!s.l) { SDL_RenderCopy(r, t, NULL, &q); return; }
    SDL_Rect a = {0, 0, 64, 128}, m = {63, 0, 2, 128}, b = {64, 0, 64, 128}, qa = {s.x - s.l - s.r, q.y, s.r, q.h}, qm = {s.x - s.l, q.y, s.l * 2, q.h}, qb = {s.x + s.l, q.y, s.r, q.h};      /* two halves of the disc and the middle drawn long */
    SDL_RenderCopy(r, t, &a, &qa); SDL_RenderCopy(r, t, &m, &qm); SDL_RenderCopy(r, t, &b, &qb);
}
static void letters(SDL_Renderer *r, Spot s, const char *t, int alpha) {
    int n = (int)strlen(t), z = s.l ? (s.r + s.l) * 2 / (6 * 6 + 6) : s.r * 2 / (n * 6 + 3); if (z < 1) z = 1;      /* SELECT, START and MENU in letters of one size */
    int x = s.x - (n * 6 - 1) * z / 2, y = s.y - 7 * z / 2; SDL_SetRenderDrawColor(r, 255, 255, 255, (Uint8)alpha);
    for (; *t; t++, x += 6 * z) for (int i = 0; i < 5; i++) for (int j = 0; j < 7; j++) if (FONT5[*t - 32][i] >> j & 1) { SDL_Rect q = {x + i * z, y + j * z, z, z}; SDL_RenderFillRect(r, &q); }
}
static SDL_Texture *t; static SDL_Renderer *made;
void touch_reset(void) { if (t) SDL_DestroyTexture(t); t = NULL; }
void touch_draw(SDL_Renderer *r, int opacity, int menu) {
    if (made != r || !t) {
        static uint32_t p[128 * 128]; made = r;
        for (int y = 0; y < 128; y++) for (int x = 0; x < 128; x++) { double d = hypot(x - 63.5, y - 63.5), a = d < 62 ? 1 : d < 64 ? (64 - d) / 2 : 0, rim = d > 56 ? 1 : .55; p[y * 128 + x] = (uint32_t)(a * rim * 255) << 24 | 0xFFFFFF; }
        t = SDL_CreateTexture(r, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STATIC, 128, 128); if (!t) return;
        SDL_UpdateTexture(t, NULL, p, 128 * 4);
        SDL_SetTextureBlendMode(t, SDL_BLENDMODE_BLEND); SDL_SetTextureScaleMode(t, SDL_ScaleModeLinear);
    }
    int fast, a = opacity * 255 / 100; unsigned h = touch_held(&fast); SDL_SetRenderDrawBlendMode(r, SDL_BLENDMODE_BLEND);
    static const char *name[SPOTS] = {"A", "B", "SELECT", "START", "MENU", ">>"}; static const int bit[SPOTS] = {B_A, B_B, B_SELECT, B_START, -1, -1};
    disc(r, t, cross_, 0x605860, a);
    static const int way[4][3] = {{0, -1, B_UP}, {0, 1, B_DOWN}, {-1, 0, B_LEFT}, {1, 0, B_RIGHT}};
    for (int i = 0; i < 4; i++) {               /* four arms with a small arrow made of lines */
        int on = h >> way[i][2] & 1, z = cross_.r * 24 / 100; SDL_SetRenderDrawColor(r, 255, 255, 255, (Uint8)(on ? 255 : a));
        for (int k = 0; k < z; k++) {
            int d = cross_.r * 80 / 100 - k; SDL_Rect q;
            if (way[i][0]) { q.w = 1; q.h = 2 * k + 1; q.x = cross_.x + way[i][0] * d; q.y = cross_.y - k; } else { q.h = 1; q.w = 2 * k + 1; q.y = cross_.y + way[i][1] * d; q.x = cross_.x - k; }
            SDL_RenderFillRect(r, &q);
        }
    }
    for (int i = 0; i < SPOTS; i++) {
        if (menu && i != S_A && i != S_B && i != S_MENU) continue;
        int on = i == S_FAST ? fast : bit[i] >= 0 && h >> bit[i] & 1;
        disc(r, t, spot[i], i < 2 ? 0xB03028 : 0x605860, on ? 255 : a); letters(r, spot[i], name[i], on ? 255 : a + (255 - a) / 2);
    }
}
