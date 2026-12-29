# replays the whole journey from power-on and checks every second picture: chk.py node.pkl out-prefix [from-frame]
import sys; NODE,OUT=sys.argv[1],sys.argv[2]; PART,PARTS=int(sys.argv[3]),int(sys.argv[4]); ROM_=sys.argv[5] if len(sys.argv)>5 else "out/S/b61.gbc"; sys.argv=["x",ROM_,"999","1000","0"]
sys.path[:0]=["out/S/core","test","tools"]
src=open("test/t_color.py").read().replace("(b[v0[m]] if v0[m]&128 else 0)","(b[v0[m]] if v0[m]&128 or v1[m]==b[v0[m]] else 0)").split("J=ACTION")[0].replace("sys.path[:0]=['core','test','tools'];","").replace("g=boot(rom,1); s=g.save()","g=GB(rom,1)")
exec(src); sys.path[:0]=["out/S"]
import pickle,time,zlib; from pl import Node,chain
n=pickle.load(open(NODE,"rb")); N_=[]; m=n
while m: N_.append(m); m=m.up
N_=N_[::-1]; T=[0]
for m in N_: T.append(T[-1]+sum(c for b,c in m.inp))
TOT=T[-1]; lo,hi=TOT*PART//PARTS,TOT*(PART+1)//PARTS; i0=next(i for i in range(len(N_)) if T[i+1]>=lo) if PART else -1; i1=next(i for i in range(len(N_)) if T[i+1]>=hi)
if PART: g.load(zlib.decompress(N_[i0].snap))
I=[x for m in N_[i0+1:i1+1] for x in m.inp]; n=N_[i1]; print("part",PART,"pictures",T[i0+1],"to",T[i1+1],"of",TOT,"= %.1f min of play in all"%(TOT/59.7/60)); g.brk(-1)
f=T[i0+1]; err=late=0; ex=[]; last=None; SH=[]; seen={}; t=time.time(); nxt=f; F=0
def look():
    global err,late,last,nxt
    e=check(); r=g.rd; sc=(r(0xdf01)&3,r(0xdf02) if r(0xdf01)&3==2 else r(0xdf03),r(0xdf06),r(0xc561) or 0)
    if e:
        if r(0xff92): late+=1
        else:
            err+=1
            if len(ex)<40: ex.append((f,sc,e)); g.img().save("%s_err%d.png"%(OUT,len(ex)))
    if sc!=last: nxt=f+70; last=sc
    if f>=nxt: SH.append(("%d %d:%02x"%(f,sc[0],sc[1]),g.img())); nxt=f+(700 if sc[0]==2 else 500)
for b,c in I:
    while c>0: k=min(2,c); g.run(k,b); c-=k; f+=k; look()
w=ctypes.string_at(L.gb_wram(g.p),0x2000) if "ctypes" in globals() else C.string_at(L.gb_wram(g.p),0x2000)
z=zlib.decompress(n.snap); print("same end as in the search:",z[0x4000:0x5000]==w[:0x1000]); print("wrong pictures",err,"while loading",late,"bad writes",g.bad(),ex[:12],round(time.time()-t),"s")
for k in range(0,len(SH),60): sheet(SH[k:k+60],"%s_%d.png"%(OUT,k//60),10)
print("sheets",(len(SH)+59)//60)
