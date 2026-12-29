/* Reduced flashing: slows a picture that keeps jumping between light and dark. */
#ifndef GQ_FLASH_H
#define GQ_FLASH_H
#include <stdint.h>
void flash_reset(void);
/* cur: 160x144 picture just made; out: what to show. on = 0 copies. Returns 1 while it is holding back. */
int flash_apply(const uint32_t *cur, uint32_t *out, int on);
#endif
