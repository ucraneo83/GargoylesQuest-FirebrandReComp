/* Colours of Gargoyle's Quest DX, applied natively to the original Game Boy game.
 *
 * Every byte the game copies is followed from the ROM to video memory, so each tile on the
 * screen is known by its ROM address; the DX project's tables say which palette it has.
 * Palettes, classes and the rules for scenes, fades and letters come from Gargoyle's Quest DX
 * (MIT). No game data is in here: everything is looked up in the player's own ROM while it runs.
 */
#ifndef GQ_COLOR_LAYER_H
#define GQ_COLOR_LAYER_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include "gbrt.h"
#ifdef __cplusplus
extern "C" {
#endif
extern int gq_color_on;       /* 1: DX colours, 0: the runtime's four shades */
extern int gq_no_sprite_limit;/* 1: more than ten sprites on a line are drawn */
extern uint32_t gq_src;       /* ROM offset + 1 of the byte last read, 0 = unknown */

void gq_color_reset(void);
void gq_note_read(GBContext *ctx, uint16_t addr);
void gq_note_write(GBContext *ctx, uint16_t addr);
extern int gq_god; int gq_god_at(GBContext *ctx);   /* host/core.c */
void gq_on_scene_load(GBContext *ctx);              /* at ROM $195B */
void gq_line_begin(GBContext *ctx, uint8_t scx, uint8_t scy);
uint32_t gq_color_bg(GBContext *ctx, int slot, uint8_t raw, uint8_t bgp, int window, int wx, int wy);
uint32_t gq_color_obj(GBContext *ctx, int slot, uint8_t raw, uint8_t obp0, uint8_t obp1, int number);
/* DX's redrawn tiles, from the player's own DX image (original ROM + public DX patch); NULL = none */
#define GQ_DX_SIZE 262144
void gq_dx_set(const uint8_t *image);
int gq_sand(int tile, int x, int y);
int gq_behind(GBContext *ctx, int map, int col, int row, int x, int y);
uint32_t gq_tile_from(int slot);      /* for tests: ROM address + 1 */
/* reduced flashing (host/flash.c): the palettes as they are drawn, while the game swaps them to and fro */
extern int gq_calm;
void gq_calm_frame(uint8_t bgp, uint8_t obp1);      /* when the first line of a picture begins */
uint8_t gq_calm_bgp(uint8_t v);
uint8_t gq_calm_obp1(uint8_t v);
extern int gq_dx_on;          /* 1: the redrawn tiles are used, when there are any */
int gq_dx_active(void);
void gq_color_refresh(void);
void gq_tile_row(GBContext *ctx, int slot, int obj, int row, uint8_t *lo, uint8_t *hi);
int gq_wing_behind(GBContext *ctx, int slot);       /* tile of the wing that belongs behind this arm, or 0 */
void gq_wing_row(int tile, int row, uint8_t *lo, uint8_t *hi);
uint32_t gq_wing_color(uint8_t raw, uint8_t obp0);
void gq_order_at(GBContext *ctx);                   /* ROM 2:$69c4 to $6a1f: the game makes its list of sprites */
void gq_on_dma(GBContext *ctx);                     /* the list goes to the sprite memory */
const uint8_t *gq_draw_order(void);                 /* the 40 sprites in DX's order, or NULL: as the game has them */
int gq_scene_now(void);
void gq_color_dump(FILE *f);
size_t gq_color_state_size(void);
void gq_color_state_get(void *out);
void gq_color_state_set(const void *in);
#ifdef __cplusplus
}
#endif
#endif
