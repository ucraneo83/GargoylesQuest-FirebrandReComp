/* Reduced flashing. The game flashes by its palettes: lightning, a boss's end and the like turn the whole picture inside out
 * (background palette $6C and $93 in turn), and a boss that is hit blinks white (sprite palette 1: $00 and its own in turn).
 * With the option on, the turned palette is only shown once it has stayed for a second: a dark room is meant so, a flash is
 * not; and the white of a hit is not shown. The picture itself stays sharp, nothing is blended. The game does not notice.
 * It lowers flashing; it is no medical promise. Our own code, built with Claude, from Anthropic, under the maintainer's supervision. */
#include "color_layer.h"
int gq_calm;
static int turned, white; static uint8_t own = 0x1C;
void gq_calm_frame(uint8_t bgp, uint8_t obp1) {
    turned = bgp == 0x93 ? turned + (turned < 1000) : 0;
    white = obp1 == 0 && (bgp == 0x6C || bgp == 0x93) ? white + (white < 1000) : 0;
    if (obp1) own = obp1;
}
uint8_t gq_calm_bgp(uint8_t v) { return gq_calm && v == 0x93 && turned < 60 ? 0x6C : v; }
uint8_t gq_calm_obp1(uint8_t v) { return gq_calm && v == 0 && white > 0 && white < 60 ? own : v; }
