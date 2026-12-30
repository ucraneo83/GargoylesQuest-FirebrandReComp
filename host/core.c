#include "core.h"
#include "color_layer.h"
#include "dx_delta.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
uint8_t g_joypad_buttons = 0xFF, g_joypad_dpad = 0xFF;
GBContext *gb;
extern uint32_t gq_off;
size_t gb_audio_state_size(void);
static uint8_t romcopy[ROM_SIZE];
static void (*on_sample)(GBContext *, int16_t, int16_t);

uint32_t crc32_of(const void *p, size_t n) {
    const uint8_t *b = p; uint32_t c = ~0u;
    while (n--) { c ^= *b++; for (int i = 0; i < 8; i++) c = c >> 1 ^ (0xEDB88320u & (0u - (c & 1))); }
    return ~c;
}
int core_check_rom(const char *path, uint8_t *out) {
    static uint8_t buf[ROM_SIZE + 1];
    FILE *f = fopen(path, "rb");
    if (!f) return 1;
    size_t n = fread(buf, 1, sizeof buf, f); fclose(f);
    if (n == 0) return 1;
    if (n != ROM_SIZE || crc32_of(buf, n) != ROM_CRC) return 2;
    if (out) memcpy(out, buf, ROM_SIZE);
    return 0;
}
int core_dx(const char *path, const uint8_t *rom) {
    static uint8_t f[GQ_DX_SIZE + 1], out[GQ_DX_SIZE], image[GQ_DX_SIZE]; size_t n, p = 5, end = ROM_SIZE;
    FILE *h = fopen(path, "rb");
    if (!h) return 1;
    n = fread(f, 1, sizeof f, h); fclose(h);
    if (n == GQ_DX_SIZE) memcpy(out, f, n);
    else {
        if (n < 8 || memcmp(f, "PATCH", 5)) return 2;
        memset(out, 0, sizeof out); memcpy(out, rom, ROM_SIZE);
        while (p + 3 <= n && memcmp(f + p, "EOF", 3)) {
            if (p + 5 > n) return 2;
            size_t at = (size_t)f[p] << 16 | f[p + 1] << 8 | f[p + 2], len = (size_t)f[p + 3] << 8 | f[p + 4]; p += 5;
            if (len) { if (p + len > n || at + len > sizeof out) return 2; memcpy(out + at, f + p, len); p += len; }
            else { if (p + 3 > n) return 2; len = (size_t)f[p] << 8 | f[p + 1]; if (at + len > sizeof out) return 2; memset(out + at, f[p + 2], len); p += 3; }
            if (at + len > end) end = at + len;
        }
        if (end != GQ_DX_SIZE) return 2;
    }
    static const uint32_t known[] = GQ_DX_BUILDS; uint32_t crc = crc32_of(out, GQ_DX_SIZE); size_t k = 0;
    while (k < sizeof known / sizeof *known && known[k] != crc) k++;
    if (k == sizeof known / sizeof *known) return 2;
    memcpy(image, out, sizeof image); gq_dx_set(image); return 0;
}
/* the DX pictures without a file: made in memory from the player's ROM and the list of differences */
void core_dx_own(const uint8_t *rom) {
    static uint8_t image[GQ_DX_SIZE]; const uint8_t *q = GQ_DELTA_DATA; memcpy(image, rom, ROM_SIZE);
    for (size_t i = 0; i < sizeof GQ_DELTA / sizeof *GQ_DELTA; q += GQ_DELTA[i].n, i++)
        for (int k = 0; k < GQ_DELTA[i].n; k++) image[GQ_DELTA[i].at + k] = GQ_DELTA[i].tile == 0xFFFF ? q[k] : q[k] ^ rom[GQ_DELTA[i].tile * 16 + k];
    gq_dx_set(image);
}
int core_start(const uint8_t *rom, void (*sample)(GBContext *, int16_t, int16_t)) {
    if (rom != romcopy) memcpy(romcopy, rom, ROM_SIZE);
    if (sample) on_sample = sample;
    if (gb) gb_context_destroy(gb);
    GBConfig c; memset(&c, 0, sizeof c); c.model = GB_MODEL_DMG; c.enable_audio = true; c.speed_percent = 100;
    gb = gb_context_create(&c);
    if (!gb) return 0;
    GBPlatformCallbacks cb; memset(&cb, 0, sizeof cb); cb.on_audio_sample = on_sample;
    gb_set_platform_callbacks(gb, &cb);
    gq_color_reset(); gq_off = 0; core_god_clear();
    GBPPU *p = gb->ppu; p->ly = 0; p->mode = PPU_MODE_OAM; p->mode_cycles = 0; gb->div_counter = 0;
    return gb_context_load_rom(gb, romcopy, ROM_SIZE);
}
void core_buttons(unsigned held) {
    if ((held >> B_LEFT & 1) && (held >> B_RIGHT & 1)) held &= ~(1u << B_LEFT | 1u << B_RIGHT);   /* not possible on a real pad */
    if ((held >> B_UP & 1) && (held >> B_DOWN & 1)) held &= ~(1u << B_UP | 1u << B_DOWN);
    g_joypad_buttons = (uint8_t)~(held & 15); g_joypad_dpad = (uint8_t)~(held >> 4 & 15);
}
/* like gb_run_frame, but a picture also passes while the screen is off (70224 ticks each, counted in ppu.c) */
void gb_handle_interrupts(GBContext *ctx);
int core_step(void) {
    gb_handle_interrupts(gb);
    if (gb->halted && (gb->io[0x0F] & gb->io[0x80] & 0x1F)) gb->halted = 0;
    gb->stopped = 0;
    if (gb->halted) gb_tick(gb, 4); else gb_step(gb);
    return gb->frame_done;
}
static void god_frame(void);
uint32_t core_frame(void) {
    uint32_t t = gb->cycles;
    gb_reset_frame(gb);
    while (!core_step()) {}
    gb->stopped = 0; t = gb->cycles - t;
    if (gq_god) god_frame();
    return t;
}

/* --- save states: the machine as it is in memory. Pointers are written as 0 and kept when loading. */
typedef struct { char magic[8]; uint32_t version, ctx, ppu, apu, color, crc, reserved[2]; } Head;
#define PARTS(X) X(gb->wram, 0x8000) X(gb->vram, 0x4000) X(gb->oam, 0xA0) X(gb->hram, 0x7F) X(gb->io, 0x81) \
                 X(gb->ppu, sizeof(GBPPU)) X(gb->apu, gb_audio_state_size())
static void ptrs(GBContext *to, const GBContext *from) {
    to->rom = from->rom; to->rom_size = from->rom_size; to->eram = from->eram; to->eram_size = from->eram_size;
    to->wram = from->wram; to->vram = from->vram; to->oam = from->oam; to->hram = from->hram; to->io = from->io;
    to->ppu = from->ppu; to->apu = from->apu; to->timer = from->timer; to->serial = from->serial; to->joypad = from->joypad;
    to->platform = from->platform; to->callbacks = from->callbacks; to->trace_file = from->trace_file;
    to->trace_entries_enabled = from->trace_entries_enabled;
}
static size_t total(void) {
    size_t n = sizeof(Head) + sizeof(GBContext) + gq_color_state_size();
#define X(p, s) n += (s);
    PARTS(X)
#undef X
    return n;
}
static Head head(void) {
    Head h; memset(&h, 0, sizeof h); memcpy(h.magic, "GQ1STATE", 8); h.version = 1; h.ctx = sizeof(GBContext);
    h.ppu = sizeof(GBPPU); h.apu = (uint32_t)gb_audio_state_size(); h.color = (uint32_t)gq_color_state_size(); return h;
}
static void put(uint8_t *q) {
    static const GBContext none; GBContext c; memcpy(&c, gb, sizeof c); ptrs(&c, &none);
    memcpy(q, &c, sizeof c); q += sizeof c;
#define X(p, s) memcpy(q, p, s); q += (s);
    PARTS(X)
#undef X
    gq_color_state_get(q);
}
static void get(const uint8_t *q) {
    GBContext keep; memcpy(&keep, gb, sizeof keep);
    memcpy(gb, q, sizeof *gb); q += sizeof *gb; ptrs(gb, &keep);
#define X(p, s) memcpy(p, q, s); q += (s);
    PARTS(X)
#undef X
    gq_color_state_set(q);
}
/* a finished new file takes the old one's place in one step: there is no moment without either */
int core_swap_in(const char *tmp, const char *path) {
#ifdef _WIN32
    return MoveFileExA(tmp, path, MOVEFILE_REPLACE_EXISTING) != 0;
#else
    return rename(tmp, path) == 0;
#endif
}
int core_save(const char *path) {
    size_t n = total(); uint8_t *b = calloc(1, n);
    if (!b) return 0;
    put(b + sizeof(Head));
    Head h = head(); h.crc = crc32_of(b + sizeof h, n - sizeof h); memcpy(b, &h, sizeof h);
    char tmp[1100]; snprintf(tmp, sizeof tmp, "%s.new", path);      /* written aside first: a cut never spoils the old one */
    FILE *f = fopen(tmp, "wb"); int ok = 0;
    if (f) { ok = fwrite(b, 1, n, f) == n; ok &= fclose(f) == 0; }
    free(b);
    if (!ok) { remove(tmp); return 0; }
    return core_swap_in(tmp, path);
}
int core_load(const char *path) {
    size_t n = total(); uint8_t *b = malloc(n + 1); Head h, w = head(); int ok = 0;
    FILE *f = b ? fopen(path, "rb") : NULL;
    if (f) {
        ok = fread(b, 1, n + 1, f) == n; fclose(f);
        if (ok) { memcpy(&h, b, sizeof h); w.crc = h.crc; ok = !memcmp(&h, &w, sizeof h) && crc32_of(b + sizeof h, n - sizeof h) == h.crc; }
    }
    if (ok) { get(b + sizeof(Head)); core_god_clear(); }
    free(b); return ok;
}

/* --- God mode (testing). In the game: 1:6E22 takes C (the hit) from his life; 0:2524 (life gone) and 0:2558 (fallen, crushed) begin
   his death; 0:255B takes one of his lives. Safe moments: the whole machine in memory while he stands on the ground in a stage. */
int gq_god; long core_god_hits, core_god_backs, core_god_restarts;
#define SAFE 8
static uint8_t *safe[SAFE]; static int safe_n; static long now, safe_at, back_at; static int died, let_go, stage = -1;
void core_god_clear(void) { safe_n = 0; died = let_go = 0; stage = -1; }
/* before each instruction, only while the mode is on; 1 = stop here, this picture ends */
int gq_god_at(GBContext *c) {
    if (c->pc == 0x6E22 && c->rom_bank == 1) { c->c = 0; core_god_hits++; }
    else if (c->pc == 0x255B) { c->f_z = c->a == 0; c->f_n = 1; c->f_h = 0; c->f_c = 0; c->pc = 0x255D; }      /* SUB 1 without taking it */
    else if (c->pc == 0x2524 || c->pc == 0x2558) {
        if (let_go) { let_go = c->pc == 0x2524; return 0; }          /* no safe moment: he begins the stage again, no life lost (2524 comes to 2558) */
        died = 1; c->frame_done = 1; c->stopped = 1; return 1;
    }
    return 0;
}
static void god_frame(void) {
    const uint8_t *w = gb->wram, *o = w + 0x200; now++;
    if (died) {
        died = 0;
        if (safe_n && now - back_at < 180) safe_n--;                 /* it was not safe there: one moment further back */
        if (safe_n && now - safe_at < 40 && safe_n > 1) safe_n--;    /* hardly before the fall */
        if (!safe_n) { let_go = 1; core_god_restarts++; return; }
        core_god_backs++;
        get(safe[safe_n - 1]); back_at = safe_at = now; return;
    }
    int at = w[0x1F02] | (w[0x1F01] & 3) << 8;
    if (at != stage) { stage = at; safe_n = 0; }
    if (now - safe_at < 60 || (w[0x1F01] & 3) != 2 || (o[0] & 0x89) != 1 || !o[0x0A] || o[0x0A] > 9 || o[0x0E] > 3) return;
    if (safe_n == SAFE) { uint8_t *f = safe[0]; memmove(safe, safe + 1, sizeof safe - sizeof *safe); safe[SAFE - 1] = f; safe_n--; }
    if (!safe[safe_n] && !(safe[safe_n] = malloc(total()))) return;
    put(safe[safe_n++]); safe_at = now;
}
