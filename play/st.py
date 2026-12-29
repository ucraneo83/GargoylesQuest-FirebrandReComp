# stage player: keeps the best state for every spot reached, tries button combinations from there, prefers the newest and nearest to the goal
from pl import *
MOV=[("right",9),("left",7),("right+a",10),("left+a",8),("a",4),("",1),("up",1),("down",1),("b",3),("right+b",4),("left+b",3)]
def move(r,mode=0):     # one whole move, as a hand makes it
    d=r.choices(["right","left",""],[6,5,1])[0]; o={"right":"left","left":"right","":""}[d]; j=(d+"+a").strip("+"); t=lambda *a:r.choice(a); k=r.random()
    if k<.18: return [(d,t(8,16,24,40))]                                                    # walk
    if k<.36: return [(j,t(6,10,16,24)),(d,t(8,16,30))]                                     # jump
    if k<.62: return [(j,t(8,12,18,24)),(d,t(2,4,8)),(j,3),(d,t(10,20,40,60,90))]+([("a",3),(t(d,""),t(6,16))] if r.random()<.4 else [])      # jump, hover, let go
    if k<.70: return [("a",3),("",t(4,10,20)),("a",3),(d,t(10,24))]                         # in the air: hover, fall, hover
    if k<.80: return [(o,2),((o+"+a").strip("+"),t(6,12)),(d,t(10,20,30))]                  # from a wall: off it and back, higher up
    if k<.88: return [("b",3),("",t(5,9)),("b",3),("",t(5,14))]
    if k<.94: return [(d,2),("b",3),(d,t(2,6)),("b",3)]
    if k<.97: return [("",t(8,24,40))]
    return [("right",9),("a",3)] if r.random()<.5 else [("down",8)]
def objs(p):
    r=p.g.rd; return [(h,r(0xc209+h*256),r(0xc20a+h*256),W(p.g,0xc206+h*256),W(p.g,0xc203+h*256)) for h in range(5,24) if r(0xc200+h*256)&1]
def dead(p): return not p.g.rd(0xc200)&1 or p.g.rd(0xc20a) in(0,) or p.g.rd(0xc20a)>9
def stage(p,secs=9,mode=0,save=None,old=(),seed=1,verbose=1,cell=16,rate=lambda x,y:x,A=None,extra=lambda p:0):
    rnd=random.Random(seed); t0=tl=time.time(); pl=p.place; lives=p.g.rd(0xdf17); T={}; base=p.node(); out=None; n=0; fr=0; best=None
    def key(): x,y=p.xy; s=p.g.rd(0xc20e); return (x//cell,y//cell,2 if s==8 else 1 if s in(4,5,6,7) else 0,extra(p))
    def val(): r=p.g.rd; return (r(0xc20a),r(0xdf18)+r(0xdf17)*8)
    A={key():(val(),base)}; T={key():0}
    for k,v,nd in old: A[k]=(v,nd); T[k]=0
    def mark():
        nonlocal best
        kk=key(); v=val()
        if kk not in A or v>A[kk][0] or v==A[kk][0] and rnd.random()<.08:
            if kk not in A: T[kk]=0
            A[kk]=(v,p.node()); new.append((kk,A[kk][1])); s=rate(*p.xy)+(kk[3] if isinstance(kk[3],(int,float)) else 0)+90*v[0]
            if best is None or s>best[0]: best=(s,A[kk][1],p.xy,v); T[kk]=0
        return True
    new=[]
    while time.time()-t0<secs and not out:
        if time.time()-tl>30: tl=time.time(); verbose and print("  %ds spots %d frames %d best %s"%(tl-t0,len(A),fr,best and (round(best[0]),best[2],best[3])),flush=True); save and best and pickle.dump([(k,v,nd) for k,(v,nd) in A.items()],open(save,'wb'))
        K=sorted(A,key=lambda k:rate(k[0]*cell+8,k[1]*cell+8)+(k[3] if isinstance(k[3],(int,float)) else 0)+90*A[k][0][0]-10*T[k],reverse=True); k=K[min(len(K)-1,int(rnd.expovariate(.3)))]; T[k]+=1; p.go(A[k][1]); n+=1; new.clear()
        for q in range(rnd.randint(2,6)):
            for b,c in move(rnd,mode):
                for z in range(0,c,4):
                    p.run(min(4,c-z),b); fr+=4
                    if p.place!=pl or dead(p): break
                if p.place!=pl or dead(p): break
                if c>8 and not mark(): break
            if out or p.place!=pl and False: break
            if p.place!=pl:
                if p.g.rd(0xdf17)>=lives and p.g.rd(0xdf01)&3!=0 or p.place[2]!=pl[2]: out=p.node()
                break
            if dead(p): 
                for kk,s in new[-1:]: A.pop(kk,None) if A.get(kk,(0,0))[1] is s else 0
                break
            mark()
    if best is None or not any(a[1] is best[1] for a in A.values()):
        k=max(A,key=lambda k:rate(k[0]*cell+8,k[1]*cell+8)); best=(rate(k[0]*cell+8,k[1]*cell+8),A[k][1],(k[0]*cell,k[1]*cell),A[k][0])
    if verbose: print("tries",n,"frames",fr,"spots",len(A),"best",(best[0],best[2],best[3]),"LEFT" if out else "",round(time.time()-t0,1),"s")
    return out,best,A
