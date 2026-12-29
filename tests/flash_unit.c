/* The reduced flashing filter without the game: flicker at 3 to 30 a second, a cut, a fade, a scrolling pattern. */
#include "flash.h"
#include <stdio.h>
#include <string.h>
#define N (160*144)
static uint32_t in[N], out[N];
static void fill(int v){ for(int i=0;i<N;i++) in[i]=0xFF000000u|(uint32_t)v*0x010101u; }
static int lum(void){ return out[0]&255; }
int main(void){
    int bad=0;
    for(int half=1; half<=10; half++){            /* pictures light, then as many dark */
        for(int on=0; on<2; on++){
            flash_reset(); int lo=255,hi=0; fill(0); for(int i=0;i<30;i++) flash_apply(in,out,on);
            for(int i=0;i<600;i++){ fill(i/half&1?0:255); flash_apply(in,out,on); if(i>300){ if(lum()<lo)lo=lum(); if(lum()>hi)hi=lum(); } }
            int swing=hi-lo; if(on ? swing>25 : swing!=255) bad=1;
            printf("%4.1f a second, option %s: swing %d of 255\n",60.0/(2*half),on?"on ":"off",swing);
        }
    }
    flash_reset(); fill(0); for(int i=0;i<60;i++) flash_apply(in,out,1); fill(255); flash_apply(in,out,1); if(lum()!=255){bad=1;puts("FAIL a single cut is changed");}
    for(int i=0;i<60;i++) flash_apply(in,out,1); fill(0); flash_apply(in,out,1); if(lum()!=0){bad=1;puts("FAIL a cut a second later is changed");}
    flash_reset(); int held=0; for(int i=0;i<=255;i+=5){ fill(i); held|=flash_apply(in,out,1);} for(int i=255;i>=0;i-=5){ fill(i); held|=flash_apply(in,out,1);} if(held){bad=1;puts("FAIL a fade is taken for flicker");}
    flash_reset(); held=0; for(int t=0;t<400;t++){ for(int i=0;i<N;i++) in[i]=((i%160+t*2)/8+(i/160)/8)&1?0xFFFFFFFFu:0xFF000000u; held|=flash_apply(in,out,1);} if(held){bad=1;puts("FAIL scrolling is taken for flicker");}
    flash_reset(); for(int i=0;i<120;i++){ fill(i/3&1?0:255); flash_apply(in,out,1);} fill(200); for(int i=0;i<80;i++) flash_apply(in,out,1); if(lum()!=200){bad=1;puts("FAIL it does not catch up");}
    puts(bad?"FAIL reduced flashing":"ok    reduced flashing"); return bad;
}
