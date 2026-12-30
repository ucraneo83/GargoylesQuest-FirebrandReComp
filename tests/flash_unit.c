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
    /* scene changes as in the game: to white (in three steps or at once), white for a while, and back */
    for(int base=0; base<=200; base+=50) for(int gap=1; gap<=40; gap++) for(int stepf=0; stepf<=6; stepf++){
        static const int K[4]={0,102,184,255}; flash_reset(); held=0; for(int i=0;i<40;i++){ fill(base); flash_apply(in,out,1); }
        for(int s=1;s<=3;s++) for(int i=0;i<stepf;i++){ fill(base+(255-base)*K[s]/255); held|=flash_apply(in,out,1); }
        for(int i=0;i<gap;i++){ fill(255); held|=flash_apply(in,out,1); }
        for(int s=2;s>=0;s--) for(int i=0;i<stepf;i++){ fill(base+(255-base)*K[s]/255); held|=flash_apply(in,out,1); }
        for(int i=0;i<60;i++){ fill(base); held|=flash_apply(in,out,1); }
        if(held){ bad=1; printf("FAIL a scene change is held back: from %d, white for %d, steps of %d\n",base,gap,stepf); gap=99; break; } }
    flash_reset(); held=0; for(int t=0;t<400;t++){ for(int i=0;i<N;i++) in[i]=((i%160+t*2)/8+(i/160)/8)&1?0xFFFFFFFFu:0xFF000000u; held|=flash_apply(in,out,1);} if(held){bad=1;puts("FAIL scrolling is taken for flicker");}
    flash_reset(); for(int i=0;i<120;i++){ fill(i/3&1?0:255); flash_apply(in,out,1);} fill(200); for(int i=0;i<80;i++) flash_apply(in,out,1); if(lum()!=200){bad=1;puts("FAIL it does not catch up");}
    puts(bad?"FAIL reduced flashing":"ok    reduced flashing"); return bad;
}
