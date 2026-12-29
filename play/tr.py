# the journey: travel, talk, fight; everything it does is a chain of buttons from power-on
from cs import *
import wo; from wo import *
LOG=[]; FILM=[]
def say(*a): print(*a,flush=True)
def pic(p,t): FILM.append((t,p.g.img()))
def settle(p,n=1000,war=False):           # until the place stands and he can be moved (before a stage or fight: until READY has gone)
    k=0; r=p.g.rd
    for z in range(n//4):
        t=r(0xdf01)&3
        if t==1 and r(0xdf02)>=0 and r(0xdf08) and r(0xc669): k=1       # READY stands there
        if t==2 and k and r(0xc20a) and r(0xc200)&1: break
        if not war and t==1 and not r(0xdf08) and r(0xc669) and not r(0xdf01)&0x80: k+=2
        if k>=20: break
        p.run(4)
    p.run(12)
def foes(p): return [(t,hp,x) for h,t,hp,x,y in objs(p) if 0<hp<100 and t not in(0,2,0xd,0xf)]
def fight(p,secs=25):
    settle(p,1600,True); n0=p.node()
    if p.place[0]!=2: say('  no fight after all',p.stat()); return False
    pic(p,"fight %02x"%p.g.rd(0xdf02)); pl=p.place; lv=p.g.rd(0xdf17); say("  fight",pl,[f[:2] for f in foes(p)],"life",p.g.rd(0xc20a),"at",p.xy); t0=time.time(); side=1
    for s in range(12):         # tries from the beginning
        p.go(n0); 
        for rd_ in range(14):       # one group of enemies after the other
            T=foes(p)
            if T: boss(sorted({t[0] for t in T}),sum(t[1]+2 for t in T),60,.0); r=np.zeros((32,64)); bm=50
            else: r=np.array([[(x*16*side) for x in range(64)] for y in range(32)],float); bm=0
            m0=p.node(); out,best,info,_=search(p,r,secs if T else 3,s*20+rd_+1,boss=bm,wlife=110,wtry=30 if T else 8,wide=8.,maxspots=1200)
            if out is None and T: break
            replay(p,out or best); 
            for z in range(40):
                if p.place!=pl or dead(p) or foes(p): break
                p.run(4)
            if p.place!=pl or dead(p): break
            if not T and not foes(p): side=-side if rd_%2 else side
        if p.place!=pl and p.g.rd(0xdf17)>=lv and not(p.place[0]==2 and p.place[1]==pl[1]): settle(p); say("  won after",round(time.time()-t0,1),"s, try",s+1,p.stat()); return True
        say("  again:",p.stat(),"life",p.g.rd(0xc20a),foes(p),info["at"],info["secs"])
    raise SystemExit("fight not won")
def after(p,yes=True):          # what may be waiting: a message, a fight
    for z in range(8):
        if p.g.rd(0xdf01)&3==2: 
            if p.g.rd(0xdf02)>=0x19: fight(p); continue
            return "stage"
        if p.win(): pic(p,"says"); read(p,yes); p.run(20); continue
        p.run(12)
        if not p.win() and p.g.rd(0xdf01)&3==1: return "free"
    return "?"
def big(pl): return pl[0]==1 and (pl[1]==0 or pl[1]>=0x15)
def travel(p,e,near=False,solid=(1,3,4,5),yes=True):
    for t in range(200):
        if after(p,yes)=="stage": return "stage"
        M=grid(p); c=cell(p); pl=p.place
        if c==e or near and abs(c[0]-e[0])+abs(c[1]-e[1])==1: return True
        B={q for _,q,ty in people(p) if ty!=0x1d}-{c}; solid=(1,3,4,5); r=path(M,c,e,(),solid); solid=(1,3,5) if r is None and M[c]==4 and big(p.place) else solid; r=path(M,c,e,B-{e},solid); talk=None
        if r is None:
            r=path(M,c,e,(),solid)
            if r is None: say("no way",c,e); return False
            q=c
            for i,d in enumerate(r):
                q=(q[0]+DIR[d][0],q[1]+DIR[d][1])
                if q in B: talk=(d,q); r=r[:i]; break
        elif near: r=r[:-1]
        try:
            for d in r[:10] if r else []:
                if not step(p,d): break
            else:
                if talk and len(r)<=10: say(" in the way:",talk,p.stat()); speak(p,talk[0],yes)
        except Gone: p.run(60); 
        if p.place[:2]!=pl[:2] and p.g.rd(0xdf01)&3==1 and not(big(p.place) and big(pl)): settle(p); say(" now at",p.stat(),cell(p)); return "moved"
    return False
def speak(p,d,yes=True,k=0):
    p.run(6,d); p.run(10); menu(p,k); p.run(20); pic(p,"talk"); f0=p.flags(); r=read(p,yes); settle(p) if r=="moved" and p.g.rd(0xdf01)&3==1 else p.run(20) if r!="moved" else None; return f0!=p.flags(),r
def save(p,f): pickle.dump(p.node(),open("out/S/%s.pkl"%f,"wb"))
def load(f): p=P(); p.go(pickle.load(open("out/S/%s.pkl"%f,"rb"))); return p
def reach(p,e=None):        # every block he can walk to
    M=grid(p); B={q for _,q,t in people(p) if t!=0x1d}; s=cell(p); Q=deque([s]); F={s}; E={}
    while Q:
        c=Q.popleft()
        for d,(a,b) in DIR.items():
            q=(c[0]+a,c[1]+b)
            if not(0<=q[0]<128 and 0<=q[1]<128) or q in F: continue
            if M[q]!=1: E.setdefault(int(M[q]),set()).add(q)
            if M[q] in(1,3,4,5) or q in B: continue
            F.add(q); Q.append(q)
    return F,E
def text(p): return p.stat()
def talkto(p,h,yes=True,k=0):   # person number h, who may walk about; over a counter if need be
    for t in range(14):
        W_={i:(q,ty) for i,q,ty in people(p)}
        if h not in W_: return None
        q=W_[h][0]; c=cell(p)
        for d,(a,b) in DIR.items():
            if (c[0]+a,c[1]+b)==q or (c[0]+2*a,c[1]+2*b)==q and grid(p)[c[0]+a,c[1]+b]==1: 
                l0=p.g.rd(0xdf17); r=speak(p,d,yes,k); after(p,yes); return r
        F,_=reach(p); S=[(abs(c[0]-x[0])+abs(c[1]-x[1])+(20 if n else 0),x) for n in(0,1) for a,b in DIR.values() for x in[(q[0]+a*(1+n),q[1]+b*(1+n))] if x in F and (not n or grid(p)[q[0]+a,q[1]+b]==1)]
        if not S: return False
        try: goto(p,min(S)[1],2)
        except Gone: after(p)
    return False
def chk(p,q):               # what lies hidden on a block
    if travel(p,q) is not True: return False
    f=p.flags(),p.stat(); menu(p,3); p.run(20); pic(p,"chk"); read(p); p.run(20); return f!=(p.flags(),p.stat())
def enter(p,q):
    pl=p.place[:2]; travel(p,q); 
    for z in range(30):
        if p.place[:2]!=pl: break
        p.run(8)
    settle(p); after(p); return p.place[:2]!=pl
def visit(p,done,skip=(),yes=True,depth=0):   # the whole place: everybody, every hidden thing, every door
    me=p.place[:2]; done.add(me[1]); say(" "*depth+"place %02x"%me[1],p.stat(),"people",[(q,hex(t)) for _,q,t in people(p) if q in reach(p)[0] or t!=0x1d][:12]); F,E=reach(p)
    for h,q,t in people(p):
        if abs(q[0]-cell(p)[0])>20 or abs(q[1]-cell(p)[1])>24: continue
        if t==0x1d: say(" "*depth+" hidden",q,chk(p,q),p.stat())
        else: say(" "*depth+" person",h,hex(t),q,talkto(p,h,yes),p.stat())
        if p.place[:2]!=me: say("!! left by talking",p.stat()); return
    for q in sorted(E.get(4,())):
        c0=cell(p); 
        if not enter(p,q): say("  door",q,"does not open"); continue
        n=p.place[1]
        if n in done and n!=me[1]: say("  door",q,"to known",hex(n))
        elif p.place[0]==1: visit(p,done,skip,yes,depth+2)
        if p.place[:2]!=me: 
            _,X=reach(p); ex=sorted(X.get(5,set())|X.get(4,set())); say(" "*depth+"  out by",ex[:4])
            for x in ex:
                if enter(p,x) and p.place[:2]==me: break
        if p.place[:2]!=me: say("!! not back",p.stat()); return

def leave(p,side=None):     # out of a village, by its nearest edge or by a side: up, down, left, right
    me=p.place[:2]; c=cell(p); _,X=reach(p); L=sorted(X.get(5,set()),key=lambda q:abs(q[0]-c[0])+abs(q[1]-c[1])); k={"up":lambda q:q[0],"down":lambda q:-q[0],"left":lambda q:q[1],"right":lambda q:-q[1]}
    if side: L.sort(key=k[side])
    for x in L[:6]:
        if enter(p,x): say("left by",x,"to",p.stat(),cell(p)); return True
    return False
def stagemap(p):
    n,sub=p.place[1],1 if p.place[2]&1 else 0; M=attr(0,n,sub); x,y=p.xy; me=((y-16)//16,(x-8)//16); say("stage",n,sub,"at",p.xy,me,M.shape)
    for j in range(M.shape[0]): say("%2d "%j+"".join("@" if (j,i)==me else ".123456789abcdef"[M[j,i]] for i in range(M.shape[1])))

def lives_on(p):       # can he go on from here?
    n=p.node()
    for z in range(30):
        if p.g.rd(0xdf01)&3==2 and p.g.rd(0xc200)&1: break
        p.run(4)
    o,b,i,S=search(p,np.zeros((8,8)),2.5,7,wlife=90,wtry=3,wide=8.); p.go(n); return b is not None and i["tries"]>5
def near13(p):          # blocks to be shot away right round him
    x,y=p.xy; r,c=(y-16)//16,(x-8)//16; B=p.ram(0xc100,256); return sum(B[((r+j)&15)*16+((c+i)&15)]==13 for j in(-2,-1,0) for i in range(-3,4))
def solve(p,goals,name,secs=50,tries=8,soft=60,near=96,wl=250,arrive=None):       # through a stage: goals = {(stage,part): (x,y)}; saves each part
    while p.place[0]==2:
        n,sub=p.place[1],p.place[2]&1; k=(n,p.place[2]) if (n,p.place[2]) in goals else (n,sub); g_=goals.get(k); me=p.place; pic(p,"stage %02x.%d"%(n,p.place[2]))
        if g_ is None: stagemap(p); raise SystemExit("no goal for %s"%(k,))
        if callable(g_): g_(p); continue
        r,M,D=field(n,sub,g_[:2],wall=soft,fence=g_[2] if len(g_)>2 else (),**(g_[3] if len(g_)>3 else {})); x,y=p.xy; n0=p.node(); say(" part",me,"from",p.xy,"to",g_[:2],"way",int(-r(x,y)),"life",p.g.rd(0xc20a))
        ST=[(r(x,y)-45*near13(p),n0,0)]; out=None        # places to go on from: the newest first, back to an older one when it leads nowhere
        for s in range(tries):
            sc,nd,fl=ST[-1]; p.go(nd); L.sr_near(C.c_float(-near)); L.sr_arr(C.c_float(1e9 if arrive is None else -arrive)); L.sr_minl(max(1,p.g.rd(0xc20a)-(s//2 if arrive else 1+s//2)) if s<8 else 1); out,best,info,S=search(p,-16*D,secs,s+1,wlife=wl,wtry=10,wide=3.); L.sr_near(C.c_float(-1e9)); L.sr_arr(C.c_float(1e9)); L.sr_minl(0); say("  ",info)
            if out:
                n1=p.node(); replay(p,out)
                if p.place[0]!=2 or p.place[1]!=n or lives_on(p): p.go(n1); break
                say("   he would not live there"); p.go(n1); out=None; ST[-1]=(sc,nd,fl+1)
                if fl>=1 and len(ST)>1: ST.pop(); say('   back to',ST[-1][0])
                continue
            if best is None:
                if len(ST)>1: ST.pop(); say("   dead end, back to",ST[-1][0])
                continue
            replay(p,best); X,Y=p.xy; q=r(X,Y)-45*near13(p)
            if q>sc+30 and p.g.rd(0xc20a)>0: ST.append((q,p.node(),0)); save(p,name+"_on"); pic(p,"on %d"%s)
            else:
                ST[-1]=(sc,nd,fl+1)
                if fl>=2 and len(ST)>1: ST.pop(); say("   back to",ST[-1][0])
        else:
            pic(p,"stuck"); showS(S,M,way(D,M,((y-16)//16,(x-8)//16))); raise SystemExit("stuck in %s at %s"%(me,p.xy))
        replay(p,out)
        if arrive is not None and p.place==me: say("  arrived",p.xy,"life",p.g.rd(0xc20a)); save(p,name+"_way"); return True
        for z in range(200):
            if p.g.rd(0xdf01)&3==1 or p.place!=me: break
            p.run(4)
        if p.place[0]==2 and p.place[1]!=n or p.place[0]==1: settle(p,1600,p.place[0]==2)
        save(p,name+"_%d"%p.place[2]); say("  through:",p.stat(),"life",p.g.rd(0xc20a))
    after(p); return True

def resume(p,name):
    f="out/S/%s_on.pkl"%name; import os
    if os.path.exists(f): p.go(pickle.load(open(f,"rb"))); say("going on from",p.stat())

def afterboss(p,goal=None):       # the boss goes up in smoke; the game leads him on, or he obeys again: from then on every moment counts
    pl=p.place; n0=p.node(); C_=[]; p.go(n0)
    for z in range(300):
        C_.append(p.node()); p.run(8)
        if z%20==0: pic(p,"after %d"%(z*8))
        if p.place!=pl or dead(p) or p.win() and p.g.rd(0xdf01)&1: break
        q=p.node(); p.run(10,"left"); m=p.xy; p.go(q); p.run(10,"right"); k=p.xy; p.go(q)
        if m!=k: break
    say(" after the boss",z*8,p.stat(),"life",p.g.rd(0xc20a))
    if p.place!=pl and not dead(p): settle(p); after(p); return
    for back in(1,2,3,5,8,14):
        p.go(C_[-min(back,len(C_))])
        if lives_on(p): say("  he goes on from",back*8,"before"); return
    raise SystemExit("he does not live after the boss")
def left(p,types): return sum(hp+2 if hp<200 else 1 for h,t,hp,x,y in objs(p) if t in types and (hp<200 or hp>=250) and (t or h==5))
def bossfight(p,types,hp,name,secs=60,tries=40,rw=0.,rate=None,dw=None,verify=True):    # until its strength is gone; goes on from the best moment so far, back when that leads nowhere
    r=np.zeros((112,128)) if rate is None else rate; pic(p,"boss"); n0=p.node(); ST=[(hp,p.g.rd(0xc20a),n0,0)]; say(" boss",[hex(t) for t in types],hp,"life",p.g.rd(0xc20a),"at",p.xy)
    for s in range(tries):
        h,l,nd,fl=ST[-1]; p.go(nd)
        if s and l<=2 and p.g.rd(0xdf19)&0x80:
            if potion(p): l=p.g.rd(0xc20a); nd=p.node(); ST[-1]=(h,l,nd,fl)
            else: p.go(nd)
        h=max(h,left(p,types)); boss(types,h,100,rw); out,best,info,_=search(p,r,secs,s+1,boss=4,wlife=500 if h>14 else 180,wtry=25,wide=8.,maxspots=2500); say("  ",{k:info[k] for k in("spots","frames","out","at","val","score","secs")})
        if out: 
            n1=p.node(); replay(p,out)
            if dead(p) or p.g.rd(0xc20a)<1 or left(p,types)>6: say('   not really beaten',left(p,types),dead(p)); p.go(n1); ST[-1]=(h,l,nd,fl+1); continue
            if verify:
                nb=p.node()
                try: afterboss(p)
                except SystemExit as e: say("   ",e); p.go(n1); ST[-1]=(h,l,nd,fl+1); continue
            pic(p,"beaten"); save(p,name+"_won"); say("  beaten",p.stat(),"life",p.g.rd(0xc20a)); return True
        if best is None:
            if len(ST)>1: ST.pop(); say("   dead end, back to",ST[-1][:2])
            continue
        replay(p,best); q=left(p,types); q=q or h
        if q<h and p.g.rd(0xc20a)*3+(h-q)>=l*3-2: ST.append((q,p.g.rd(0xc20a),p.node(),0)); save(p,name+"_on"); say("   strength left",q,"life",p.g.rd(0xc20a))
        else:
            ST[-1]=(h,l,nd,fl+1)
            if fl>=1 and len(ST)>1: ST.pop(); say("   back to",ST[-1][:2])
    raise SystemExit("boss not beaten")

def closing(p):          # until the panel has gone, not one picture longer
    for z in range(90):
        p.run(1)
        if p.g.io()[0x4a]>=127 and p.g.rd(0xc200)&1: break
def weapon(p,k,wait=0):         # takes shot k (0..3) in the pause panel
    if p.g.rd(0xdf38)==k: return True
    p.run(wait); n=p.node()
    for w0 in(0,3,8,20,60,140):
        p.go(n); p.run(w0); c=p.g.rd(0xdf38); m=p.g.rd(0xdf16)+1+(1 if p.g.rd(0xdf19) else 0)
        if c==k: return True
        p.run(4,"start"); p.run(90)
        if p.g.io()[0x4a]>100: continue
        for z in range((k-c)%m): p.run(4,"right"); p.run(20)
        pic(p,"panel"); p.run(4,"start"); closing(p)
        if p.place[0]==2 and not lives_on(p): continue
        if p.g.rd(0xdf38)==k: say(" shot",k,"life",p.g.rd(0xc20a),p.xy); return True
    say(" shot not taken",p.g.rd(0xdf38)); return False

def bfsgo(p,target,maxn=900):     # where the wind moves him: tries every step in the game itself, shortest way first
    s0=p.node(); c=cell(p); Q=deque([(c,s0)]); F={c}; pl=p.place; tg=target if callable(target) else (lambda q:q==target)
    while Q and len(F)<maxn:
        c,nd=Q.popleft()
        for d in DIR:
            p.go(nd); g0=cell(p)
            for z in range(40):
                p.run(2,d); 
                if p.place!=pl: break
                if cell(p)!=g0 and z>6: break
            if p.place!=pl:
                if p.g.rd(0xdf01)&3==2 and p.g.rd(0xdf02)>=0x19: after(p); pl2=p.place
                if p.place[0]==2 or not big(p.place):
                    if tg((g0[0]+DIR[d][0],g0[1]+DIR[d][1])): return True
                    continue
            for z in range(60):      # until nothing moves him any more
                x=p.xy; p.run(4)
                if p.xy==x or p.place!=pl: break
            if p.place!=pl and (p.place[0]==2 or not big(p.place)):
                if p.g.rd(0xdf02)>=0x19 and p.place[0]==2: fight(p)
                elif min(abs(q_[0]-target[0])+abs(q_[1]-target[1]) for q_ in[g0])<=2 if not callable(target) else True: return True
                else: continue
            q=cell(p)
            if tg(q): return True
            if q not in F: F.add(q); Q.append((q,p.node()))
    p.go(s0); return False
def allhidden(p):
    for k in range(20):
        F,_=reach(p); H=[(abs(q[0]-cell(p)[0])+abs(q[1]-cell(p)[1]),q) for _,q,t in people(p) if t==0x1d and q in F]
        if not H: return
        chk(p,min(H)[1]); after(p); say("  took",min(H)[1],p.stat())

def potion(p):           # the Essence of the Soulstream from the pause panel: full health
    n=p.node(); l0=p.g.rd(0xc20a); 
    for w0 in(0,40,100):
        p.go(n); p.run(w0); p.run(4,"start"); p.run(90)
        if p.g.io()[0x4a]>100: continue
        m=p.g.rd(0xdf16)+1; c=p.g.rd(0xdf38)
        for z in range(m-c): p.run(4,"right"); p.run(20)
        pic(p,"jar"); p.run(4,"a"); p.run(60); pic(p,"jar taken")
        if p.g.io()[0x4a]<100: p.run(4,"start")
        closing(p)
        if not lives_on(p): continue
        say(" essence: life",l0,"->",p.g.rd(0xc20a),"talis",p.g.rd(0xdf19),"shot",p.g.rd(0xdf38))
        if p.g.rd(0xc20a)>l0: return True
    p.go(n); return False
