/* Gargoyle's Quest, native: window, sound, controllers, menu.
 * Our own code, built with Claude, from Anthropic, under the maintainer's supervision. MIT.
 * The layout of the menu follows the Quintet ReComps' settings menu (no code of it is used). */
#include <SDL.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <time.h>
#include <dirent.h>
#include <sys/stat.h>
#ifdef _WIN32
#include <windows.h>
#endif
#include "core.h"
#include "color_layer.h"
#include "font.h"
#include "touch.h"
#include "cartridge.h"
#ifdef __ANDROID__
#include <jni.h>
#define ANDROID_APP 1
#else
#define ANDROID_APP 0
#endif

#define GAME "Gargoyle's Quest"
#ifndef GQ_VERSION
#define GQ_VERSION "dev"
#endif
#define CLOCK 4194304.0
#define COUNT(a) ((int)(sizeof(a) / sizeof *(a)))

/* ------------------------------------------------------------------ settings */
static const char *BNAME[B_COUNT] = {"A", "B", "Select", "Start", "Right", "Left", "Up", "Down"};
static const char *BKEY[B_COUNT] = {"a", "b", "select", "start", "right", "left", "up", "down"};
enum { K_FAST = B_COUNT, KEYS };
#define AXIS 100            /* pad codes from here: 100 + axis * 2 + (1 if positive) */
static struct {
    int color, size, full, limit, volume, flash, speed, dead, vsync, god, touch, tsize, win, skip, right;       /* right: 1 = in the menus the right button (B, Circle) accepts; 0 = the lower one (A, Cross), as in all our programs (user, 2026-12-30) */
    int key[KEYS], pad[KEYS];
    char rom[1024];
} cfg;
static int dx_ok;
static void defaults_controls(void) {
    static const int k[KEYS] = {SDL_SCANCODE_X, SDL_SCANCODE_Z, SDL_SCANCODE_RSHIFT, SDL_SCANCODE_RETURN, SDL_SCANCODE_RIGHT,
                                SDL_SCANCODE_LEFT, SDL_SCANCODE_UP, SDL_SCANCODE_DOWN, SDL_SCANCODE_TAB};
    static const int p[KEYS] = {SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_X, SDL_CONTROLLER_BUTTON_BACK, SDL_CONTROLLER_BUTTON_START,
                                SDL_CONTROLLER_BUTTON_DPAD_RIGHT, SDL_CONTROLLER_BUTTON_DPAD_LEFT, SDL_CONTROLLER_BUTTON_DPAD_UP,
                                SDL_CONTROLLER_BUTTON_DPAD_DOWN, AXIS + SDL_CONTROLLER_AXIS_TRIGGERRIGHT * 2 + 1};
    memcpy(cfg.key, k, sizeof k); memcpy(cfg.pad, p, sizeof p); cfg.dead = 35;
}
static void defaults(void) {
    char rom[1024]; memcpy(rom, cfg.rom, sizeof rom); memset(&cfg, 0, sizeof cfg); memcpy(cfg.rom, rom, sizeof rom);
    cfg.volume = 80; cfg.speed = 100; cfg.vsync = 1; cfg.full = 1; cfg.touch = 50; cfg.tsize = 100; defaults_controls();
}
static char dir[1024];                     /* where settings and saves are */
static void path_of(char *out, size_t n, const char *name) { snprintf(out, n, "%s%s", dir, name); }
static const struct { const char *name; int *v, lo, hi; } OPT[] = {
    {"color", &cfg.color, 0, 2}, {"size", &cfg.size, 0, 1}, {"fullscreen", &cfg.full, 0, 1}, {"no_sprite_limit", &cfg.limit, 0, 1},
    {"volume", &cfg.volume, 0, 100}, {"reduced_flashing", &cfg.flash, 0, 1}, {"speed", &cfg.speed, 50, 200}, {"dead_zone", &cfg.dead, 10, 80}, {"god_mode", &cfg.god, 0, 1},
    {"touch_opacity", &cfg.touch, 0, 100}, {"touch_size", &cfg.tsize, 70, 130}, {"window_size", &cfg.win, 0, 12}, {"skip_start_screen", &cfg.skip, 0, 1}, {"menu_right_accepts", &cfg.right, 0, 1}};
static int touch_on = ANDROID_APP, touch_shown = 1;      /* a screen with buttons on it; they go away while a controller is used */
static void cfg_save(void) {
    char p[1100], t[1100]; path_of(p, sizeof p, "settings.ini"); path_of(t, sizeof t, "settings.ini.new"); FILE *f = fopen(t, "w");      /* written aside first: a full disk never empties the old one */
    if (!f) return;
    for (int i = 0; i < COUNT(OPT); i++) fprintf(f, "%s=%d\n", OPT[i].name, *OPT[i].v);
    for (int i = 0; i < KEYS; i++) fprintf(f, "key_%s=%d\npad_%s=%d\n", i < B_COUNT ? BKEY[i] : "fast", cfg.key[i], i < B_COUNT ? BKEY[i] : "fast", cfg.pad[i]);
    fprintf(f, "rom=%s\n", cfg.rom);
    int ok = !ferror(f); ok &= fclose(f) == 0;
    if (!ok || !core_swap_in(t, p)) remove(t);
}
static void cfg_load(void) {
    char p[1100], l[1200]; path_of(p, sizeof p, "settings.ini"); FILE *f = fopen(p, "r");
    if (!f) return;
    while (fgets(l, sizeof l, f)) {
        l[strcspn(l, "\r\n")] = 0; char *v = strchr(l, '=');
        if (!v) continue;
        *v++ = 0;
        if (!strcmp(l, "rom")) { snprintf(cfg.rom, sizeof cfg.rom, "%s", v); continue; }
        int n = atoi(v);
        for (int i = 0; i < COUNT(OPT); i++) if (!strcmp(l, OPT[i].name) && n >= OPT[i].lo && n <= OPT[i].hi) *OPT[i].v = n;
        for (int i = 0; i < KEYS; i++) {
            const char *b = i < B_COUNT ? BKEY[i] : "fast";
            if (!strncmp(l, "key_", 4) && !strcmp(l + 4, b) && n > 0 && n < SDL_NUM_SCANCODES) cfg.key[i] = n;
            if (!strncmp(l, "pad_", 4) && !strcmp(l + 4, b) && ((n >= 0 && n < SDL_CONTROLLER_BUTTON_MAX) || (n >= AXIS && n < AXIS + 12))) cfg.pad[i] = n;
        }
    }
    fclose(f);
}

/* ------------------------------------------------------------------ sound */
static SDL_AudioDeviceID dev; static int rate = 48000;
static double src_pos, ratio = 1; static float hx[2], hy[2], prev[2], cur[2];
static int16_t outbuf[8192]; static int outn;
static FILE *wav; static long wavn;
static float speed_now = 1;
static void sample(GBContext *c, int16_t l, int16_t r) {
    (void)c; float in[2] = {l, r};
    for (int i = 0; i < 2; i++) { hy[i] = in[i] - hx[i] + 0.9965f * hy[i]; hx[i] = in[i]; prev[i] = cur[i]; cur[i] = hy[i]; }
    if (wav) { int16_t w[2] = {(int16_t)(hy[0] / 2), (int16_t)(hy[1] / 2)}; fwrite(w, 2, 2, wav); wavn++; }
    if (!dev) return;
    double st = CLOCK / 95 * speed_now / rate * ratio;
    while (src_pos < 1) {
        if (outn + 2 <= COUNT(outbuf)) for (int i = 0; i < 2; i++) {
            float v = (float)(prev[i] + (cur[i] - prev[i]) * src_pos) * cfg.volume / 130.f;
            outbuf[outn++] = (int16_t)(v > 32767 ? 32767 : v < -32768 ? -32768 : v);
        }
        src_pos += st;
    }
    src_pos -= 1;
}
static void sound_flush(void) {
    if (!dev) return;
    int q = (int)(SDL_GetQueuedAudioSize(dev) / 4), want = rate * 50 / 1000;
    if (q > rate / 5) outn = 0;                       /* far behind: drop */
    ratio = 1 + (double)(q - want) / want * 0.004;    /* the queue is held near 50 ms, too little to be heard */
    if (ratio < 0.99) ratio = 0.99;
    if (ratio > 1.01) ratio = 1.01;
    if (outn) SDL_QueueAudio(dev, outbuf, (Uint32)outn * 2);
    outn = 0;
}
static void sound_open(void) {
    SDL_AudioSpec w, h; memset(&w, 0, sizeof w); w.freq = 48000; w.format = AUDIO_S16SYS; w.channels = 2; w.samples = 512;
    dev = SDL_OpenAudioDevice(NULL, 0, &w, &h, SDL_AUDIO_ALLOW_FREQUENCY_CHANGE);
    if (dev) { rate = h.freq; SDL_PauseAudioDevice(dev, 0); }
}

/* ------------------------------------------------------------------ drawing the menu: a 320x200 sheet */
#define MW 320
#define MH 340
static int mh = 200, row_y, row_step, row_lines;      /* the height in use: 200, more on a phone, where the lines are taller */
static uint32_t sheet[MW * MH];
static void box(int x, int y, int w, int h, uint32_t c) {
    for (int j = y < 0 ? 0 : y; j < y + h && j < MH; j++) for (int i = x < 0 ? 0 : x; i < x + w && i < MW; i++) sheet[j * MW + i] = c;
}
static void text(int x, int y, uint32_t c, const char *s) {
    for (; *s; s++, x += 6) {
        unsigned ch = (unsigned char)*s; if (ch < 32 || ch > 126) ch = '?';
        for (int i = 0; i < 5; i++) for (int j = 0; j < 7; j++) if (FONT5[ch - 32][i] >> j & 1 && x + i >= 0 && x + i < MW && y + j < MH) sheet[(y + j) * MW + x + i] = c;
    }
}
static void textr(int x, int y, uint32_t c, const char *s) { text(x - (int)strlen(s) * 6, y, c, s); }
#define C_BG    0xF0140C18u
#define C_BAR   0xFF7A1E1Au
#define C_HEAD  0xFFF0B848u
#define C_TEXT  0xFFE8E0D8u
#define C_DIM   0xFFA89CA0u
#define C_VAL   0xFFF7D8A5u

/* ------------------------------------------------------------------ menu */
enum { M_NONE, M_MAIN, M_PICTURE, M_SOUND, M_CONTROLS, M_KEYS, M_PAD, M_ACCESS, M_STATES, M_START, M_BROWSE, M_WRONG, M_TEST };
enum { A_UP, A_DOWN, A_LEFT, A_RIGHT, A_OK, A_BACK };
static int menu, row, top, confirm_row = -1, waiting = -1, running, quit, rom_ok, has_resume;
static char note[80]; static Uint32 note_until, wait_until;
static uint8_t rom[ROM_SIZE]; static int wrong_file;
typedef struct { char label[256], value[40]; const char *help; } Row;
static Row R[2600]; static int rn;
static char bdir[900]; static int bkind[2600];   /* 0 folder, 1 file, 2 settings, 3 exit */
static int ui_on; static Uint32 ui_clock;       /* tests with --ui go by their own steps of 16 ms, not by the speed of the computer */
static Uint32 ticks(void) { return ui_on ? ui_clock : SDL_GetTicks(); }
static void say(const char *f, ...) { va_list a; va_start(a, f); vsnprintf(note, sizeof note, f, a); va_end(a); note_until = ticks() + 2500; }
static void add(const char *help, const char *label, const char *f, ...) {
    if (rn >= COUNT(R)) return;
    Row *r = &R[rn++]; snprintf(r->label, sizeof r->label, "%s", label); r->help = help; r->value[0] = 0;
    if (f) { va_list a; va_start(a, f); vsnprintf(r->value, sizeof r->value, f, a); va_end(a); }
}
static const char *pad_name(int p) {
    static char b[24]; static const char *ax[] = {"L stick left", "L stick right", "L stick up", "L stick down", "R stick left", "R stick right",
        "R stick up", "R stick down", "", "L2/LT", "", "R2/RT"};
    static const char *bt[] = {"A/Cross", "B/Circle", "X/Square", "Y/Triangle", "Select/Back", "Guide", "Start/Options", "L3", "R3",
        "L1/LB", "R1/RB", "D-pad up", "D-pad down", "D-pad left", "D-pad right", "Misc", "Paddle 1", "Paddle 2", "Paddle 3", "Paddle 4", "Touchpad"};
    if (p >= AXIS && p < AXIS + 12) return ax[p - AXIS];
    if (p >= 0 && p < COUNT(bt)) return bt[p];
    snprintf(b, sizeof b, "Button %d", p); return b;
}
static void state_path(char *p, size_t n, int slot) { char f[32]; if (slot > 0) snprintf(f, sizeof f, "slot%d.state", slot); else snprintf(f, sizeof f, slot ? "before.state" : "resume.state"); path_of(p, n, f); }   /* -1: the place before the last start */
static void state_when(char *out, size_t n, int slot) {
    char p[1100]; struct stat s; state_path(p, sizeof p, slot);
    if (stat(p, &s)) { snprintf(out, n, "empty"); return; }
    strftime(out, n, "%Y-%m-%d %H:%M", localtime(&s.st_mtime));
}
/* the picture beside a save: 80 x 72 dots, three bytes each */
enum { TW = 80, TH = 72, SLOTS = 12, BEFORE = SLOTS + 1 };
static int slot = 1, thumb_of = -9, thumb_there; static uint8_t thumb[TW * TH * 3]; static char thumb_when[24]; static uint32_t pic[160 * 144];
static int slot_file(int s) { return s == BEFORE ? -1 : s; }
static void thumb_path(char *p, size_t n, int s) { char f[32]; snprintf(f, sizeof f, "slot%d.pic", s); path_of(p, n, f); }
static void thumb_save(int s) {
    char p[1100], t[1110]; thumb_path(p, sizeof p, s); snprintf(t, sizeof t, "%s.new", p); FILE *f = fopen(t, "wb"); if (!f) { remove(p); return; }
    for (int y = 0; y < TH; y++) for (int x = 0; x < TW; x++) for (int c = 16; c >= 0; c -= 8) { const uint32_t *q = pic + y * 320 + x * 2; fputc((int)(((q[0] >> c & 255) + (q[1] >> c & 255) + (q[160] >> c & 255) + (q[161] >> c & 255)) / 4), f); }
    int ok = !ferror(f); ok &= fclose(f) == 0; if (!ok || !core_swap_in(t, p)) { remove(t); remove(p); }
}
static void thumb_load(void) {
    if (thumb_of == slot) return;
    char p[1100]; thumb_of = slot; thumb_there = 0; state_when(thumb_when, sizeof thumb_when, slot_file(slot)); if (slot == BEFORE || !strcmp(thumb_when, "empty")) return;
    thumb_path(p, sizeof p, slot); FILE *f = fopen(p, "rb"); if (f) { thumb_there = fread(thumb, 1, sizeof thumb, f) == sizeof thumb; fclose(f); }
}
static int cmp_row(const void *a, const void *b) { return SDL_strcasecmp(((const Row *)a)->label, ((const Row *)b)->label); }
static void list_dir(void) {
    static Row d[1500], f[1000]; int dn = 0, fn = 0;
    DIR *o = opendir(bdir[0] ? bdir : "/"); struct dirent *e;
    while (o && (e = readdir(o))) {
        if (e->d_name[0] == '.') continue;
        char p[1400]; struct stat s; snprintf(p, sizeof p, "%s%s", bdir, e->d_name);
        if (stat(p, &s)) continue;
        size_t l = strlen(e->d_name);
        if (l >= sizeof d[0].label) continue;
        if (S_ISDIR(s.st_mode) && dn < COUNT(d)) snprintf(d[dn++].label, sizeof d[0].label, "%s", e->d_name);
        else if (fn < COUNT(f) && ((l > 3 && !SDL_strcasecmp(e->d_name + l - 3, ".gb")) || (l > 4 && (!SDL_strcasecmp(e->d_name + l - 4, ".gbc") || !SDL_strcasecmp(e->d_name + l - 4, ".zip"))))) {
            snprintf(f[fn].label, sizeof f[0].label, "%s", e->d_name); snprintf(f[fn++].value, sizeof f[0].value, "%ld KB", (long)s.st_size / 1024);
        }
    }
    if (o) closedir(o);
    qsort(d, (size_t)dn, sizeof *d, cmp_row); qsort(f, (size_t)fn, sizeof *f, cmp_row);
    const char *h = "Your own Gargoyle's Quest (USA, Europe), 128 KB, CRC32 0030E61F, as it is or in a zip.";
    rn = 0; bkind[rn] = 2; add("Picture, sound, controls, accessibility: also before a game is chosen.", "Settings", ">>"); bkind[rn] = 3; add("Ends the program.", "Exit game", NULL);
    bkind[rn] = 0; add(h, "..", "up"); row = fn ? 3 : 2;
    for (int i = 0; i < fn; i++) { bkind[rn] = 1; add(h, f[i].label, "%s", f[i].value); }
    for (int i = 0; i < dn && rn < COUNT(R); i++) { bkind[rn] = 0; add(h, d[i].label, "folder"); }
}
/* The lines of the hub by number, in the order of the standard menu of our ReComps (after the Quintet ReComps; own code); before a game runs, those that need one are left out */
enum { H_RESUME, H_PICTURE, H_VOLUME, H_CONTROLS, H_ACCESS, H_STATES, H_GAME, H_RESET, H_EXIT };
static const int HUB[] = {H_PICTURE, H_ACCESS, H_VOLUME, H_CONTROLS, H_GAME, H_STATES, H_RESET, H_RESUME, H_EXIT}, IDLE[] = {H_PICTURE, H_ACCESS, H_VOLUME, H_CONTROLS, H_GAME, H_EXIT}; static int home = 0;      /* home: where the settings were opened from before a game ran */
static int main_id(int r) { return running ? HUB[r] : IDLE[r]; }
static int main_row(int id) { for (int i = 0; i < (running ? COUNT(HUB) : COUNT(IDLE)); i++) if (main_id(i) == id) return i; return 0; }
static int is_sub(int m) { return m == M_PICTURE || m == M_CONTROLS || m == M_KEYS || m == M_PAD || m == M_ACCESS || m == M_STATES || m == M_TEST; }      /* they end with the line Back */
static const int ORD[KEYS] = {B_UP, B_DOWN, B_LEFT, B_RIGHT, B_SELECT, B_START, B_A, B_B, K_FAST};      /* the order of the lines for buttons and keys */
enum { P_COLOR, P_FULL, P_WIN, P_SIZE, P_LIMIT, P_START }; static const int PIC[] = {P_COLOR, P_FULL, P_WIN, P_SIZE, P_LIMIT, P_START}, PIC_APP[] = {P_COLOR, P_SIZE, P_LIMIT, P_START};      /* a phone has no window */
static int pic_id(int r) { return ANDROID_APP ? PIC_APP[r % COUNT(PIC_APP)] : PIC[r % COUNT(PIC)]; }
static int win_now(void);
static void build(void) {
    static const char *col[] = {"DX colours", "Grey", "Game Boy green"};
    if (menu == M_BROWSE) return;
    rn = 0; char w[24];
    switch (menu) {
    case M_MAIN:
        for (int i = 0; i < (running ? COUNT(HUB) : COUNT(IDLE)); i++) switch (main_id(i)) {
        case H_PICTURE: add("Colours, size, window or full screen.", "Picture", ">>"); break;
        case H_ACCESS: add("Reduced flashing.", "Accessibility", ">>"); break;
        case H_VOLUME: add("Music and sound effects. Left and right change it.", "Volume", "%d%%", cfg.volume); break;
        case H_CONTROLS: add("Buttons, keys and the stick.", "Controls", ">>"); break;
        case H_GAME: add("Speed, and God mode for trying things out.", "Game options", cfg.god ? "God mode on" : ">>"); break;
        case H_STATES: add("Save or load anywhere. Twelve slots.", "Save states", ">>"); break;
        case H_RESET: add("Back to the title. Where you were is kept: Save states, slot Last.", "Reset game", NULL); break;
        case H_RESUME: add("Back to the game.", "Resume", NULL); break;
        case H_EXIT: add(running ? "Your place is kept: go on from here next time." : "Ends the program.", "Quit game", NULL); break;
        }
        break;
    case M_PICTURE:
        for (int i = 0; i < (ANDROID_APP ? COUNT(PIC_APP) : COUNT(PIC)); i++) switch (pic_id(i)) {
        case P_COLOR: add("DX: colours and scenery as in our Gargoyle's Quest DX. The others show the original.", "Colours", "%s", col[cfg.color]); break;
        case P_FULL: add("Window or full screen. Also with F11.", "Display", cfg.full ? "Full screen" : "Window"); break;
        case P_WIN: add("How large the window is.", "Window size", "%dx%d", 160 * win_now(), 144 * win_now()); break;
        case P_SIZE: add("Sharp: every dot the same size. Full height: as large as the screen allows.", "Size", "%s", cfg.size ? "Full height" : "Sharp"); break;
        case P_LIMIT: add("Original: at most ten sprites on a line, so some blink. Off: all are drawn.", "Sprite limit", cfg.limit ? "Off" : "Original"); break;
        case P_START: add("Skipped: the game begins at once where you left it.", "Start screen", cfg.skip ? "Skipped" : "Shown"); break;
        }
        break;
    case M_CONTROLS:
        add("Change the keys.", "Keyboard", ">>"); add("Change the buttons. The left stick always moves too.", "Controller", ">>");
        add("How far the stick must be pushed before it counts.", "Stick dead zone", "%d%%", cfg.dead);
        add("In menus only, not in the game.", "Menu accepts", cfg.right ? "B/Circle" : "A/Cross");
        
        if (touch_on) { add("How clear they are. They go away while a controller is used.", "Screen buttons", cfg.touch ? "%d%%" : "hidden", cfg.touch); add("Larger or smaller buttons on the screen.", "Size of the buttons", "%d%%", cfg.tsize); }
        break;
    case M_KEYS: case M_PAD:
        for (int i = 0; i < KEYS; i++)
            add(ORD[i] == B_A ? "Jump, talk." : ORD[i] == B_B ? "Spit fire, cancel." : ORD[i] == K_FAST ? "The game runs faster while it is held." : menu == M_KEYS ? "Choose it, then press the new key." : "Choose it, then press the new button.",
                ORD[i] < B_COUNT ? BNAME[ORD[i]] : "Fast forward", "%s", waiting == ORD[i] ? ((wait_until - ticks()) / 1000 >= 4 ? "press now... 5" : (wait_until - ticks()) / 1000 >= 3 ? "press now... 4" : (wait_until - ticks()) / 1000 >= 2 ? "press now... 3" : (wait_until - ticks()) / 1000 >= 1 ? "press now... 2" : "press now... 1") : menu == M_KEYS ? SDL_GetScancodeName((SDL_Scancode)cfg.key[ORD[i]]) : pad_name(cfg.pad[ORD[i]]));
        break;
    case M_ACCESS:
        add("Leaves out lightning and the blinking of bosses.", "Reduced flashing", "%s", cfg.flash ? "On" : "Off"); break;
    case M_TEST:
        add("Slower or faster play. Sound follows.", "Game speed", "%d%%", cfg.speed);
        add("No damage, no death. Off: the game as it was made.", "God mode", "%s", cfg.god ? "On" : "Off"); break;
    case M_STATES:
        thumb_load(); if (slot == BEFORE) snprintf(w, sizeof w, "Last"); else snprintf(w, sizeof w, "%d", slot);
        add(slot == BEFORE ? "Last: where you were before the last start or reset." : touch_on ? "Twelve slots, and Last." : "Twelve slots, and Last. F5 saves in slot 1, F8 loads it.", "Slot", "%s", w);
        add(slot == BEFORE ? "This one is only to load." : strcmp(thumb_when, "empty") ? "Replaces the one kept here." : "Keeps this very moment.", "Save", NULL);
        add(strcmp(thumb_when, "empty") ? "Back to the moment kept." : "There is nothing in this slot.", "Load", NULL);
        break;
    case M_START:
        if (has_resume) { state_when(w, sizeof w, 0); add("Go on exactly where you left the game.", "Continue", "%s", w); }
        add(has_resume ? "From the title screen. The place of Continue stays: Save states, slot Last." : "From the title screen. There you can also type a password.", "Play", NULL);
        add("Picture, sound, controls, accessibility.", "Settings", ">>"); add("Another copy of the ROM, as it is or in a zip.", "Choose ROM", NULL);
        add("The game then begins at once. Back again: Settings, Picture.", "Skip this screen next time", cfg.skip ? "On" : "Off"); add("Ends the program.", "Exit game", NULL); break;
    case M_WRONG:
        add(wrong_file ? "Gargoyle's Quest (USA, Europe), 128 KB, CRC32 0030E61F, as it is or in a zip. Not the DX version." : "Your own Gargoyle's Quest (USA, Europe), 128 KB, as it is or in a zip.", "Choose ROM", NULL);
        add("Picture, sound, controls, accessibility.", "Settings", ">>"); add("Ends the program.", "Exit game", NULL); break;
    }
    if (menu == M_KEYS || menu == M_PAD) add(menu == M_KEYS ? "All keys as at first." : "All buttons and the dead zone as at first.", "Standard buttons", NULL);
    if (is_sub(menu)) add("", "Back", NULL);
}
#ifdef __ANDROID__
static void ask_file(void) {            /* Android's own file chooser (MainActivity.java); what is chosen comes back as a dropped file */
    JNIEnv *e = (JNIEnv *)SDL_AndroidGetJNIEnv(); jobject a = (jobject)SDL_AndroidGetActivity(); if (!e || !a) return;
    jclass c = (*e)->GetObjectClass(e, a); jmethodID m = (*e)->GetMethodID(e, c, "chooseFiles", "()V");
    if (m) (*e)->CallVoidMethod(e, a, m);
    if ((*e)->ExceptionCheck(e)) (*e)->ExceptionClear(e);
    (*e)->DeleteLocalRef(e, c); (*e)->DeleteLocalRef(e, a);
}
#else
static void ask_file(void) {}
#endif
static void open_menu(int m) {
    if (ANDROID_APP && m == M_BROWSE) { ask_file(); if (rom_ok) return; m = M_WRONG; }
    touch_clear(); menu = m; thumb_of = -9; row = top = 0; confirm_row = -1; waiting = -1; if (m == M_BROWSE) list_dir(); else if (m) build();
}
static void parent(void) {
    int m = menu;
    if (m == M_MAIN) { open_menu(running ? M_NONE : home); return; }
    if (m == M_START || m == M_WRONG) return;
    if (m == M_BROWSE) { if (rom_ok) open_menu(M_START); else row = 1; return; }      /* without a ROM there is no way back: to Exit game */
    if (m == M_KEYS || m == M_PAD) { open_menu(M_CONTROLS); row = m == M_PAD; }
    else { open_menu(M_MAIN); row = main_row(m == M_PICTURE ? H_PICTURE : m == M_CONTROLS ? H_CONTROLS : m == M_ACCESS ? H_ACCESS : m == M_STATES ? H_STATES : H_GAME); }
}
static SDL_Window *win; static SDL_GameController *pads[8];
static void fullscreen(int on) { cfg.full = on; if (win) SDL_SetWindowFullscreen(win, on ? SDL_WINDOW_FULLSCREEN_DESKTOP : 0); }
static int win_fit(void) { SDL_Rect b = {0, 0, 1280, 800}; SDL_GetDisplayUsableBounds(0, &b); int k = 12; while (k > 2 && (160 * k > b.w || 144 * k + 40 > b.h)) k--; return k; }
static int win_now(void) { int m = win_fit(), k = cfg.win ? cfg.win : m < 5 ? m : 5; return k > m ? m : k < 2 ? 2 : k; }
static void apply(void) { gq_calm = cfg.flash; gq_color_on = cfg.color == 0; gq_no_sprite_limit = cfg.limit; if (gq_god != cfg.god) { gq_god = cfg.god; core_god_clear(); } }
static void keep_place(void) { char p[1100]; if (!running) return; state_path(p, sizeof p, 0); if (core_save(p)) has_resume = 1; }
static void begin(int resume) {
    if (!resume && has_resume) {         /* a new start does not wipe the place that was there */
        char a[1100], b[1100]; state_path(a, sizeof a, 0); state_path(b, sizeof b, -1); remove(b); if (!rename(a, b)) has_resume = 0;
    }
    if (!core_start(rom, sample)) { say("Not enough memory"); return; }
    running = 1; open_menu(M_NONE); int pad = 0; for (int i = 0; i < 8; i++) if (pads[i]) pad = 1;
    say(pad ? ANDROID_APP ? "Menu: hold Select + Start" : "Menu: hold Select + Start, or Esc" : touch_on ? "Menu: the MENU button" : "Menu: Esc"); note_until = ticks() + 5000;
    if (resume) { char p[1100]; state_path(p, sizeof p, 0); if (!core_load(p)) say("That place cannot be loaded; from the title"); }
}
static void find_dx(void) { if (rom_ok) { core_dx_own(rom); dx_ok = 1; } }
static void try_rom(const char *p) {
    int r = core_check_rom(p, rom);
    if (r) { if (r == 1) say("The file cannot be read"); rom_ok = 0; wrong_file = 1; open_menu(M_WRONG); return; }
    rom_ok = 1; snprintf(cfg.rom, sizeof cfg.rom, "%s", p);
#ifdef __ANDROID__
    char k[1100]; path_of(k, sizeof k, "rom.gb"); if (!rename(p, k)) snprintf(cfg.rom, sizeof cfg.rom, "%s", k);
#endif
    cfg_save(); find_dx(); open_menu(M_START);
}
static void save_slot(int s) { char p[1100]; state_path(p, sizeof p, s); int ok = core_save(p); if (ok) thumb_save(s); thumb_of = -9; say(ok ? "Saved in slot %d" : "Could not save in slot %d", s); }
static void load_slot(int s) { char p[1100]; state_path(p, sizeof p, s); if (core_load(p)) { if (s > 0) say("Slot %d loaded", s); else say("Loaded"); open_menu(M_NONE); } else if (s > 0) say("Slot %d is empty or from another version", s); else say("Empty or from another version"); }
static void browse_to(int up) {
    size_t n = strlen(bdir);
    if (up) {
#ifdef _WIN32
        if (n <= 3) {                    /* above C:\ : the next drive that is there */
            char c = (char)SDL_toupper(bdir[0]);
            for (int i = 1; i <= 26; i++) { char d = (char)('A' + (c - 'A' + i) % 26); if (GetLogicalDrives() >> (d - 'A') & 1) { snprintf(bdir, sizeof bdir, "%c:/", d); break; } }
            top = 0; list_dir(); return;
        }
#endif
        if (n > 1) { bdir[--n] = 0; while (n > 0 && bdir[n - 1] != '/' && bdir[n - 1] != '\\') bdir[--n] = 0; }
    } else if (n + strlen(R[row].label) + 2 < sizeof bdir) { strcat(bdir, R[row].label); strcat(bdir, "/"); }
    top = 0; list_dir();
}
static int cyc(int v, int d, int n) { return (v + d + n) % n; }
static void act(int a) {
    if (!menu) return;
    if (a == A_UP || a == A_DOWN) { row = cyc(row, a == A_UP ? -1 : 1, rn); confirm_row = -1; return; }
    if (a == A_BACK) { parent(); return; }
    int d = a == A_LEFT ? -1 : 1, ok = a == A_OK, r = row;
    if (is_sub(menu) && r == rn - 1) { if (ok) parent(); return; }
    switch (menu) {
    case M_BROWSE:
        if (a == A_LEFT || a == A_RIGHT) { row += d * 10; if (row < 0) row = 0; if (row >= rn) row = rn - 1; }
        else if (bkind[r] == 3) quit = 1;
        else if (bkind[r] == 2) { home = M_BROWSE; open_menu(M_MAIN); }
        else if (bkind[r]) { char p[1400]; snprintf(p, sizeof p, "%s%s", bdir, R[r].label); try_rom(p); }
        else browse_to(!strcmp(R[r].label, ".."));
        return;
    case M_START: case M_WRONG:
        if (menu == M_WRONG) r = r == 0 ? 3 : r == 1 ? 2 : 5; else if (!has_resume) r++;
        if (r == 4) { cfg.skip ^= 1; break; }
        if (!ok) return;
        if (r == 0) begin(1); else if (r == 1) begin(0); else if (r == 2) { home = menu; open_menu(M_MAIN); } else if (r == 3) open_menu(M_BROWSE); else quit = 1;
        return;
    case M_MAIN:
        r = main_id(r);
        if (r == H_VOLUME) { cfg.volume += ok ? 0 : d * 10; if (cfg.volume < 0) cfg.volume = 0; if (cfg.volume > 100) cfg.volume = 100; break; }
        if (!ok && (a != A_RIGHT || r == H_RESUME || r == H_RESET || r == H_EXIT)) return;
        if (r == H_RESUME) open_menu(M_NONE);
        else if (r == H_RESET || (r == H_EXIT && running)) { if (confirm_row != row) confirm_row = row; else if (r == H_EXIT) quit = 1; else begin(0); }
        else if (r == H_EXIT) quit = 1;
        else { open_menu(r == H_PICTURE ? M_PICTURE : r == H_CONTROLS ? M_CONTROLS : r == H_ACCESS ? M_ACCESS : r == H_STATES ? M_STATES : M_TEST); return; }
        break;
    case M_PICTURE:
        r = pic_id(r);
        if (r == P_COLOR) cfg.color = cyc(cfg.color, d, 3); else if (r == P_SIZE) cfg.size ^= 1; else if (r == P_FULL) fullscreen(!cfg.full); else if (r == P_LIMIT) cfg.limit ^= 1; else if (r == P_START) cfg.skip ^= 1;
        else { int k = win_now() + d, m = win_fit(); cfg.win = k > m ? ok ? 2 : m : k < 2 ? 2 : k; if (win && !cfg.full) SDL_SetWindowSize(win, 160 * cfg.win, 144 * cfg.win); }
        break;
    case M_CONTROLS:
        if (r == 2) { cfg.dead += d * 5; if (cfg.dead < 10) cfg.dead = ok ? 80 : 10; if (cfg.dead > 80) cfg.dead = ok ? 10 : 80; }
        else if (r == 3) cfg.right ^= 1;
        else if (r == 4) { cfg.touch += d * 10; if (cfg.touch > 100) cfg.touch = ok ? 0 : 100; if (cfg.touch < 0) cfg.touch = 0; }
        else if (r == 5) { cfg.tsize += d * 10; if (cfg.tsize > 130) cfg.tsize = ok ? 70 : 130; if (cfg.tsize < 70) cfg.tsize = 70; }
        else { open_menu(r ? M_PAD : M_KEYS); return; }
        break;
    case M_KEYS: case M_PAD:
        if (ok && r == KEYS) {          /* standard buttons: of this list only */
            int k[KEYS], dead = cfg.dead; memcpy(k, menu == M_KEYS ? cfg.pad : cfg.key, sizeof k); defaults_controls(); memcpy(menu == M_KEYS ? cfg.pad : cfg.key, k, sizeof k); if (menu == M_KEYS) cfg.dead = dead;
            say(menu == M_KEYS ? "Keys as at first" : "Buttons as at first"); break;
        }
        if (ok) { waiting = ORD[r]; wait_until = ticks() + 5000; } break;
    case M_ACCESS: cfg.flash ^= 1; break;
    case M_TEST:
        if (r == 0) { static const int s[] = {50, 75, 100, 125, 150, 200}; int i = 0; while (i < 5 && s[i] < cfg.speed) i++; i += d; if (i < 0) i = ok ? 5 : 0; if (i > 5) i = ok ? 0 : 5; cfg.speed = s[i]; }
        else cfg.god ^= 1;
        break;
    case M_STATES:
        if (r == 0) { slot = cyc(slot - 1, d, BEFORE) + 1; confirm_row = -1; }
        else if (!ok || (r == 1 && slot == BEFORE)) return;
        else if (r == 1) { if (strcmp(thumb_when, "empty") && confirm_row != r) confirm_row = r; else { save_slot(slot); confirm_row = -1; } }
        else load_slot(slot_file(slot));
        break;
    }
    apply(); cfg_save(); if (menu) build();
}
static void cartridge(int x, int y) { for (int j = 0; j < CART_H; j++) for (int i = 0; i < CART_W; i++) if (CART[j * CART_W + i]) sheet[(y + j) * MW + x + i] = CART_PAL[CART[j * CART_W + i]]; }
static void textc(int y, uint32_t c, const char *s) { text((MW - (int)strlen(s) * 6 + 1) / 2, y, c, s); }
static void help2(const char *s) {            /* the help of a line, in the middle, on one or two lines */
    char a[128], *b; int n = (int)strlen(s), cut = n; if (n > 49) { cut = 49; while (cut > 0 && s[cut] != ' ') cut--; }
    snprintf(a, sizeof a, "%s", s); for (char *c = a; *c; c++) *c = (char)SDL_toupper(*c); a[cut] = 0; b = cut < n ? a + cut + 1 : NULL; textc(mh - 46, C_HEAD, a); if (b) textc(mh - 37, C_HEAD, b);
}
static int settable(void) {                   /* left and right change this line */
    const char *v = R[row].value;
    return v[0] && v[0] != '>' && ((menu == M_MAIN && main_id(row) == H_VOLUME) || (menu == M_STATES && !row) || (menu == M_START && row == rn - 2) || (is_sub(menu) && menu != M_KEYS && menu != M_PAD && menu != M_STATES));
}
static void draw_menu(void) {
    static const char *title[] = {"", "SETTINGS", "PICTURE", "SOUND", "CONTROLS", "KEYBOARD", "CONTROLLER", "ACCESSIBILITY", "SAVE STATES", "GARGOYLE'S QUEST", "CHOOSE YOUR ROM", "GARGOYLE'S QUEST", "GAME OPTIONS"};
    memset(sheet, 0, sizeof sheet);
    if (menu) {
        build();
        box(4, 2, MW - 8, mh - 4, C_VAL); box(5, 3, MW - 10, mh - 6, C_BG); box(6, 4, MW - 12, mh - 8, C_BAR); box(7, 5, MW - 14, mh - 10, C_BG); box(7, 17, MW - 14, 1, C_BAR); text((MW - (int)strlen(title[menu]) * 6) / 2, 8, C_HEAD, title[menu]); textr(MW - 14, 8, C_VAL, "v" GQ_VERSION);
        int y = 26, first = menu == M_START || menu == M_WRONG, list = menu == M_BROWSE, lines = list ? 9 : rn == 11 ? 11 : 10, step = (mh - 79) / (lines == 11 ? 11 : 10), low = mh - 200; if (step > 26) step = 26;
        if (list) { int n = (int)strlen(bdir); text(14, 22, C_DIM, n > 48 ? bdir + n - 48 : bdir); y = 36; }
        row_y = y; row_step = step; row_lines = lines;
        if (row < top) top = row;
        if (row >= top + lines) top = row - lines + 1;
        for (int i = top; i < rn && i < top + lines; i++, y += step) {
            int right = list || first ? MW - 90 : menu == M_STATES ? 150 : MW - 16, on = i == row, id = menu == M_MAIN ? main_id(i) : -1;      /* beside it stands the cartridge, or the picture of the save */
            if (on) box(10, y - 2 - (step - 11) / 2, right == MW - 16 ? MW - 20 : right - 4, step > 12 ? step : 11, C_BAR);
            char l[60], v[80]; snprintf(l, sizeof l, "%.*s", list ? 34 : R[i].value[0] ? 34 : 46, R[i].label); snprintf(v, sizeof v, "%s", R[i].value);
            if (!list || bkind[i] > 1) for (char *c = l; *c; c++) *c = (char)SDL_toupper(*c);
            for (char *c = v; *c; c++) *c = (char)SDL_toupper(*c);
            if (on && settable()) { char w[84]; snprintf(w, sizeof w, "< %s >", v); snprintf(v, sizeof v, "%s", w); }
            if (on) text(12, y, C_HEAD, ">");
            text(22, y, on ? C_HEAD : menu == M_STATES && ((i == 1 && slot == BEFORE) || (i == 2 && !strcmp(thumb_when, "empty"))) ? C_DIM : C_TEXT, l); if (!list || strlen(R[i].label) < 27) textr(right, y, on ? C_HEAD : C_VAL, v);
            if (id == H_VOLUME) { box(150, y - 1, 82, 9, C_DIM); box(151, y, 80, 7, C_BG); for (int k = 0; k < cfg.volume / 5; k++) box(152 + k * 4, y + 1, 3, 5, C_VAL); }
        }
        if (top + lines < rn) textr(MW - 16, y - 1, C_DIM, "more below");
        if (list) cartridge(MW - 80, 48);
        if (first) {
            cartridge(MW - 80, 26); textc(114 + low, C_TEXT, rom_ok ? "ROM FOUND: GARGOYLE'S QUEST (USA, EUROPE)" : wrong_file ? "THAT FILE IS NOT THE RIGHT ROM" : "NO ROM CHOSEN YET");
            textc(128 + low, C_DIM, touch_on ? "MENU IN THE GAME: THE MENU BUTTON" : "MENU IN THE GAME: ESC, OR HOLD SELECT + START");
        }
        if (menu == M_ACCESS) { textc(122 + low, C_DIM, "SMALL FLASHES STAY. THIS IS"); textc(133 + low, C_DIM, "NO GUARANTEE OF SAFETY."); }
        if (menu == M_CONTROLS && !touch_on) { textc(104, C_DIM, "THIS MENU: SELECT + L3, OR ESC,"); textc(115, C_DIM, "OR HOLD SELECT + START"); textc(130, C_DIM, "SAVE IN SLOT 1: F5   LOAD IT: F8"); }
        if (menu == M_STATES) {
            const char *in = !strcmp(thumb_when, "empty") ? "EMPTY" : "NO PICTURE"; box(200, 28, TW + 4, TH + 4, C_DIM); box(202, 30, TW, TH, C_BG);
            if (thumb_there) { for (int j = 0; j < TH; j++) for (int i = 0; i < TW; i++) { const uint8_t *q = thumb + (j * TW + i) * 3; sheet[(30 + j) * MW + 202 + i] = 0xFF000000u | (uint32_t)q[0] << 16 | (uint32_t)q[1] << 8 | q[2]; } }
            else text(242 - (int)strlen(in) * 3, 63, C_DIM, in);
            if (strcmp(thumb_when, "empty")) text(242 - (int)strlen(thumb_when) * 3, 110, C_TEXT, thumb_when);
        }
        box(10, 150 + low, MW - 20, 1, C_BAR);
        if (confirm_row == row) textc(154 + low, 0xFFFF7060u, "PRESS AGAIN TO CONFIRM"); else if (R[row].help) help2(R[row].help);
        int bare = list && !rom_ok, no_back = first || (bare && row == 1);
        if (touch_on && touch_shown) { textc(175 + low, C_DIM, cfg.touch ? "TAP A LINE, OR USE THE BUTTONS" : "TAP A LINE"); if (!no_back) textc(185 + low, C_DIM, !cfg.touch ? "TAP HERE: BACK" : cfg.right ? "B OK  A BACK" : "A OK  B BACK"); }
        else {
            char h[80]; const char *yes = cfg.right ? "B/CIRCLE" : "A/CROSS", *no = cfg.right ? "A/CROSS" : "B/CIRCLE";
            textc(175 + low, C_DIM, (first || list) && !settable() ? "UP/DOWN MOVE" : "UP/DOWN MOVE  LEFT/RIGHT SET");
            if (no_back) snprintf(h, sizeof h, "%s OK", yes); else snprintf(h, sizeof h, "%s %s  %s BACK", yes, menu == M_KEYS || menu == M_PAD ? "CHANGE" : "OK", no);
            textc(185 + low, C_DIM, h);
        }
    }
    if (note[0] && ticks() < note_until) {
        int w = (int)strlen(note) * 6 + 12; box((MW - w) / 2, menu ? 172 : 4, w, 13, C_BAR); text((MW - w) / 2 + 6, menu ? 175 : 7, 0xFFFFFFFFu, note);
    }
}

/* ------------------------------------------------------------------ window */
static SDL_Renderer *ren; static SDL_Texture *tgame, *tbig, *tmenu;
static FILE *flog; static SDL_Rect sheet_at;
static void take_picture(void) {
    static const uint32_t mono[2][4] = {{0xFFFFFFFFu, 0xFFAAAAAAu, 0xFF555555u, 0xFF000000u}, {0xFFE0F0C0u, 0xFF98B868u, 0xFF486838u, 0xFF102018u}};
    static uint32_t raw[160 * 144]; const GBPPU *p = gb->ppu;
    if (cfg.color == 0) memcpy(raw, p->rgb_framebuffer, sizeof raw);
    else for (int i = 0; i < 160 * 144; i++) raw[i] = mono[cfg.color - 1][p->framebuffer[i] & 3];
    memcpy(pic, raw, sizeof pic);
    if (flog) {                 /* for tests: mean brightness of 90 squares */
        uint8_t b[90];
        for (int i = 0; i < 90; i++) { int n = 0; for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++) { uint32_t c = pic[(i / 10 * 16 + y) * 160 + i % 10 * 16 + x]; n += ((c >> 16 & 255) * 54 + (c >> 8 & 255) * 183 + (c & 255) * 19) >> 8; } b[i] = (uint8_t)(n >> 8); }
        fwrite(b, 1, sizeof b, flog);
    }
}
static int textures(void) {          /* also made again when the system took the graphics away */
    if (tgame) SDL_DestroyTexture(tgame); 
    if (tbig) SDL_DestroyTexture(tbig); 
    if (tmenu) SDL_DestroyTexture(tmenu);
    tgame = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, 160, 144);
    tbig = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_TARGET, 960, 864);
    tmenu = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, MW, MH);
    if (tgame) SDL_SetTextureBlendMode(tgame, SDL_BLENDMODE_NONE);
    if (tbig) { SDL_SetTextureScaleMode(tbig, SDL_ScaleModeLinear); SDL_SetTextureBlendMode(tbig, SDL_BLENDMODE_NONE); }
    if (tmenu) SDL_SetTextureBlendMode(tmenu, SDL_BLENDMODE_BLEND);
    touch_reset(); return tgame && tmenu;
}
static int test_w, test_h;            /* --window 2400x1080: a screen of that shape, for tests */
/* On Windows SDL takes Direct3D 9 by itself, and on some PCs (Intel graphics) the window then stays black, though all is drawn; OpenGL stayed white there. So these are asked for by name first */
static SDL_Renderer *renderer_open(void) {
#ifdef _WIN32
    static const char *want[] = {"direct3d11", "direct3d12"};
    if (!SDL_getenv("SDL_RENDER_DRIVER")) for (int k = 0; k < COUNT(want); k++) for (int i = 0; i < SDL_GetNumRenderDrivers(); i++) {
        SDL_RendererInfo f; if (SDL_GetRenderDriverInfo(i, &f) || strcmp(f.name, want[k])) continue;
        SDL_Renderer *r = SDL_CreateRenderer(win, i, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC); if (r) return r;
    }
    if (!SDL_getenv("SDL_RENDER_DRIVER")) return SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE);
#endif
    return SDL_CreateRenderer(win, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
}
static int window_open(void) {
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "0"); SDL_SetHint(SDL_HINT_VIDEO_MINIMIZE_ON_FOCUS_LOSS, "0");
    int s = win_now();
    win = SDL_CreateWindow(GAME, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, test_w ? test_w : 160 * s, test_h ? test_h : 144 * s, SDL_WINDOW_RESIZABLE | SDL_WINDOW_ALLOW_HIGHDPI | (cfg.full && !test_w ? SDL_WINDOW_FULLSCREEN_DESKTOP : 0));
    if (!win) return 0;
    SDL_SetWindowMinimumSize(win, 320, 288);
    ren = renderer_open();
    if (!ren) ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE);
    if (!ren) return 0;
    return textures();
}
static void show(void) {
    int w, h; SDL_GetRendererOutputSize(ren, &w, &h);
    if (w < 1 || h < 1) return;
    SDL_SetRenderDrawColor(ren, 0, 0, 0, 255); int full_w = w, full_h = h, ox = 0, oy = 0, buttons = touch_on && touch_shown && cfg.touch;
    if (touch_on) { SDL_Rect a; touch_layout(w, h, cfg.tsize, &a, menu != 0); if (h > w) { w = a.w; h = a.h; ox = a.x; oy = a.y; } }
    if (running) {
        SDL_UpdateTexture(tgame, NULL, pic, 640);
        int s = w / 160 < h / 144 ? w / 160 : h / 144; SDL_Rect r;
        int big = cfg.size && tbig;
        if (big) { SDL_SetRenderTarget(ren, tbig); SDL_RenderCopy(ren, tgame, NULL, NULL); SDL_SetRenderTarget(ren, NULL); }
        if (cfg.size || s < 1) { r.h = h; r.w = h * 10 / 9; if (r.w > w) { r.w = w; r.h = w * 9 / 10; } } else { r.w = 160 * s; r.h = 144 * s; }
        r.x = ox + (w - r.w) / 2; r.y = oy + (h - r.h) / 2; SDL_RenderClear(ren); SDL_RenderCopy(ren, big ? tbig : tgame, NULL, &r);
    } else SDL_RenderClear(ren);
    if (running && !menu && buttons) touch_draw(ren, cfg.touch, 0);
    w = full_w; h = full_h;
    if (menu || (note[0] && ticks() < note_until)) {
        SDL_Rect r, all = {0, 0, MW, 200}; mh = 200;
        if (menu && touch_on) all.h = mh = touch_panel(w, h, buttons, &r);
        else {
            int s = w / MW < h / 200 ? w / MW : h / 200; if (s < 1) { r.w = w; r.h = w * 200 / MW; } else { r.w = MW * s; r.h = 200 * s; }
            r.x = (w - r.w) / 2; r.y = menu ? (h - r.h) / 2 : oy;
        }
        draw_menu(); SDL_UpdateTexture(tmenu, NULL, sheet, MW * 4); sheet_at = r; SDL_RenderCopy(ren, tmenu, &all, &r);
        if (menu && buttons) touch_draw(ren, cfg.touch < 50 ? 50 : cfg.touch, 1);
    }
}

/* ------------------------------------------------------------------ input */
static void pads_scan(void) {
    for (int i = 0; i < 8; i++) if (pads[i] && !SDL_GameControllerGetAttached(pads[i])) { SDL_GameControllerClose(pads[i]); pads[i] = NULL; }
    for (int j = 0; j < SDL_NumJoysticks(); j++) {
        if (!SDL_IsGameController(j)) continue;
        SDL_JoystickID id = SDL_JoystickGetDeviceInstanceID(j); int have = 0, spare = -1;
        for (int i = 0; i < 8; i++) if (!pads[i]) spare = i; else if (SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(pads[i])) == id) have = 1;
        if (!have && spare >= 0) pads[spare] = SDL_GameControllerOpen(j);
    }
}
static int axis_on(SDL_GameController *c, int code) {
    int a = (code - AXIS) / 2, v = SDL_GameControllerGetAxis(c, (SDL_GameControllerAxis)a), t = cfg.dead * 32767 / 100;
    return (code - AXIS) & 1 ? v > t : v < -t;
}
static int pad_on(int code) {
    for (int i = 0; i < 8; i++) if (pads[i] && (code >= AXIS ? axis_on(pads[i], code) : SDL_GameControllerGetButton(pads[i], (SDL_GameControllerButton)code))) return 1;
    return 0;
}
static unsigned swallow;        /* buttons held when the menu closed do not reach the game until let go */
static unsigned held(int *fast) {
    const Uint8 *k = SDL_GetKeyboardState(NULL); unsigned h = 0;
    for (int i = 0; i < B_COUNT; i++) if (k[cfg.key[i]] || pad_on(cfg.pad[i])) h |= 1u << i;
    static const int st[4][2] = {{B_LEFT, AXIS}, {B_RIGHT, AXIS + 1}, {B_UP, AXIS + 2}, {B_DOWN, AXIS + 3}};
    for (int i = 0; i < 4; i++) if (pad_on(st[i][1])) h |= 1u << st[i][0];
    *fast = k[cfg.key[K_FAST]] || pad_on(cfg.pad[K_FAST]);
    if (touch_on) { int tf; h |= touch_held(&tf); *fast |= tf; }
    swallow &= h; return h & ~swallow;
}
static void toggle_menu(void) {
    if (!running) return;
    if (menu) { open_menu(M_NONE); } else { note[0] = 0; keep_place(); open_menu(M_MAIN); }
}
static int stick_dir = -1, bound; static Uint32 repeat_at; static int repeat_act = -1;
/* The left stick in the menu: one push, one line. It counts from 55 % on, along the axis it is pushed most, and only again after it has come back to 35 %:
 * trembling, springing back and a slanted push move nothing. */
static int menu_stick(void) {
    static int dir = -1; int x = 0, y = 0, on = cfg.dead > 55 ? cfg.dead : 55, off = on - 20;
    for (int i = 0; i < 8; i++) if (pads[i]) {
        int a = SDL_GameControllerGetAxis(pads[i], SDL_CONTROLLER_AXIS_LEFTX) * 100 / 32767, b = SDL_GameControllerGetAxis(pads[i], SDL_CONTROLLER_AXIS_LEFTY) * 100 / 32767;
        if (a * a + b * b > x * x + y * y) { x = a; y = b; }
    }
    int u = abs(x), v = abs(y), most = u > v ? u : v;
    if (dir >= 0) { int along = dir == A_UP ? -y : dir == A_DOWN ? y : dir == A_LEFT ? -x : x; if (along > off) return dir; if (most > off) return -1; dir = -1; return -1; }
    if (most > on && most * 2 > (u + v - most) * 3) dir = v > u ? (y < 0 ? A_UP : A_DOWN) : (x < 0 ? A_LEFT : A_RIGHT);
    return dir;
}
/* On the Steam Deck's desktop Steam sends stick and buttons as keys too, while the controller is read as well: in the menu only the first of the two counts */
static int moved_by(int source) {
    static int by = -1; static Uint32 at; Uint32 t = ticks();
    if (by >= 0 && by != source && t - at < 250) return 0;
    by = source; at = t; return 1;
}
static void menu_repeat(void) {       /* pad and stick held in the menu */
    static const int code[4] = {SDL_CONTROLLER_BUTTON_DPAD_UP, SDL_CONTROLLER_BUTTON_DPAD_DOWN, SDL_CONTROLLER_BUTTON_DPAD_LEFT, SDL_CONTROLLER_BUTTON_DPAD_RIGHT};
    int now = -1, stick = menu_stick(), slow; for (int i = 0; i < 4; i++) if (pad_on(code[i])) { now = i; break; }
    if (now < 0 && touch_on && menu) { int f; unsigned h = touch_held(&f); now = h >> B_UP & 1 ? A_UP : h >> B_DOWN & 1 ? A_DOWN : h >> B_LEFT & 1 ? A_LEFT : h >> B_RIGHT & 1 ? A_RIGHT : -1; }
    slow = now < 0; if (slow) now = stick;
    Uint32 t = ticks();
    if (waiting >= 0 && SDL_TICKS_PASSED(t, wait_until)) { waiting = -1; say("Left as it was"); }
    if (bound) { stick_dir = now; repeat_act = -1; bound = now >= 0; return; }      /* the direction just chosen for a button does not move the line */
    if (now != stick_dir) { stick_dir = now; if (now >= 0 && menu && waiting < 0) { if (moved_by(1)) act(now); repeat_act = now; repeat_at = t + (slow ? 550 : 400); } }
    else if (now >= 0 && menu && waiting < 0 && repeat_act == now && SDL_TICKS_PASSED(t, repeat_at)) { if (moved_by(1)) act(now); repeat_at = t + (slow ? 160 : 90); }
}
static void rebind(int code, int pad) {
    int *m = pad ? cfg.pad : cfg.key;
    for (int i = 0; i < KEYS; i++) if (i != waiting && m[i] == code) m[i] = m[waiting];     /* they change places: nothing is left without a button */
    m[waiting] = code; waiting = -1; bound = 1; cfg_save();
}
/* a tap on the menu: its lines, the bar on top and the last line (back) */
static void tap(int x, int y) {
    if (!sheet_at.w) return;
    x = (x - sheet_at.x) * MW / sheet_at.w; y = (y - sheet_at.y) * mh / sheet_at.h;
    if (waiting >= 0) { waiting = -1; say("Left as it was"); return; }
    if (x < 6 || x >= MW - 6 || y < 4 || y >= mh - 4) return;
    if (y < 18 || y >= mh - 27) { if (menu != M_START && menu != M_WRONG) act(A_BACK); return; }
    int from = row_y - 2 - (row_step - 11) / 2, i = top + (y - from) / row_step; if (y < from || i >= rn || i >= top + row_lines) return;
    if (i != row) { row = i; confirm_row = -1; }
    int slide = (menu == M_MAIN && main_id(i) == H_VOLUME) || (menu == M_CONTROLS && i >= 2 && i < rn - 1) || (menu == M_TEST && i == 0) || (menu == M_STATES && i == 0);
    act(slide ? x < MW / 2 ? A_LEFT : A_RIGHT : A_OK);
}
static void finger(const SDL_TouchFingerEvent *t, int what) {
    int w, h; SDL_GetRendererOutputSize(ren, &w, &h); int x = (int)(t->x * w), y = (int)(t->y * h); static int menu_tap;
    touch_shown = 1;
    if (menu || !running) {            /* the lines when the finger goes up, so that no touch reaches the game; beside them the cross, A, B and MENU */
        int in = x >= sheet_at.x && x < sheet_at.x + sheet_at.w && y >= sheet_at.y && y < sheet_at.y + sheet_at.h, b;
        if (what == 1) menu_tap = in || !cfg.touch;
        if (menu_tap) { if (what == 0) { menu_tap = 0; tap(x, y); } touch_clear(); return; }
        touch_finger(t->fingerId, what, x, y); if (what != 1 || !(b = touch_what(x, y))) return;
        if (waiting >= 0) { waiting = -1; say("Left as it was"); } else if (b == 3) { touch_clear(); toggle_menu(); } else act((b == 2) == cfg.right ? A_OK : A_BACK);
        return;
    }
    menu_tap = 0; if (touch_finger(t->fingerId, what, x, y)) { touch_clear(); toggle_menu(); }
}
static void event(const SDL_Event *e) {
    static int arm;            /* the button that chose a row is let go before it can be bound */
    switch (e->type) {
    case SDL_QUIT: quit = 1; break;
    case SDL_FINGERDOWN: if (touch_on) finger(&e->tfinger, 1); break;
    case SDL_FINGERMOTION: if (touch_on) finger(&e->tfinger, 2); break;
    case SDL_FINGERUP: if (touch_on) finger(&e->tfinger, 0); break;
    case SDL_RENDER_DEVICE_RESET: case SDL_RENDER_TARGETS_RESET: textures(); break;
    case SDL_APP_WILLENTERBACKGROUND: touch_clear(); if (running && !menu) toggle_menu(); else keep_place(); cfg_save(); break;      /* the place is kept, and the game waits in the menu */
    case SDL_CONTROLLERDEVICEADDED: case SDL_CONTROLLERDEVICEREMOVED: pads_scan(); break;
    case SDL_DROPFILE: if (!running && e->drop.file) try_rom(e->drop.file); SDL_free(e->drop.file); break;
    case SDL_WINDOWEVENT: if (e->window.event == SDL_WINDOWEVENT_FOCUS_LOST && !menu) keep_place(); break;
    case SDL_KEYDOWN: {
        SDL_Scancode s = e->key.keysym.scancode;
        if (s == SDL_SCANCODE_AC_BACK) { if (e->key.repeat) break; if (menu == M_START || menu == M_WRONG) { quit = 1; break; } s = SDL_SCANCODE_ESCAPE; }      /* Android's back */
        if (waiting >= 0 && (menu == M_KEYS || s == SDL_SCANCODE_ESCAPE)) {
            if (e->key.repeat) break;
            if (s == SDL_SCANCODE_ESCAPE) waiting = -1;
            else if (menu == M_KEYS && s != SDL_SCANCODE_F5 && s != SDL_SCANCODE_F8 && s != SDL_SCANCODE_F11) rebind(s, 0);
            break;
        }
        if (s == SDL_SCANCODE_F11 || (s == SDL_SCANCODE_RETURN && (e->key.keysym.mod & KMOD_ALT))) { if (!e->key.repeat) { fullscreen(!cfg.full); cfg_save(); } break; }
        if (menu) {
            if (!moved_by(0)) break;
            if (s == SDL_SCANCODE_UP) act(A_UP); else if (s == SDL_SCANCODE_DOWN) act(A_DOWN); else if (s == SDL_SCANCODE_LEFT) act(A_LEFT); else if (s == SDL_SCANCODE_RIGHT) act(A_RIGHT);
            else if (e->key.repeat) break;
            else if (s == SDL_SCANCODE_RETURN || s == SDL_SCANCODE_KP_ENTER || s == SDL_SCANCODE_SPACE || s == SDL_SCANCODE_X || s == SDL_SCANCODE_Z) act(A_OK);
            else if (s == SDL_SCANCODE_ESCAPE || s == SDL_SCANCODE_BACKSPACE) act(A_BACK);
        } else if (!e->key.repeat) {
            if (s == SDL_SCANCODE_ESCAPE) { if (moved_by(0)) toggle_menu(); } else if (s == SDL_SCANCODE_F5) save_slot(1); else if (s == SDL_SCANCODE_F8) load_slot(1);
        }
        break; }
    case SDL_CONTROLLERBUTTONUP: arm = 0; break;
    case SDL_CONTROLLERBUTTONDOWN: {
        int b = e->cbutton.button; touch_shown = 0;
        if (waiting >= 0 && menu == M_PAD) { if (!arm) rebind(b, 1); break; }
        if ((b == SDL_CONTROLLER_BUTTON_LEFTSTICK && pad_on(SDL_CONTROLLER_BUTTON_BACK))
            || (b == SDL_CONTROLLER_BUTTON_START && pad_on(SDL_CONTROLLER_BUTTON_BACK)) || (b == SDL_CONTROLLER_BUTTON_BACK && pad_on(SDL_CONTROLLER_BUTTON_START))) { toggle_menu(); break; }      /* the last for controllers whose sticks cannot be pressed */
        if (menu && (b == SDL_CONTROLLER_BUTTON_A || b == SDL_CONTROLLER_BUTTON_B)) { if ((b == SDL_CONTROLLER_BUTTON_B) == cfg.right) { if (moved_by(1)) act(A_OK); arm = 1; } else if (moved_by(1)) act(A_BACK); }
        break; }
    case SDL_CONTROLLERAXISMOTION:
        if (waiting >= 0 && menu == M_PAD && (e->caxis.value > 24000 || (e->caxis.value < -24000 && e->caxis.axis < 4))) rebind(AXIS + e->caxis.axis * 2 + (e->caxis.value > 0), 1);
        break;
    }
}

/* ------------------------------------------------------------------ files */
static void find_dirs(const char *own) {
    if (own) { snprintf(dir, sizeof dir, "%s", own); size_t n = strlen(dir); if (n && dir[n - 1] != '/') strcat(dir, "/"); return; }
    char *b = SDL_GetBasePath(), p[1100];
    if (b) { snprintf(dir, sizeof dir, "%s", b); SDL_free(b); }
    path_of(p, sizeof p, "write.tmp"); FILE *f = fopen(p, "w");     /* beside the program; if that cannot be written, the user's own folder */
    if (f) { fclose(f); remove(p); return; }
    b = SDL_GetPrefPath("FirebrandReComp", "GargoylesQuest"); if (b) { snprintf(dir, sizeof dir, "%s", b); SDL_free(b); }
}
static void find_rom(void) {
    if (cfg.rom[0] && !core_check_rom(cfg.rom, rom)) { rom_ok = 1; return; }
    char *b = SDL_GetBasePath(); snprintf(bdir, sizeof bdir, "%s", b ? b : "./"); SDL_free(b);
    list_dir();
    for (int i = 0; i < rn; i++) if (bkind[i]) {
        char p[1400]; snprintf(p, sizeof p, "%s%s", bdir, R[i].label);
        if (!core_check_rom(p, rom)) { rom_ok = 1; snprintf(cfg.rom, sizeof cfg.rom, "%s", p); cfg_save(); return; }
    }
}
static void ppm(const char *name, const uint32_t *px, int w, int h) {
    FILE *f = fopen(name, "wb"); if (!f) return;
    fprintf(f, "P6\n%d %d\n255\n", w, h);
    for (int i = 0; i < w * h; i++) { fputc(px[i] >> 16 & 255, f); fputc(px[i] >> 8 & 255, f); fputc(px[i] & 255, f); }
    fclose(f);
}

/* ------------------------------------------------------------------ tests without a window (see tests/) */
static const char *opt(int c, char **v, const char *n) { for (int i = 1; i + 1 < c; i++) if (!strcmp(v[i], n)) return v[i + 1]; return NULL; }
static int flag(int c, char **v, const char *n) { for (int i = 1; i < c; i++) if (!strcmp(v[i], n)) return 1; return 0; }
static unsigned buttons_named(const char *s) { unsigned h = 0; for (int i = 0; i < B_COUNT; i++) { const char *p = s; size_t n = strlen(BKEY[i]); while ((p = strstr(p, BKEY[i]))) { if ((p == s || p[-1] == '+') && (p[n] == 0 || p[n] == '+' || p[n] == '\n' || p[n] == '\r')) h |= 1u << i; p++; } } return h; }
/* "THINGS file": every tile of the scenery and of a sprite on the screen, in its colours, once each (tests/dx_things.py) */
static void things(FILE *o) {
    static uint64_t seen[1 << 20]; GBPPU *p = gb->ppu; struct { uint8_t kind, scene, slot, obp1; uint32_t from, dot[64]; } t; int lines = p->lcdc & 0x20 && p->wx < 167 && p->wy < 144 ? p->wy : 144;
    if (!(p->lcdc & 0x80) || p->bgp != 0x6C || p->obp0 != 0x1C) return;
    for (int i = 0; i < 40 + 21 * 19; i++) {
        memset(&t, 0, sizeof t); t.scene = (uint8_t)gq_scene_now(); int slot, x = 0, y = 0;
        if (i < 40) { const uint8_t *e = gb->oam + i * 4; if (!e[0] || e[0] >= 160 || !e[1] || e[1] >= 168) continue; t.kind = 'o'; slot = t.slot = e[2]; t.obp1 = p->obp1; }
        else {
            int c = (i - 40) % 21, r = (i - 40) / 21, mx = (p->scx / 8 + c) & 31, my = (p->scy / 8 + r) & 31; x = c * 8 - (p->scx & 7); y = r * 8 - (p->scy & 7);
            if (x < 0 || y < 0 || x > 152 || y + 8 > lines) continue;
            int v = gb->vram[(p->lcdc & 8 ? 0x1C00 : 0x1800) + my * 32 + mx]; if ((v & 0xFC) == 0x1C) v = gq_sand(v, x, y);
            t.kind = 'b'; t.slot = (uint8_t)v; slot = p->lcdc & 0x10 || v >= 128 ? v : 256 + v;
        }
        for (int r = 0; r < 8; r++) {
            uint8_t lo = gb->vram[slot * 16 + r * 2], hi = gb->vram[slot * 16 + r * 2 + 1]; gq_tile_row(gb, slot, t.kind == 'o', r, &lo, &hi);
            for (int k = 0; k < 8; k++) { int c = (lo >> (7 - k) & 1) | (hi >> (7 - k) & 1) << 1; t.dot[r * 8 + k] = t.kind == 'b' ? gq_color_bg(gb, slot, (uint8_t)c, p->bgp, 0, x + k, y + r) & 0xFFFFFF : c ? gq_color_obj(gb, slot, (uint8_t)c, p->obp0, p->obp1, i) & 0xFFFFFF : 0x01000000; }
        }
        t.from = gq_tile_from(slot); uint64_t h = (uint64_t)crc32_of(&t, sizeof t) << 32 | crc32_of(t.dot, sizeof t.dot) | 1; uint32_t a = (uint32_t)(h >> 40) & 0xFFFFF; while (seen[a] && seen[a] != h) a = (a + 1) & 0xFFFFF;
        if (!seen[a]) { seen[a] = h; fwrite(&t, 1, sizeof t, o); }
    }
}
/* script lines: "RUN n buttons" | "SHOT file" | "WARP kind number half" | "SAVE file" | "LOAD file" | "UNTIL address value n buttons" | "SCENE" | "JUMP address" | "HASH" | "DX 0 or 1" */
static int headless(const char *script) {
    if (!core_start(rom, sample)) return 1;
    FILE *f = strcmp(script, "-") ? fopen(script, "r") : stdin; char l[300], a[256], b[64]; long frames = 0; int n, x, y;
    if (!f) return 1;
    while (fgets(l, sizeof l, f)) {
        a[0] = b[0] = 0;
        if (sscanf(l, "RUN %d %63s", &n, b) >= 1) { core_buttons(buttons_named(b)); for (int i = 0; i < n; i++, frames++) { core_frame(); take_picture(); } }
        else if (sscanf(l, "SHOT %255s", a) == 1) ppm(a, pic, 160, 144);
        else if (sscanf(l, "SAVE %255s", a) == 1) printf("save %d\n", core_save(a));
        else if (sscanf(l, "LOAD %255s", a) == 1) printf("load %d\n", core_load(a));
        else if (sscanf(l, "POKE %x %x", &x, &y) == 2) gb_write8(gb, (uint16_t)x, (uint8_t)y);
        else if (sscanf(l, "JUMP %x", &x) == 1) gb->pc = (uint16_t)x;
        else if (sscanf(l, "PEEK %x", &x) == 1) printf("%04x=%02x\n", x, gb_read8(gb, (uint16_t)x));
        else if (!strncmp(l, "BOOT", 4)) {       /* to the start of a game, 0:01e1 */
            for (int i = 0; i < 2000 && gb->pc != 0x01E1; i++, frames++) {
                core_buttons(i / 5 % 4 == 0 ? 1u << B_START : 0); gb_reset_frame(gb);
                while (gb->pc != 0x01E1 && !core_step()) {}
            }
            core_buttons(0); printf("boot pc=%04x frames=%ld\n", gb->pc, frames);
        } else if (sscanf(l, "WARP %d %x %d", &n, &x, &y) == 3) {
            gb_write8(gb, 0xDF01, (uint8_t)n); gb_write8(gb, n ? 0xDF03 : 0xDF02, (uint8_t)x); gb_write8(gb, 0xDF06, (uint8_t)y);
            if (!n && x >= 0x1F) gb_write8(gb, 0xDF2D, 1);
            if (!n) gb->pc = 0x0590;
        } else if (!strncmp(l, "SCENE", 5)) printf("scene %02x pc %04x frames %ld\n", gq_scene_now(), gb->pc, frames);
        else if (sscanf(l, "CLASSES %255s", a) == 1) { FILE *o = fopen(a, "w"); if (o) { gq_color_dump(o); fclose(o); } }
        else if (sscanf(l, "RAM %255s", a) == 1) { FILE *o = fopen(a, "ab"); if (o) { fwrite(gb->wram, 1, 0x2000, o); fclose(o); } }
        else if (!strncmp(l, "MARK", 4)) {
            static uint8_t g[160 * 144]; for (int i = 0; i < 160 * 144; i++) g[i] = pic[i] & 255;
            printf("%08X %08X %u %04x\n", crc32_of(gb->wram, 0x2000), crc32_of(g, sizeof g), gb->cycles, gb->pc);
        }
        else if (sscanf(l, "LOG %255s", a) == 1) flog = fopen(a, "wb");
        else if (sscanf(l, "CALM %d", &x) == 1) gq_calm = x;
        else if (sscanf(l, "DX %d", &x) == 1) { gq_dx_on = x; gq_color_refresh(); }
        else if (sscanf(l, "THINGS %255s", a) == 1) { static FILE *o; if (!o) o = fopen(a, "wb"); if (o) { things(o); fflush(o); } }
        else if (!strncmp(l, "GOD", 3)) printf("god hits %ld backs %ld restarts %ld\n", core_god_hits, core_god_backs, core_god_restarts);
        else if (!strncmp(l, "HASH", 4)) printf("hash %08X %08X\n", crc32_of(((GBPPU *)gb->ppu)->rgb_framebuffer, sizeof pic), crc32_of(gb->wram, 0x2000));
        fflush(stdout);
    }
    return 0;
}
/* --ui "down,ok,shot:file,wait:30": works the real window code from a list */
static char *ui; static int ui_wait;
static void ui_step(void) {
    if (!ui || !*ui) return;
    if (ui_wait > 0) { ui_wait--; return; }
    char t[300]; int n = (int)strcspn(ui, ","); snprintf(t, sizeof t, "%.*s", n, ui); ui += n; if (*ui) ui++;
    static const char *nm[] = {"up", "down", "left", "right", "ok", "back"};
    for (int i = 0; i < 6; i++) if (!strcmp(t, nm[i])) act(i);
    if (!strncmp(t, "wait:", 5)) ui_wait = atoi(t + 5);
    else if (!strncmp(t, "down:", 5) || !strncmp(t, "up:", 3)) { SDL_Event e; float x, y; int d = t[0] == 'd', id = 0; memset(&e, 0, sizeof e); if (sscanf(strchr(t, ':') + 1, "%d:%f:%f", &id, &x, &y) == 3) { e.type = d ? SDL_FINGERDOWN : SDL_FINGERUP; e.tfinger.fingerId = id; e.tfinger.x = x; e.tfinger.y = y; event(&e); } }
    else if (!strcmp(t, "vpad")) printf("virtual controller %d\n", SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER, SDL_CONTROLLER_AXIS_MAX, SDL_CONTROLLER_BUTTON_MAX, 0));
    else if (!strncmp(t, "vb:", 3) || !strncmp(t, "va:", 3)) { int i, v; if (sscanf(t + 3, "%d:%d", &i, &v) == 2) for (int k = 0; k < 8; k++) if (pads[k]) { SDL_Joystick *j = SDL_GameControllerGetJoystick(pads[k]); if (t[1] == 'b') SDL_JoystickSetVirtualButton(j, i, (Uint8)v); else SDL_JoystickSetVirtualAxis(j, i, (Sint16)v); } }
    else if (!strcmp(t, "held")) { int f; unsigned h = held(&f); printf("held %02x%s menu %d row %d\n", h, f ? " fast" : "", menu, row); fflush(stdout); }
    else if (!strcmp(t, "background")) { SDL_Event e; memset(&e, 0, sizeof e); e.type = SDL_APP_WILLENTERBACKGROUND; event(&e); }
    else if (!strcmp(t, "menu")) toggle_menu(); else if (!strcmp(t, "quit")) quit = 1;
    else if (!strncmp(t, "key:", 4)) { SDL_Event e; memset(&e, 0, sizeof e); e.type = SDL_KEYDOWN; e.key.keysym.scancode = SDL_GetScancodeFromName(t + 4); event(&e); }
    else if (!strncmp(t, "pad:", 4)) { SDL_Event e; memset(&e, 0, sizeof e); e.type = SDL_CONTROLLERBUTTONDOWN; e.cbutton.button = (Uint8)atoi(t + 4); event(&e); e.type = SDL_CONTROLLERBUTTONUP; event(&e); }
    else if (!strncmp(t, "shot:", 5)) { int w, h; SDL_GetRendererOutputSize(ren, &w, &h); uint32_t *p = malloc((size_t)w * h * 4); show(); SDL_RenderReadPixels(ren, NULL, SDL_PIXELFORMAT_ARGB8888, p, w * 4); ppm(t + 5, p, w, h); free(p); }
}

int main(int argc, char **argv) {
    const char *v, *script = opt(argc, argv, "--script"), *w = opt(argc, argv, "--wav");
    if (flag(argc, argv, "--version")) { puts(GAME " " GQ_VERSION); return 0; }
    defaults();
    SDL_SetMainReady();
    if ((v = opt(argc, argv, "--window"))) sscanf(v, "%dx%d", &test_w, &test_h);
    if (flag(argc, argv, "--touch")) { touch_on = 1; SDL_SetHint(SDL_HINT_MOUSE_TOUCH_EVENTS, "1"); }      /* the buttons of the screen with the mouse, to try them on a computer */
    if (ANDROID_APP) { SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "0"); SDL_SetHint(SDL_HINT_ACCELEROMETER_AS_JOYSTICK, "0"); }      /* controllers come through Android itself; SDL's own USB way asks for permissions */
    SDL_SetHint(SDL_HINT_TOUCH_MOUSE_EVENTS, "0"); SDL_SetHint(SDL_HINT_ANDROID_TRAP_BACK_BUTTON, "1"); SDL_SetHint(SDL_HINT_ORIENTATIONS, "LandscapeLeft LandscapeRight Portrait PortraitUpsideDown");
    if (SDL_Init(script ? 0 : SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER)) { SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, GAME, SDL_GetError(), NULL); return 1; }
    find_dirs(opt(argc, argv, "--data-dir")); if (!script) cfg_load();
    if ((v = opt(argc, argv, "--rom"))) { rom_ok = core_check_rom(v, rom) == 0; if (rom_ok) snprintf(cfg.rom, sizeof cfg.rom, "%s", v); }
    else find_rom();
    if (!flag(argc, argv, "--no-dx")) find_dx();
    if (w && (wav = fopen(w, "wb"))) { static const char z[44]; fwrite(z, 1, 44, wav); }
    if (script) {
        if (!rom_ok) { fprintf(stderr, "needs --rom\n"); return 2; }
        if ((v = opt(argc, argv, "--color"))) cfg.color = atoi(v);
        cfg.flash = flag(argc, argv, "--reduced-flashing"); cfg.limit = flag(argc, argv, "--no-sprite-limit"); cfg.god = flag(argc, argv, "--god"); if (dx_ok) fprintf(stderr, "DX pictures\n"); apply(); int r = headless(script);
        if (wav) { uint32_t n = (uint32_t)wavn * 4, h[11] = {0x46464952, n + 36, 0x45564157, 0x20746D66, 16, 0x00020001, 44151, 44151 * 4, 0x00100004, 0x61746164, n}; fseek(wav, 0, SEEK_SET); fwrite(h, 4, 11, wav); fclose(wav); }
        return r;
    }
    if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0) sound_open();
    char p[1100]; path_of(p, sizeof p, "gamecontrollerdb.txt"); SDL_GameControllerAddMappingsFromFile(p);
    if (!window_open()) { SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, GAME, SDL_GetError(), NULL); return 1; }
    apply(); pads_scan(); SDL_ShowCursor(cfg.full ? SDL_DISABLE : SDL_ENABLE);
    if ((v = opt(argc, argv, "--ui"))) { ui = SDL_strdup(v); ui_on = 1; }
    state_path(p, sizeof p, 0); struct stat st; has_resume = !stat(p, &st);
    if (!bdir[0]) { char *b = SDL_GetBasePath(); snprintf(bdir, sizeof bdir, "%s", b ? b : "/"); SDL_free(b); }
    open_menu(rom_ok ? M_START : ANDROID_APP ? M_WRONG : M_BROWSE);
    if (rom_ok && cfg.skip) begin(has_resume);      /* the start screen comes back by itself when the ROM is missing */
    double freq = (double)SDL_GetPerformanceFrequency(), next = 0; Uint32 kept = SDL_GetTicks(); int was_menu = 1;
    while (!quit) {
        SDL_Event e; while (SDL_PollEvent(&e)) event(&e);
        ui_clock += 16; menu_repeat(); ui_step();
        SDL_ShowCursor(cfg.full && !menu ? SDL_DISABLE : SDL_ENABLE);
        double now = (double)SDL_GetPerformanceCounter() / freq; int drew = 0;
        if (running && !menu) {
            int fast; unsigned h = held(&fast);
            if (was_menu) { swallow = h; h = 0; next = now; }
            speed_now = fast ? 4.f : cfg.speed / 100.f;
            if (now - next > 0.25) next = now;
            for (int i = 0; i < 12 && next <= now; i++) { core_buttons(h); next += core_frame() / CLOCK / speed_now; take_picture(); drew = 1; }
            sound_flush();
            if (SDL_GetTicks() - kept > 30000) { keep_place(); kept = SDL_GetTicks(); }
        }
        was_menu = menu != 0;
        if (drew || menu || !running) { show(); SDL_RenderPresent(ren); if (menu) SDL_Delay(8); }
        else SDL_Delay(1);
    }
    keep_place(); cfg_save();
    if (dev) SDL_CloseAudioDevice(dev);
    SDL_Quit(); return 0;
}
