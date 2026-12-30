/* The game: the player's ROM run by the gb-recompiled runtime, save states. */
#ifndef GQ_CORE_H
#define GQ_CORE_H
#include <stdint.h>
#include <stddef.h>
#include "gbrt.h"
#include "ppu.h"
#define ROM_SIZE 131072
#define ROM_CRC  0x0030E61Fu
extern GBContext *gb;
extern uint8_t g_joypad_buttons, g_joypad_dpad;
enum { B_A, B_B, B_SELECT, B_START, B_RIGHT, B_LEFT, B_UP, B_DOWN, B_COUNT };
uint32_t crc32_of(const void *p, size_t n);
/* 0 = the right ROM, 1 = cannot be read, 2 = another file */
int  core_check_rom(const char *path, uint8_t *out);
/* the DX image from the public DX patch (.ips) and the ROM, or from a finished DX file (.gbc). 0 = done, 1 = cannot be read, 2 = another build */
int  core_dx(const char *path, const uint8_t *rom);
void core_dx_own(const uint8_t *rom);          /* the same without a file: from the ROM and color/dx_delta.h */
int  core_start(const uint8_t *rom, void (*sample)(GBContext *, int16_t, int16_t));
void core_buttons(unsigned held);          /* bit n = button n */
int  core_step(void);                      /* a few instructions; 1 = a picture is over */
uint32_t core_frame(void);                 /* one picture; returns the clock ticks it took */
/* God mode, for testing: a hit costs no life; where he would die he goes back to the last safe ground. 0 = off, the game untouched */
extern int gq_god; extern long core_god_hits, core_god_backs, core_god_restarts;      /* counted for the tests */
void core_god_clear(void);                 /* forget the safe moments */
int  core_save(const char *path);          /* 1 = done */
int  core_swap_in(const char *tmp, const char *path);      /* the finished file tmp becomes path, in one step; 1 = done */
int  core_load(const char *path);
#endif
