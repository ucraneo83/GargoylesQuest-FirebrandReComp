/* Reduced flashing. The picture is watched in 90 squares of 16x16 dots. When a quarter of them gets
 * clearly lighter, a quarter clearly darker and a quarter lighter again (or the other way round), each soon
 * after the other, it flickers; a scene that goes to white and comes back from it turns only once.
 * From then on each dot may move only 2 of 255 a picture, until 45 pictures went by without a jump;
 * then it catches up at 12 a picture. Ordinary cuts, fades and scrolling pass unchanged.
 * It lowers flashing; it is no medical promise. Our own code, built with Claude. */
#include "flash.h"
#include <string.h>
#include <stdlib.h>
#define W 160
#define H 144
#define BX 10
#define BY 9
static uint32_t shown[W * H];
static int block[BX * BY], have, last_dir, since, turns, hold, catching;
void flash_reset(void) { have = 0; last_dir = 0; since = 1000; turns = 0; hold = 0; catching = 0; }
static uint32_t step(uint32_t a, uint32_t b, int m) {
    uint32_t r = 0xFF000000u;
    for (int s = 0; s < 24; s += 8) {
        int x = a >> s & 255, y = b >> s & 255, d = y - x;
        if (d > m) d = m;
        if (d < -m) d = -m;
        r |= (uint32_t)(x + d) << s;
    }
    return r;
}
int flash_apply(const uint32_t *cur, uint32_t *out, int on) {
    int now[BX * BY] = {0}, up = 0, down = 0;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        uint32_t c = cur[y * W + x];
        now[y / 16 * BX + x / 16] += ((c >> 16 & 255) * 54 + (c >> 8 & 255) * 183 + (c & 255) * 19) >> 8;
    }
    if (have) for (int i = 0; i < BX * BY; i++) {
        int d = now[i] - block[i];
        if (d > 25 * 256) up++;
        if (d < -25 * 256) down++;
    }
    memcpy(block, now, sizeof block);
    int dir = up * 4 >= BX * BY && up > down ? 1 : down * 4 >= BX * BY ? -1 : 0;
    since++;
    if (dir) {
        if (since > 24) turns = 0;
        if (last_dir && dir != last_dir && since <= 24 && ++turns >= 2) { hold = 45; catching = 0; }
        else if (hold) hold = 45;
        last_dir = dir; since = 0;
    }
    if (!have || !on || (!hold && !catching)) { memcpy(shown, cur, sizeof shown); have = 1; memcpy(out, cur, sizeof shown); return 0; }
    int m = hold ? 2 : 12, same = 1;
    for (int i = 0; i < W * H; i++) { shown[i] = step(shown[i], cur[i], m); same &= shown[i] == (cur[i] | 0xFF000000u); }
    if (hold) { if (--hold == 0) catching = 1; } else if (same) catching = 0;
    memcpy(out, shown, sizeof shown);
    return 1;
}
