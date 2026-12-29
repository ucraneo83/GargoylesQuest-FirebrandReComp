# towns, rooms and the big map: walks by the game's own wall marks, talks, uses, checks; a fight on the way goes to the stage player
from st import *
from att import attr
import numpy as np
from collections import deque
GR={0:attr(1,0),1:attr(1,1)}
def grid(p): return GR[0 if p.g.rd(0xdf03)==0 or p.g.rd(0xdf03)>=0x15 else 1]
def cell(p): x,y=p.xy; return ((y-0x1010)//16,(x-0x1008)//16)
def people(p):
    r=p.g.rd; return [(h,((W(p.g,0xc203+h*256)-0x1010)//16,(W(p.g,0xc206+h*256)-0x1008)//16),r(0xc209+h*256)) for h in range(5,24) if r(0xc200+h*256)&1]
DIR={"up":(-1,0),"down":(1,0),"left":(0,-1),"right":(0,1)}
class Gone(Exception): pass
def path(M,s,e,block=(),solid=(1,3,4,5)):
    Q=deque([s]); F={s:None}
    while Q:
        c=Q.popleft()
        if c==e: break
        for d,(a,b) in DIR.items():
            q=(c[0]+a,c[1]+b)
            if 0<=q[0]<128 and 0<=q[1]<128 and q not in F and (q==e or (M[q] not in solid and q not in block)): F[q]=(c,d); Q.append(q)
    if e not in F: return None
    r=[]
    while F[e]: e,d=F[e]; r.append(d)
    return r[::-1]
def shut(p,n=400,b="b"):        # closes whatever is open
    for z in range(n//8):
        if not p.win(): return True
        p.run(3,b); p.run(5)
    return False
def step(p,d):          # one block
    c=cell(p); pl=p.place
    for z in range(24):
        p.run(1,d)
        if p.place!=pl or p.g.rd(0xdf01)&3==2: raise Gone(p.place)
        if cell(p)!=c: break
    else: return False
    for z in range(8):          # to the middle of the block
        x,y=p.xy; ax=(x if d in("left","right") else y-8)&15
        if ax==0: break
        p.run(1,d)
        if p.place!=pl: raise Gone(p.place)
    return True
def goto(p,e,tries=60,near=False,solid=(1,3,4,5)):
    for t in range(tries):
        c=cell(p); B={q for _,q,_ in people(p)}-{c}
        if c==e or near and abs(c[0]-e[0])+abs(c[1]-e[1])==1: return True
        r=path(grid(p),c,e,B-{e},solid)
        if r is None: r=path(grid(p),c,e,(),solid)
        if r is None: return False
        if near: r=r[:-1]
        for d in r[:12]:
            if not step(p,d): 
                p.run(12)
                if p.win(): shut(p)
                break
    return False
def menu(p,k):          # opens the menu and takes entry k: 0 TALK 1 USE 2 LVL 3 CHK
    p.run(10)
    for z in range(6):
        p.run(4,"a"); p.run(30)
        if p.win() or p.g.io()[0x40]&0x20: break
    for z in range(k): p.run(4,"down"); p.run(12)
    p.run(4,"a"); p.run(12)
def read(p,yes=True,film=None,n=6000):   # to the end of what is said
    k=0; pl=p.place
    while k<n:
        if p.place!=pl: return "moved"
        if not p.win() : 
            p.run(20); k+=20
            if not p.win(): return "end"
        if p.g.rd(0xc561)==0 and p.g.rd(0xc583) in(0,1) and False: pass
        if film is not None and k%60==0: film.append((k,p.g.img()))
        if not yes or k>1300 and k%2600>1300: p.run(3,"down"); p.run(7); k+=10         # the other answer
        p.run(3,"a"); p.run(9); k+=12
    return "long"
