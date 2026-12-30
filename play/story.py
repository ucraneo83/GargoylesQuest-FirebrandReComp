# the journey as a list of steps, each saved: story.py [from [to]]
from tr import *
import os,traceback
STEPS=[]
def step_(name): return lambda f:STEPS.append((name,f))
def enterstage(p,q):
    r=travel(p,q); 
    for z in range(60):
        if p.place[0]==2: break
        p.run(8)
    settle(p,1600,True); return p.place[0]==2
def bigsteps(p,q,n):          # over the map to a place: fights on the way are fought
    for k in range(12):
        r=travel(p,q); settle(p) if p.place[0]==1 else None; after(p)
        if p.place[0]==1 and p.place[1]==n or p.place[0]==2: return True
    raise SystemExit("not there: %s"%(p.stat(),))
@step_("s1")
def _(p):
    for z in range(38): p.run(4,"a"); p.run(26); pic(p,"talk%d"%z)       # the messenger, to his last word
    for z in range(60):
        if p.place[0]==2: break
        p.run(8,"down")
    assert p.place[0]==2,p.place
    settle(p,1600,True); stagemap(p); say(p.stat(),[(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)])
@step_("s2")
def _(p):
    def fish(p): raise StopIteration
    try: solve(p,{(0,0):(1900,448),(0,1):(1900,448),(0,2):fish,(0,3):fish},"s2",secs=40,tries=30)
    except StopIteration: pass
    say([(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)],p.xy)       # no waiting: he is over the water
@step_("s3")
def _(p):
    assert p.place[0]==2 and p.place[2]>=2,p.place
    T=[(hex(t),hp) for h,t,hp,x,y in objs(p)]; say(T); big_=[(hp,t) for h,t,hp,x,y in objs(p) if 0<hp<200]; hp,t=max(big_); bossfight(p,[t],hp+2,"fish",secs=60)
@step_("s4")
def _(p): solve(p,{(0,3):(2036,448),(0,1):(2036,448)},"s4",near=200); settle(p); after(p); say(p.stat(),cell(p)); assert p.place[0]==1; bigsteps(p,(59,6),1); say(p.stat(),cell(p)); visit(p,set()); say(p.stat(),cell(p))
@step_("s5")
def _(p): leave(p); say(p.stat(),cell(p)); assert enterstage(p,(50,6)); solve(p,EASTB_,"s5"); say(p.stat(),cell(p))
EASTB_={(6,0):(1000,229)}
@step_("c1")
def _(p): say("talisman:",chk(p,(45,9)),p.stat())
@step_("c2")
def _(p): enterstage(p,(44,20)); stagemap(p)
TOWER=[(0,17,0,16),(17,46,0,10),(46,97,0,8),(97,108,0,4),(0,45,36,48),(73,88,40,48)]
@step_("c3")
def _(p):
    def eyes(p): bossfight(p,[0x49],20,"eyes"); raise StopIteration
    try: solve(p,{(1,0):(400,216,TOWER),(1,1):(400,216,TOWER),(1,3):eyes},"c3",secs=70,tries=25)
    except StopIteration: pass
@step_("c4")
def _(p): solve(p,{(1,3):(304,200),(1,1):(304,200)},"c4",secs=40,near=4000)      # out by the opening in the left wall, which the stage map does not know

EASTB,WESTB={(6,0):(1000,229)},{(7,0):(20,229)}
def used(p,ty,yes=True):         # USE on the person of this kind
    for h,q,t in people(p):
        if t==ty and abs(q[0]-cell(p)[0])<12 and abs(q[1]-cell(p)[1])<12: r=talkto(p,h,yes,1); say(" used on",hex(ty),r,p.stat()); return r
def town(p,q,n):
    travel(p,q); settle(p); after(p); assert p.place[:2]==(1,n),p.place
@step_("c5")
def _(p): assert enterstage(p,(47,6)); solve(p,WESTB,"c5")
@step_("c6")
def _(p):
    town(p,(58,6),1); assert enter(p,(120,108)); used(p,0x17); F,X=reach(p); assert enter(p,sorted(X[5])[0]); leave(p)
@step_("c7")
def _(p): assert enterstage(p,(50,6)); solve(p,EASTB,"c7")
@step_("c8")
def _(p): assert enterstage(p,(33,14)); stagemap(p)

WATER=dict(water=True,air=.3)
def facechk(p,q):            # looks at a thing one cannot stand on, from every side
    for d,(a,b) in DIR.items():
        c=(q[0]-a,q[1]-b)
        if grid(p)[c]==1: continue
        f=p.g.rd(0xdf14),p.g.rd(0xdf1a),p.flags()
        if travel(p,c) is not True: continue
        p.run(3,d); p.run(8); menu(p,3); p.run(20); pic(p,"chk"); read(p); p.run(20)
        if f!=(p.g.rd(0xdf14),p.g.rd(0xdf1a),p.flags()): say(" found at",q,"from",c,p.stat()); return True
    return False
@step_("c9")
def _(p): solve(p,{(8,0):(504,676,(),WATER)},"c9")
def hidden(p,near):          # the hidden thing nearest to a spot; until it is his
    f0=None
    for k in range(6):
        after(p); H=[(abs(q[0]-near[0])+abs(q[1]-near[1]),q,h) for h,q,t in people(p) if t==0x1d]; H=[x for x in H if x[0]<6]
        if not H: say(" hidden thing near",near,"taken" if k else "NOT THERE",p.stat()); return k>0
        r=chk(p,min(H)[1]); after(p); say("  check",min(H)[1],r,p.stat())
    return False
def bigvisit(p,q):
    r=travel(p,q); settle(p); after(p); assert not big(p.place),(q,p.place); visit(p,set()); leave(p)
@step_("c10")
def _(p): hidden(p,(37,25)); bigvisit(p,(35,32))
@step_("c11")
def _(p): r=travel(p,(27,34)); say(r); say("wings",facechk(p,(26,34)) or facechk(p,(27,34)),p.stat())
@step_("c12")
def _(p): bigvisit(p,(20,9))
@step_("c13")
def _(p): hidden(p,(6,11))
@step_("c14")
def _(p): assert enterstage(p,(13,18)); stagemap(p)
@step_("c15")
def _(p): solve(p,{(10,0):(1000,229)},"c15")
@step_("c16")
def _(p): travel(p,(24,32)); settle(p); visit(p,set())  if 0 else after(p); [talkto(p,h) for h,q,t in people(p) if t in(0x10,0x12)]; assert enterstage(p,(98,43)); stagemap(p)
@step_("c17")
def _(p):
    weapon(p,1)
    def boss_(p): raise StopIteration
    try: solve(p,{(2,0):(1900,200),(2,1):(1900,200),(2,2):boss_,(2,3):boss_},"c17",secs=60,tries=25)
    except StopIteration: pass
@step_("c18")
def _(p): p.run(90); bossfight(p,[0],33,"bell",secs=45)
@step_("c19")
def _(p): solve(p,{(2,3):(2030,200),(2,1):(2030,200),(2,7):(2030,200)},"c19",secs=40,near=200); say(p.stat(),people(p))
def roomout(p):
    pl=p.place[:2]; _,X=reach(p)
    for k in(5,4,2):
        for x in sorted(X.get(k,())):
            n=p.node()
            if enter(p,x): return True
            for d in DIR:
                p.run(40,d)
                if p.place[:2]!=pl: settle(p); after(p); return True
            p.go(n)
    F,_=reach(p); M=grid(p); n=p.node()
    for q in sorted(F,reverse=True):         # a hall without a marked way out: over its lowest edge
        if M[q[0]+1,q[1]]!=1: continue
        p.go(n); goto(p,q); p.run(60,"down")
        if p.place[:2]!=pl: settle(p); after(p); return True
    p.go(n); return False
@step_("c20")
def _(p): allhidden(p); used(p,0x17); used(p,0x17) if p.g.rd(0xdf1a)==0x1d else None; say(p.stat()); roomout(p); say("out:",p.stat(),cell(p)); say([(q,hex(t)) for _,q,t in people(p)])
@step_("c21")
def _(p): bigvisit(p,(18,34))
@step_("c22")
def _(p): bigvisit(p,(26,46))
def intostage(p):
    for z in range(60):
        if p.place[0]==2: break
        p.run(8)
    settle(p,1600,True); assert p.place[0]==2,p.place; stagemap(p)
@step_("c23")
def _(p): travel(p,(26,49)); say(bfsgo(p,(15,54)),p.stat(),cell(p)); intostage(p)
def tillboss(p,n,goal,name,secs=60,tries=30,near=96):
    def boss_(p): raise StopIteration
    try: solve(p,{(n,0):goal,(n,1):goal,(n,2):boss_,(n,3):boss_},name,secs=secs,tries=tries,near=near)
    except StopIteration: pass
    say("at the boss",p.stat(),"life",p.g.rd(0xc20a)); I=[]; q=p.node()
    for z in range(8): p.run(30); say("  ",[(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)],p.xy,p.g.rd(0xc20a)); pic(p,"boss %d"%z)
    p.go(q)
@step_("c24")
def _(p): weapon(p,1); tillboss(p,3,(660,1980,(),WATER),"c24",secs=45,tries=60)
@step_("c25")
def _(p):
    p.run(110); say(potion(p)); bossfight(p,[0],65,"zakku",secs=45)
@step_("c26")
def _(p):
    if p.place[0]==2: solve(p,{(3,k):(750,1990) for k in range(16)},"c26",secs=40,near=300)
    settle(p); after(p); say(p.stat(),cell(p),people(p)[:8])
def here(p):
    F,E=reach(p); c=cell(p); M=grid(p); say(p.stat(),c,{k:sorted(v)[:8] for k,v in E.items() if k},[(h,q,hex(t)) for h,q,t in people(p)])
    for j in range(c[0]-10,c[0]+10): say("%3d "%j+"".join("@" if (j,i)==c else "P" if any(q==(j,i) for _,q,t in people(p)) else "o" if (j,i) in F else ".123456789abcdef"[M[j,i]] if 0<=j<128 and 0<=i<128 else " " for i in range(c[1]-22,c[1]+22)))
@step_("c27")
def _(p):
    travel(p,(26,47)); settle(p); after(p); assert p.place[1]==5,p.place; here(p); _,E=reach(p)
    for q in sorted(E.get(4,())):
        if enter(p,q) and p.place[1]==0xc: break
        roomout(p)
    [talkto(p,h) for h,q,t in people(p) if t==0x17]; here(p)
@step_("c28")
def _(p):
    assert goto(p,(120,56)); p.run(100,"up"); step(p,"up"); allhidden(p); say(cell(p),p.stat())
    assert goto(p,(97,50)); 
    for z in range(40):
        p.run(4,"up")
        if p.place[1]!=0xc: break
    settle(p); after(p); say("out",p.stat(),cell(p)); here(p)
@step_("c29")
def _(p): assert enterstage(p,(54,42)); stagemap(p)
@step_("c30")
def _(p): solve(p,{(12,0):(500,613),(12,1):(500,613)},"c30",secs=40); settle(p); after(p); here(p)
def useat(p,q):            # USE on a thing: standing on it and before it
    n0=p.g.rd(0xdf1a),p.flags()
    for c,d in((q,"up"),((q[0]+1,q[1]),"up"),((q[0]-1,q[1]),"down"),((q[0],q[1]-1),"right"),((q[0],q[1]+1),"left")):
        if not goto(p,c,8): continue
        p.run(3,d); p.run(10); menu(p,1); p.run(20); pic(p,"use"); read(p); p.run(60); after(p)
        if (p.g.rd(0xdf1a),p.flags())!=n0 or any(p.g.rd(0xc200+h*256)&0x10==0 for h,x,t in people(p) if t==0x16 and x[0]>103): say(" used at",c,d,p.stat()); return True
    return False
@step_("c31")
def _(p):
    allhidden(p); [talkto(p,h) for h,q,t in people(p) if t==0x16 and q[0]<102]; say(useat(p,(107,71)),p.stat()); p.run(200); after(p)
    say([(h,q,hex(t),hex(p.g.rd(0xc200+h*256))) for h,q,t in people(p)])
    for r in range(2):
        for h,q,t in people(p):
            if t==0x16 and q[0]>103: say(h,q,talkto(p,h),p.stat())
    for r in range(3):
        for h,q,t in people(p):
            if q[0]<102 and q[0]>95 and t!=0x1d: say(h,q,hex(t),talkto(p,h),p.stat())
    here(p)
def tryout(p,spots):
    pl=p.place[:2]; n=p.node()
    for q in spots:
        p.go(n)
        for k in range(6):
            if goto(p,q,8): break
            p.run(90)            # somebody stands in the way: wait
        if cell(p)!=q: say("  cannot reach",q); continue
        m=p.node()
        for d in DIR:
            p.go(m); p.run(60,d)
            if p.place[:2]!=pl: settle(p); after(p); say("  out at",q,d,p.stat(),cell(p)); return True
    p.go(n); return False
@step_("c32")
def _(p): allhidden(p); tryout(p,[(98,70),(98,69),(98,74),(100,74),(101,74)]); here(p)
@step_("c33")
def _(p): assert enterstage(p,(53,51)); stagemap(p); say(p.place)
def caves(p):
    M=GR[0]; F,E=reach(p); say("threes reachable",sorted(E.get(3,())),"fours",sorted(E.get(4,()))); 
    Q=deque([(44,73)]); Z={(44,73)}; T=set()
    while Q:
        c=Q.popleft()
        for a,b_ in DIR.values():
            q=(c[0]+a,c[1]+b_)
            if q in Z or M[q]==1: continue
            if M[q] in(3,4): T.add((q,int(M[q]))); continue
            Z.add(q); Q.append(q)
    say("round the keep",sorted(T),len(Z))
@step_("c34")
def _(p): solve(p,{(13,0):(1256,229)},"c34",secs=60); settle(p); after(p); caves(p)
@step_("c35")
def _(p): bigvisit(p,(67,56)); caves(p)
@step_("c36")
def _(p): assert enterstage(p,(60,78)); stagemap(p); say(p.place)
@step_("c37")
def _(p): weapon(p,2); solve(p,{(17,0):(500,133),(17,1):(500,133)},"c37",secs=60); settle(p); after(p); caves(p)
@step_("c38")
def _(p): travel(p,(43,74)); settle(p); after(p); here(p)
@step_("c39")
def _(p):
    say([talkto(p,h) for h,q,t in people(p) if t==0x17][:1],p.stat())
    for q in((84,7),(84,8)):
        if p.place[0]==2: break
        goto(p,(85,q[1]),8); p.run(24,"up"); [p.run(4) for z in range(20) if p.place[0]!=2]
    intostage(p); stagemap(p); say(p.place)
def legs(p,n,W_,name,secs=60,tries=30):      # waypoints: (shot, x, y[, arrive]) one after the other, through the parts of the stage; ends at the boss
    def boss_(p): raise StopIteration
    try:
        for i,w in enumerate(W_):
            weapon(p,w[0]); potion(p) if p.g.rd(0xc20a)<=1 and p.g.rd(0xdf19)&0x80 else None; solve(p,{(n,0):w[1:3],(n,1):w[1:3],(n,2):boss_,(n,3):boss_},"%s_%d"%(name,i),secs=secs,tries=tries,arrive=w[3] if len(w)>3 else 33)
            if p.place[0]!=2: break
    except StopIteration: pass
    say("legs done",p.stat(),"life",p.g.rd(0xc20a)); q=p.node()
    for z in range(6): p.run(30); say("  ",[(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)][:8],p.xy,p.g.rd(0xc20a)); pic(p,"boss %d"%z)
    p.go(q)
@step_("c40")
def _(p): legs(p,4,[(2,208,424),(2,208,584),(2,208,712),(2,416,584),(2,512,696),(2,736,552),(2,816,392),(2,1008,552),(2,1152,616),(2,1300,700),(1,1616,656)],"c40",secs=45)
@step_("c40b")
def _(p): legs(p,4,[(2,1152,616),(2,1300,700)],"c40b",secs=45)
@step_("c40c")
def _(p): legs(p,4,[(1,1632,590)],"c40c",secs=45)
@step_("c41")
def _(p):
    if p.g.rd(0xc20a)<=2 and p.g.rd(0xdf19)&0x80: potion(p)
    weapon(p,1); T=[(t,hp) for h,t,hp,x,y in objs(p)]; say(T); bossfight(p,[0x45],[hp for t,hp in T if t==0x45][0]+1,"rush",secs=60)
@step_("c42")
def _(p):
    if p.place[0]==2: solve(p,{(4,k):(1616,656) for k in range(16)},"c42",secs=40,near=900)
    settle(p); after(p); here(p); [talkto(p,h) for h,q,t in people(p) if t==0x17]; say(p.stat())
@step_("c43")
def _(p): roomout(p); say(p.stat(),cell(p)); assert enterstage(p,(38,75)); stagemap(p); say(p.place)
@step_("c44")
def _(p): weapon(p,3); solve(p,{(15,0):(1256,485),(15,1):(1256,485)},"c44",secs=60); settle(p); after(p); F,E=reach(p); say(cell(p),E.get(3),E.get(4))
@step_("c45")
def _(p):
    r=travel(p,(25,75)); say(r,p.stat(),cell(p)); 
    if p.place[0]==1 and big(p.place): r=travel(p,(25,74)) or r
    for z in range(40):
        if p.place[0]==2 or not big(p.place): break
        p.run(8)
    settle(p,1600,p.place[0]==2); say(p.stat()); (say(p.xy) if p.place[0]==2 else here(p))
RING=dict(wrap=32)
@step_("c46")
def _(p):
    L.sr_wrap(511)
    def boss_(p): raise StopIteration
    W_=[(2,456,1363,33),(1,64,1336,33),(2,416,1072,20),(1,272,1040,33),(2,112,880,33),(1,40,872,33),(2,312,200,None)]
    try:
        for i,(w,x,y,ar) in enumerate(W_):
            if START and START.startswith("c46_") and i<int(START[4]): continue
            weapon(p,w,60 if p.xy[1]>2000 else 0); g_=(x,y,(),RING); solve(p,{(5,0):g_,(5,1):g_,(5,2):boss_,(5,3):boss_},"c46_%d"%i,secs=45,near=120,arrive=ar)
            if p.place[0]!=2: break
    except StopIteration: pass
    L.sr_wrap(0); settle(p,1600,p.place[0]==2); say(p.stat(),p.xy); after(p); here(p) if p.place[0]==1 else None
@step_("c47")
def _(p):
    here(p); allhidden(p); say(p.stat())
    for h,q,t in people(p):
        if t!=0x17: continue
        F,_=reach(p); S=[x for a,b_ in DIR.values() for x in[(q[0]+a,q[1]+b_)] if x in F]
        if not S: continue
        goto(p,S[0],8); d=[k for k,(a,b_) in DIR.items() if (S[0][0]+a,S[0][1]+b_)==q][0]
        p.run(6,d); p.run(10); menu(p,0); p.run(20); pic(p,"Breager")
        for z in range(700):          # NO, whatever he offers
            if p.place[0]==2: break
            if z%6==0: pic(p,"b%d"%z) if z<60 else None
            p.run(3,"down"); p.run(7); p.run(3,"a"); p.run(9)
            if not p.win() and z>8:
                p.run(30)
                if not p.win(): break
        say(p.stat()); 
        if p.place[0]==2: break
    for z in range(200):
        if p.place[0]==2: break
        p.run(8)
    settle(p,1600,True); say("arena",p.stat(),[(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)])
@step_("c48")
def _(p):
    weapon(p,3); T=[(h,hex(t),hp,x,y) for h,t,hp,x,y in objs(p)]; say(T); hp=[o[2] for o in T if o[1]=="0x40"]; bossfight(p,[0x40],hp[0]+2,"breager",secs=60)
@step_("c49")
def _(p):
    after(p); [talkto(p,h,False) for h,q,t in people(p)[:1]]
    for z in range(80):
        if p.place[1]==0x11 and people(p) and p.xy[1]>6000: break
        p.run(10)
    p.run(100); after(p); say(p.stat()); here(p)
    for r in range(2):
        for h,q,t in sorted(people(p),key=lambda k:k[2]==0x17):
            if p.place[1]!=0x11: break
            say(h,q,hex(t),talkto(p,h),p.place)
@step_("c50")
def _(p):       # the ending, to THE END: only watching
    last=None
    for z in range(700):
        p.run(20); k=p.place
        if k!=last: say(z*20,k); last=k
        if z%12==0: pic(p,"%d"%(z*20))
START=sys.argv[3] if len(sys.argv)>3 else None
def main():
    names=[n for n,_ in STEPS]; a=sys.argv[1] if len(sys.argv)>1 else names[0]; b=sys.argv[2] if len(sys.argv)>2 else names[-1]
    for i,(n,f) in enumerate(STEPS):
        if i<names.index(a) or i>names.index(b): continue
        p=load(START if START and i==names.index(a) else names[i-1]) if START or i else new(); FILM.clear(); t=time.time(); say("==",n,p.stat(),cell(p))
        try: f(p); save(p,n); say("== done",n,round(time.time()-t),"s",p.stat(),cell(p))
        except BaseException as e: traceback.print_exc(); say("!!",n,repr(e),p.stat(),cell(p)); save(p,n+"_bad"); pic(p,"bad"); sheet(FILM[-42:],"out/S/%s.png"%n,7); return
        pic(p,"end"); sheet(FILM[-42:],"out/S/%s.png"%n,7)
