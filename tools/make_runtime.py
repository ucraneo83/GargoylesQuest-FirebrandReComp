#!/usr/bin/env python3
"""Makes runtime/ from the pinned gb-recompiled (MIT): the few files the program needs, with our changes.
usage: make_runtime.py PATH_TO_GB_RECOMPILED"""
import subprocess, sys, os
G = sys.argv[1]; H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime")
os.makedirs(H, exist_ok=True)
get = lambda p: subprocess.run(["git", "-C", G, "show", "HEAD:" + p], check=True, capture_output=True).stdout.decode()
F = {os.path.basename(p): get(p) for p in ["runtime/src/gbrt.c", "runtime/src/ppu.c", "runtime/src/audio.c", "runtime/src/interpreter.c",
     "runtime/src/hwtrace.c", "runtime/include/gbrt.h", "runtime/include/ppu.h", "runtime/include/audio.h",
     "runtime/include/gbrt_debug.h", "runtime/include/hwtrace.h", "runtime/include/platform_sdl.h", "LICENSE"]}
def sub(f, a, b, n=1):
    assert F[f].count(a) == n, (f, a, F[f].count(a)); F[f] = F[f].replace(a, b)
inc = '#include "gbrt.h"\n'
# --- memory: follow each byte from the ROM to video memory
F["gbrt.c"] = F["gbrt.c"].replace(inc, inc + '#include "color_layer.h"   /* GQ */\n', 1)
sub("gbrt.c", "uint8_t gb_read8(GBContext* ctx, uint16_t addr) {\n", "uint8_t gb_read8(GBContext* ctx, uint16_t addr) {\n    gq_note_read(ctx, addr);   /* GQ */\n")
sub("gbrt.c", "void gb_write8(GBContext* ctx, uint16_t addr, uint8_t value) {\n", "void gb_write8(GBContext* ctx, uint16_t addr, uint8_t value) {\n    gq_note_write(ctx, addr);  /* GQ */\n")
sub("gbrt.c", "if (sram_blocked++ < 20) {", "if (0 && sram_blocked++ < 20) {   /* GQ: this game clears RAM it does not have */")
# --- interpreter: reading the program itself is not a copy; arithmetic ends one; the scene hook
F["interpreter.c"] = F["interpreter.c"].replace(inc, inc + '#include "color_layer.h"   /* GQ */\n', 1)
sub("interpreter.c", "#define READ8(ctx) gb_read8(ctx, ctx->pc++)\n#define READ16(ctx) (ctx->pc += 2, gb_read16(ctx, ctx->pc - 2))\n",
"""/* GQ: the clock moves with every access to memory, as in the machine, not after the instruction */
static uint32_t gq_done;
static void gq_t(GBContext* ctx) { gb_tick(ctx, 4); gq_done += 4; }
static uint8_t gq_rd(GBContext* ctx, uint16_t a) { gq_t(ctx); return gb_read8(ctx, a); }
static void gq_wr(GBContext* ctx, uint16_t a, uint8_t v) { gq_t(ctx); gb_write8(ctx, a, v); }
static void gq_rest(GBContext* ctx, uint32_t n) { if (n > gq_done) gb_tick(ctx, n - gq_done); gq_done = 0; }
static void gq_push(GBContext* ctx, uint16_t v) { gq_t(ctx); gq_wr(ctx, --ctx->sp, v >> 8); gq_wr(ctx, --ctx->sp, v & 0xFF); }
static uint16_t gq_pop(GBContext* ctx) { uint16_t l = gq_rd(ctx, ctx->sp++); return (uint16_t)(l | gq_rd(ctx, ctx->sp++) << 8); }
static void gq_rst(GBContext* ctx, uint8_t v) { gq_push(ctx, ctx->pc); ctx->pc = v; }
/* GQ: fetches keep the origin of the data byte in flight */
static uint8_t gq_fetch8(GBContext* ctx) { uint32_t k = gq_src; uint8_t v = gq_rd(ctx, ctx->pc++); gq_src = k; return v; }
static uint16_t gq_fetch16(GBContext* ctx) { uint16_t l = gq_fetch8(ctx); return (uint16_t)(l | gq_fetch8(ctx) << 8); }
#define READ8(ctx) gq_fetch8(ctx)
#define READ16(ctx) gq_fetch16(ctx)
""")
sub("interpreter.c", "        uint8_t opcode;\n", "        if (ctx->pc == 0x195B) gq_on_scene_load(ctx);   /* GQ */\n        if (gq_god && gq_god_at(ctx)) break;   /* GQ */\n        if (ctx->pc >= 0x69C4 && ctx->pc <= 0x6A1F && ctx->rom_bank == 2) gq_order_at(ctx);   /* GQ */\n\n        uint8_t opcode;\n")
sub("interpreter.c", "        switch (opcode) {\n", """        /* GQ: a computed value has no origin (compares and AND A / OR A keep it) */
        if ((opcode >= 0x80 && opcode < 0xB8 && opcode != 0xA7 && opcode != 0xB7) || opcode == 0x3E || opcode == 0x36 ||
            opcode == 0x3C || opcode == 0x3D || opcode == 0x2F || opcode == 0xE6 || opcode == 0xF6 || opcode == 0xC6) gq_src = 0;
        switch (opcode) {
""")
# accesses inside the instructions go through the timed functions above
t = F["interpreter.c"]; k = t.index("static uint8_t get_reg8("); m = t.index("void gb_interpret(GBContext* ctx, uint16_t addr) {"); q = t.index("            case 0x00: /* NOP */")
timed = lambda x: x.replace("gb_read8(", "gq_rd(").replace("gb_write8(", "gq_wr(").replace("gb_push16(", "gq_push(").replace("gb_pop16(", "gq_pop(").replace("gb_rst(", "gq_rst(").replace("gb_tick(", "gq_rest(")
t = t[:k] + timed(t[k:m]) + t[m:q] + timed(t[q:]); F["interpreter.c"] = t
sub("interpreter.c", "(gq_rd(ctx, 0xFFFF) & gq_rd(ctx, 0xFF0F) & 0x1F)", "(ctx->io[0x80] & ctx->io[0x0F] & 0x1F)")
sub("interpreter.c", "gb_write16(ctx, addr, ctx->sp);", "gq_wr(ctx, addr, ctx->sp & 0xFF); gq_wr(ctx, addr + 1, ctx->sp >> 8);")
sub("interpreter.c", "        uint8_t opcode;\n", "        if (ctx->ime_pending) { ctx->ime_pending = 0; ctx->ime = 1; }   /* GQ: EI counts from the instruction after the next */\n        uint8_t opcode;\n")
sub("gbrt.c", "    if (ctx->ime_pending) { ctx->ime = 1; ctx->ime_pending = 0; }\n", "")
# the screen: switched on it begins with a whole line 0; a line is drawn when its drawing begins
sub("gbrt.c", "        ctx->bc = 0x0000;\n        ctx->de = 0xFF56;\n        ctx->hl = 0x000D;\n", """        ctx->bc = dmg ? 0x0013 : 0x0000;   /* GQ: the DMG's own values */
        ctx->de = dmg ? 0x00D8 : 0xFF56;
        ctx->hl = dmg ? 0x014D : 0x000D;
""")
sub("interpreter.c", "    while (!ctx->stopped) {\n        instructions_executed++;\n", """    while (!ctx->stopped) {
        /* GQ: an interrupt let through by the last instruction (a write to FF0F or FFFF, RETI) comes before the next one */
        if (ctx->ime && (ctx->io[0x0F] & ctx->io[0x80] & 0x1F)) break;
        instructions_executed++;
""")
sub("ppu.c", "            ppu->lcdc = value;\n            break;", """            if (!(ppu->lcdc & LCDC_LCD_ENABLE) && (value & LCDC_LCD_ENABLE)) {   /* GQ */
                ppu->ly = 0; ppu->window_line = 0; ppu->window_triggered = false; ppu->mode = PPU_MODE_OAM; ppu->mode_cycles = 4;
                ppu->lcdc = value; update_stat(ppu, ctx); check_stat_interrupt(ppu, ctx);
            }
            ppu->lcdc = value;
            break;""")
sub("ppu.c", "                ppu->mode = PPU_MODE_DRAW;\n", "                ppu->mode = PPU_MODE_DRAW;\n                ppu_render_scanline(ppu, ctx);   /* GQ: moved here */\n")
sub("ppu.c", "                /* Render the scanline */\n                ppu_render_scanline(ppu, ctx);\n", "")
# the DMA routine in high RAM runs as it is, with its real waiting time
sub("interpreter.c", "             if (op == 0xE0 && gb_read8(ctx, ctx->pc + 1) == 0x46) {", "             if (0 && op == 0xE0) {   /* GQ: no shortcut, the routine runs with its real waiting time */")
# --- picture
F["ppu.c"] = F["ppu.c"].replace('#include "ppu.h"\n', '#include "ppu.h"\n#include "color_layer.h"   /* GQ */\n', 1)
sub("ppu.c", """                ppu->rgb_framebuffer[fb_base + x] = cgb_palette_color(ppu->bg_palette_ram, 0, 0);
            }
""", """                ppu->rgb_framebuffer[fb_base + x] = cgb_palette_color(ppu->bg_palette_ram, 0, 0);
            } else {
                ppu->rgb_framebuffer[fb_base + x] = 0xFFFFFFFFu;   /* GQ */
            }
""")
sub("ppu.c", """            ppu->framebuffer[fb_base + x] = apply_palette(color, ppu->bgp);
""", """            ppu->framebuffer[fb_base + x] = apply_palette(color, ppu->bgp);
            if (gq_color_on)   /* GQ */
                ppu->rgb_framebuffer[fb_base + x] = gq_color_bg(ctx, (tile_addr & 0x1FFF) / 16, color, ppu->bgp, in_window, x, scanline);
""")
sub("ppu.c", """                ppu->framebuffer[fb_base + screen_x] = apply_palette(color, palette);
""", """                ppu->framebuffer[fb_base + screen_x] = apply_palette(color, palette);
                if (gq_color_on)   /* GQ */
                    ppu->rgb_framebuffer[fb_base + screen_x] = gq_color_obj(ctx, tile_idx + (line >= 8 ? 1 : 0), color, ppu->obp0, ppu->obp1, sprites[i]);
""")
sub("ppu.c", "    int sprites[10];\n\n    for (int i = 0; i < 40 && sprite_count < 10; i++) {", "    int sprites[40];\n    int most = gq_no_sprite_limit ? 40 : 10;   /* GQ */\n\n    for (int i = 0; i < 40 && sprite_count < most; i++) {")
sub("ppu.c", "    /* Render sprites in reverse order", """    /* GQ: on this Game Boy the sprite further left is in front, then the lower number */
    if (!ppu->cgb_mode && !gq_dx_active())
        for (int i = 1; i < sprite_count; i++)
            for (int j = i; j > 0 && ctx->oam[sprites[j] * 4 + 1] < ctx->oam[sprites[j - 1] * 4 + 1]; j--) {
                int t = sprites[j]; sprites[j] = sprites[j - 1]; sprites[j - 1] = t;
            }
    /* GQ: the wing behind his arm, behind all other sprites */
    if (gq_dx_active() && sprite_height == 8)
        for (int i = sprite_count - 1; i >= 0; i--) {
            OAMEntry* sprite = (OAMEntry*)(ctx->oam + sprites[i] * 4);
            int w = gq_wing_behind(ctx, sprite->tile), row = scanline - (sprite->y - 16); uint8_t lo, hi;
            if (!w) continue;
            gq_wing_row(w, sprite->flags & OAM_FLIP_Y ? 7 - row : row, &lo, &hi);
            for (int px = 0; px < 8; px++) {
                int sx = sprite->x - 8 + px, bit = sprite->flags & OAM_FLIP_X ? px : 7 - px, c = (lo >> bit & 1) | (hi >> bit & 1) << 1;
                if (!c || sx < 0 || sx >= GB_SCREEN_WIDTH || ((sprite->flags & OAM_PRIORITY) && bg_prio && bg_prio[sx] & 3)) continue;
                ppu->rgb_framebuffer[fb_base + sx] = gq_wing_color((uint8_t)c, ppu->obp0);
            }
        }

    /* Render sprites in reverse order""")
sub("ppu.c", "    memset(bg_prio, 0, sizeof(bg_prio));\n\n    render_bg", "    memset(bg_prio, 0, sizeof(bg_prio));\n    if (gq_color_on) gq_line_begin(ctx, ppu->scx, ppu->scy);   /* GQ */\n\n    render_bg")
sub("ppu.c", "    for (int i = 0; i < GB_FRAMEBUFFER_SIZE; i++) {\n        ppu->rgb_framebuffer[i] = dmg_palette[ppu", "    if (gq_color_on) return;   /* GQ */\n    for (int i = 0; i < GB_FRAMEBUFFER_SIZE; i++) {\n        ppu->rgb_framebuffer[i] = dmg_palette[ppu")
sub("ppu.c", "void ppu_tick(GBPPU* ppu, GBContext* ctx, uint32_t cycles) {\n    if (!(ppu->lcdc & LCDC_LCD_ENABLE)) {\n", """/* GQ: pictures also pass while the screen is off, 70224 ticks each, counted from switching off */
uint32_t gq_off;

void ppu_tick(GBPPU* ppu, GBContext* ctx, uint32_t cycles) {
    if (!(ppu->lcdc & LCDC_LCD_ENABLE)) {
        gq_off += cycles; if (gq_off >= 70224) { gq_off -= 70224; ctx->frame_done = 1; }
""")
sub("ppu.c", "                /* Clear frame ready to avoid stale frame rendering */\n", """                gq_off = 0;
                /* GQ: a screen that is off is white */
                for (int i = 0; i < GB_FRAMEBUFFER_SIZE; i++) { ppu->framebuffer[i] = 0; ppu->rgb_framebuffer[i] = 0xFFFFFFFFu; }
                /* Clear frame ready to avoid stale frame rendering */
""")
sub("ppu.c", "        uint8_t bit = 7 - pixel_x;\n", "        if (gq_color_on && !(in_window && tile_addr >= 0x9000)) gq_tile_row(ctx, (tile_addr & 0x1FFF) / 16, 0, pixel_y, &lo, &hi);   /* GQ */\n\n        uint8_t bit = 7 - pixel_x;\n")
sub("ppu.c", "        bool behind_bg = (sprite->flags & OAM_PRIORITY);\n", "        if (gq_color_on) gq_tile_row(ctx, tile_idx + (line >= 8 ? 1 : 0), 1, line & 7, &lo, &hi);   /* GQ */\n\n        bool behind_bg = (sprite->flags & OAM_PRIORITY);\n")
sub("ppu.c", "        /* Read tile index from VRAM bank 0 */\n", "        if (gq_color_on && !in_window) map_offset = (uint16_t)(0x8000 + gq_behind(ctx, tilemap_addr & 0x1FFF, tile_col, tile_row, map_x & 15, map_y & 15));   /* GQ */\n\n        /* Read tile index from VRAM bank 0 */\n")
sub("ppu.c", "        uint8_t tile_idx = vram_read_bank(ctx, map_offset, 0);\n", "        uint8_t tile_idx = vram_read_bank(ctx, map_offset, 0);\n        if (gq_color_on && !in_window && (tile_idx & 0xFC) == 0x1C) tile_idx = (uint8_t)gq_sand(tile_idx, x, scanline);   /* GQ */\n")
sub("audio.c", "typedef struct GBAudio {", "/* GQ: size of the state, for save states */\ntypedef struct GBAudio {")
F["audio.c"] += "\n/* GQ */\nsize_t gb_audio_state_size(void) { return sizeof(GBAudio); }\n"
sub("ppu.c", "    /* Find sprites on this scanline (max 10) */\n", """    /* GQ: a sprite in front claims its dots even where the scenery hides it, so no other sprite shows there */
    uint8_t under[GB_SCREEN_WIDTH]; uint32_t under_rgb[GB_SCREEN_WIDTH];
    memcpy(under, ppu->framebuffer + fb_base, sizeof under); memcpy(under_rgb, ppu->rgb_framebuffer + fb_base, sizeof under_rgb);

    /* Find sprites on this scanline (max 10) */
""")
sub("ppu.c", "                if (behind_bg && (bg_raw & 0x03) != 0) continue;\n", """                if (behind_bg && (bg_raw & 0x03) != 0) {   /* GQ */
                    ppu->framebuffer[fb_base + screen_x] = under[screen_x]; ppu->rgb_framebuffer[fb_base + screen_x] = under_rgb[screen_x]; continue;
                }
""")
sub("ppu.c", """    for (int i = 0; i < 40 && sprite_count < most; i++) {
        OAMEntry* sprite""", """    const uint8_t *order = gq_draw_order();   /* GQ: with the DX pictures, one fixed order */
    for (int k = 0; k < 40 && sprite_count < most; k++) {
        int i = order ? order[k] : k;
        OAMEntry* sprite""")
sub("ppu.c", "ppu->framebuffer[fb_base + x] = apply_palette(color, ppu->bgp);", "ppu->framebuffer[fb_base + x] = apply_palette(color, gq_calm_bgp(ppu->bgp));")
sub("ppu.c", "color, ppu->bgp, in_window, x, scanline);", "color, gq_calm_bgp(ppu->bgp), in_window, x, scanline);")
sub("ppu.c", "(sprite->flags & OAM_PALETTE) ? ppu->obp1 : ppu->obp0;", "(sprite->flags & OAM_PALETTE) ? gq_calm_obp1(ppu->obp1) : ppu->obp0;")
sub("ppu.c", "color, ppu->obp0, ppu->obp1, sprites[i]);", "color, ppu->obp0, gq_calm_obp1(ppu->obp1), sprites[i]);")
sub("ppu.c", "    if (gq_color_on) gq_line_begin(", "    if (ppu->ly == 0) gq_calm_frame(ppu->bgp, ppu->obp1);   /* GQ */\n    if (gq_color_on) gq_line_begin(")
sub("gbrt.c", "             ctx->dma.source_high = value;\n", "             gq_on_dma(ctx);   /* GQ */\n             ctx->dma.source_high = value;\n")
# bank lines that a smaller cartridge does not have are not connected (found by the Final Fantasy Legend recomp; this game does not use it)
sub("gbrt.c", "        uint32_t rom_addr = ((uint32_t)ctx->rom_bank * 0x4000) + (addr - 0x4000);\n", "        uint32_t rom_addr = (((uint32_t)ctx->rom_bank * 0x4000) + (addr - 0x4000)) % ctx->rom_size;   /* GQ */\n")
sub("gbrt.c", "ctx->rom[(ctx->rom_bank * 0x4000) + (src_addr - 0x4000)]", "ctx->rom[((ctx->rom_bank * 0x4000) + (src_addr - 0x4000)) % ctx->rom_size]")
for n, t in F.items(): open(os.path.join(H, "LICENSE-gb-recompiled.txt" if n == "LICENSE" else n), "w").write(t)
print("runtime/ written:", ", ".join(sorted(F)))
