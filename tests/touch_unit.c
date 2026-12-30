/* The buttons on the screen, for a phone held either way: all on the screen, none over another, upright none over the picture, not too small.
   gcc -O1 -Ihost -Iruntime -Icolor $(sdl2-config --cflags) tests/touch_unit.c -o /tmp/touch_unit $(sdl2-config --libs) -lm && /tmp/touch_unit      (from the project's folder; a second)
   After the one of FF Legend ReComp (MIT, ours). Our own code, built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
#include "../host/touch.c"
#include <stdio.h>
static int bad, shown;
static void no(int w, int h, int z, const char *what, int i, int j) { bad++; if (shown++ < 25) printf("BAD  %dx%d size %d: %s %d %d\n", w, h, z, what, i, j); }
static void one(int w, int h, int z) {

    SDL_Rect a; touch_layout(w, h, z, &a); Spot s[7]; memcpy(s, spot, sizeof spot); s[6] = cross_; int u = w < h ? w : h;
    if (a.x < 0 || a.y < 0 || a.x + a.w > w || a.y + a.h > h) no(w, h, z, "picture off the screen", 0, 0);
    for (int i = 0; i < 7; i++) {
        if (s[i].x - s[i].r - s[i].l < 0 || s[i].y - s[i].r < 0 || s[i].x + s[i].r + s[i].l > w || s[i].y + s[i].r > h) no(w, h, z, "off the screen: button", i, 0);
        if (s[i].r * 2 < u * 5 / 100) no(w, h, z, "too small: button, size", i, s[i].r * 2);
        if (h > w && s[i].y - s[i].r < a.y + a.h) no(w, h, z, "over the picture: button", i, 0);
        for (int j = 0; j < i; j++) if (hypot(fmax(abs(s[i].x - s[j].x) - s[i].l - s[j].l, 0), s[i].y - s[j].y) < s[i].r + s[j].r) no(w, h, z, "over each other: buttons", j, i);
        if (i == S_SELECT && (s[i].r != s[S_START].r || s[i].l != s[S_START].l || s[i].y != s[S_START].y)) no(w, h, z, "SELECT and START not alike", 0, 0);
        int at = spot_at(s[i].x, s[i].y); if (i < 6 && at != i) no(w, h, z, "a finger on its middle presses another: button", i, at);
    }
}
int main(void) {
    int k = 0, was = 0;
    for (int z = 70; z <= 130; z += 10) {                       /* every size the settings offer */
        for (int u = 480; u <= 1600; u += 40) for (int r = 125; r <= 240; r += 5) { one(u, u * r / 100, z); one(u * r / 100, u, z); k += 2; }
        printf("size %d%%: %d faults\n", z, bad - was); was = bad;
    }
    printf("%d screens, %d faults: %s\n", k, bad, bad ? "NOT RIGHT" : "all right"); return bad != 0;
}
