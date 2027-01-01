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
/* --- the ROM inside a zip: found by size and CRC32 in the zip's own list, so its name does not matter --- */
typedef struct { const uint8_t *s; size_t n, at; uint32_t bits; int have, bad; } In;
static int bits(In *i, int n) {
    while (i->have < n) { if (i->at >= i->n) { i->bad = 1; return 0; } i->bits |= (uint32_t)i->s[i->at++] << i->have; i->have += 8; }
    int v = (int)(i->bits & ((1u << n) - 1)); i->bits >>= n; i->have -= n; return v;
}
typedef struct { uint16_t count[16], sym[288]; } Huff;
static int huff_make(Huff *h, const uint8_t *len, int n) {          /* 0 = a sound set of lengths */
    uint16_t at[16]; int left = 1; memset(h->count, 0, sizeof h->count);
    for (int i = 0; i < n; i++) h->count[len[i]]++;
    h->count[0] = 0; for (int i = 1; i < 16; i++) { left = left * 2 - h->count[i]; if (left < 0) return 1; }
    at[1] = 0; for (int i = 1; i < 15; i++) at[i + 1] = (uint16_t)(at[i] + h->count[i]);
    for (int i = 0; i < n; i++) if (len[i]) h->sym[at[len[i]]++] = (uint16_t)i;
    return 0;
}
static int huff_get(In *i, const Huff *h) {
    int code = 0, first = 0, index = 0;
    for (int l = 1; l < 16; l++) { code |= bits(i, 1); int k = h->count[l]; if (i->bad) return -1; if (code - k < first) return h->sym[index + code - first]; index += k; first = (first + k) << 1; code <<= 1; }
    return -1;
}
static size_t inflate_to(const uint8_t *src, size_t n, uint8_t *d, size_t cap) {        /* deflate, RFC 1951; follows puff.c by Mark Adler (zlib licence, THIRD_PARTY_NOTICES.md); the number of bytes made, 0 = damaged or too long */
    static const uint16_t lb[29] = {3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258}, db[30] = {1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577};
    static const uint8_t le[29] = {0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0}, order[19] = {16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15};
    In i = {src, n, 0, 0, 0, 0}; size_t o = 0; int last;
    do {
        last = bits(&i, 1); int type = bits(&i, 2); static Huff L, D; uint8_t len[320] = {0};
        if (i.bad || type == 3) return 0;
        if (type == 0) {
            i.bits = 0; i.have = 0; if (i.at + 4 > n) return 0;
            size_t k = src[i.at] | src[i.at + 1] << 8, inv = src[i.at + 2] | src[i.at + 3] << 8; i.at += 4;
            if ((k ^ inv) != 0xFFFF || i.at + k > n || o + k > cap) return 0;
            memcpy(d + o, src + i.at, k); o += k; i.at += k; continue;
        }
        if (type == 1) { for (int k = 0; k < 288; k++) len[k] = k < 144 ? 8 : k < 256 ? 9 : k < 280 ? 7 : 8; memset(len + 288, 5, 30); huff_make(&L, len, 288); huff_make(&D, len + 288, 30); }
        else {
            int nl = bits(&i, 5) + 257, nd = bits(&i, 5) + 1, nc = bits(&i, 4) + 4, k = 0; uint8_t cl[19] = {0};
            for (int q = 0; q < nc; q++) cl[order[q]] = (uint8_t)bits(&i, 3);
            if (i.bad || nl > 286 || nd > 30 || huff_make(&L, cl, 19)) return 0;
            while (k < nl + nd) {
                int s = huff_get(&i, &L), v = 0, t = 1; if (s < 0) return 0;
                if (s < 16) v = s; else if (s == 16) { if (!k) return 0; v = len[k - 1]; t = 3 + bits(&i, 2); } else t = s == 17 ? 3 + bits(&i, 3) : 11 + bits(&i, 7);
                if (i.bad || k + t > nl + nd) return 0;
                while (t--) len[k++] = (uint8_t)v;
            }
            if (huff_make(&D, len + nl, nd) || huff_make(&L, len, nl)) return 0;
        }
        for (;;) {
            int s = huff_get(&i, &L); if (s < 0) return 0;
            if (s < 256) { if (o >= cap) return 0; d[o++] = (uint8_t)s; continue; }
            if (s == 256) break;
            if (s > 285) return 0;
            size_t k = lb[s - 257] + (size_t)bits(&i, le[s - 257]); int q = huff_get(&i, &D); if (q < 0 || q > 29) return 0;
            size_t back = db[q] + (size_t)bits(&i, q < 4 ? 0 : q / 2 - 1); if (i.bad || back > o || o + k > cap) return 0;
            while (k--) { d[o] = d[o - back]; o++; }
        }
    } while (!last);
    return o;
}
static uint32_t le32(const uint8_t *b) { return b[0] | b[1] << 8 | b[2] << 16 | (uint32_t)b[3] << 24; }
static int zip_rom(FILE *f, uint8_t *out) {              /* 0 = the ROM, 2 = not in there */
    uint8_t *b = NULL, *z = NULL, h[30]; long size, from; size_t n; int r = 2;
    if (fseek(f, 0, SEEK_END) || (size = ftell(f)) < 22) return 2;
    n = size < 65557 ? (size_t)size : 65557; if (!(b = malloc(n)) || fseek(f, size - (long)n, SEEK_SET) || fread(b, 1, n, f) != n) goto end;
    size_t e = n - 22; while (memcmp(b + e, "PK\5\6", 4)) if (!e--) goto end;
    uint32_t dn = le32(b + e + 12), da = le32(b + e + 16); free(b); b = NULL;
    if (dn > 8u << 20 || (uint64_t)da + dn > (uint64_t)size || !(b = malloc(dn + 1)) || fseek(f, (long)da, SEEK_SET) || fread(b, 1, dn, f) != dn) goto end;
    for (size_t p = 0; p + 46 <= dn && !memcmp(b + p, "PK\1\2", 4); p += 46u + (b[p + 28] | b[p + 29] << 8) + (b[p + 30] | b[p + 31] << 8) + (b[p + 32] | b[p + 33] << 8)) {
        uint32_t packed = le32(b + p + 20); int how = b[p + 10] | b[p + 11] << 8;
        if (le32(b + p + 24) != ROM_SIZE || le32(b + p + 16) != ROM_CRC || (how != 0 && how != 8) || b[p + 8] & 1 || packed > 2 * ROM_SIZE) continue;
        from = (long)le32(b + p + 42); if (fseek(f, from, SEEK_SET) || fread(h, 1, 30, f) != 30 || memcmp(h, "PK\3\4", 4)) continue;
        free(z); if (!(z = malloc(packed + 1)) || fseek(f, from + 30 + (h[26] | h[27] << 8) + (h[28] | h[29] << 8), SEEK_SET) || fread(z, 1, packed, f) != packed) continue;
        static uint8_t rom_[ROM_SIZE]; size_t got = how ? inflate_to(z, packed, rom_, ROM_SIZE) : packed == ROM_SIZE ? (memcpy(rom_, z, ROM_SIZE), ROM_SIZE) : 0;
        if (got == ROM_SIZE && crc32_of(rom_, ROM_SIZE) == ROM_CRC) { if (out) memcpy(out, rom_, ROM_SIZE); r = 0; break; }
    }
end: free(b); free(z); return r;
}
int core_check_rom(const char *path, uint8_t *out) {
    static uint8_t buf[ROM_SIZE + 1];
    FILE *f = fopen(path, "rb");
    if (!f) return 1;
    size_t n = fread(buf, 1, sizeof buf, f);
    if (n > 4 && !memcmp(buf, "PK\3\4", 4)) { int r = zip_rom(f, out); fclose(f); return r; }
    fclose(f);
    if (n == 0) return 1;
    if (n != ROM_SIZE || crc32_of(buf, n) != ROM_CRC) return 2;
    if (out) memcpy(out, buf, ROM_SIZE);
    return 0;
}
/* the DX pictures: made in memory from the player's ROM and the list of differences */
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
