/* Buttons on the screen, for phones and tablets: where they are, which fingers hold them, how they are drawn. */
#ifndef GQ_TOUCH_H
#define GQ_TOUCH_H
#include <SDL.h>
/* w, h: the screen; size: 60 to 140 percent. *area: the part of the screen for the game's picture. */
void touch_layout(int w, int h, int size, SDL_Rect *area, int menu);      /* menu: while a menu is open, sideways, the buttons leave more room in the middle */
/* where the menu goes beside or above the buttons; returns its height in dots of its own, 320 wide. buttons 0: the whole screen. After touch_layout. */
int touch_panel(int w, int h, int buttons, SDL_Rect *p);
int touch_what(int x, int y);         /* what a finger comes down on while a menu is open: 1 A, 2 B, 3 MENU, 0 nothing or the cross */
/* a finger comes down (1), moves (2) or goes (0), at screen dots x, y. Returns 1 when it came down on the menu button. */
int touch_finger(SDL_FingerID id, int what, int x, int y);
void touch_clear(void);
unsigned touch_held(int *fast);       /* bits as in core.h */
void touch_draw(SDL_Renderer *r, int opacity, int menu);      /* menu: only the cross, A, B and MENU */
void touch_reset(void);               /* the graphics were lost: made again at the next drawing */
#endif
