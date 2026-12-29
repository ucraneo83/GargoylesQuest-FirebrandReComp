# python side of the C++ search: result = inputs, replayed here
from dist import *
KEY={1:"right",2:"left",4:"up",8:"down",16:"a",32:"b",64:"select",128:"start"}
nm=lambda j:"+".join(KEY[b] for b in KEY if j&b)
L.sr_new.restype=C.c_void_p
def boss(types,hp,bw=60.,rw=.05): t=(C.c_ubyte*len(types))(*types); L.sr_boss(t,len(types),hp,C.c_float(bw),C.c_float(rw))
def search(p,rate,secs,seed=1,boss=0,wlife=90,wtry=10,wide=3.,maxspots=3000):
    a=np.ascontiguousarray(rate,np.float32); h,w=a.shape; base=p.node(); c0=time.process_time(); t=time.time()
    s=L.sr_new(p.g.p,h,w,a.ctypes.data_as(C.c_void_p),C.c_double(secs),seed,boss,wlife,wtry,C.c_float(wide),maxspots); s=C.c_void_p(s)
    o=(C.c_int*8)(); buf=(C.c_ubyte*200000)(); R=[]
    for wh in(1,0):
        n=L.sr_get(s,wh,o,buf,200000); R.append(None if n<0 else [(nm(buf[2*i]),buf[2*i+1]) for i in range(n)])
    sp=(C.c_int*(3*4000))(); k=L.sr_spots(s,sp,12000); S=[tuple(sp[3*i:3*i+3]) for i in range(k)]; L.sr_del(s)
    info=dict(spots=o[0],frames=o[1],tries=o[2],out=bool(o[3]),at=(o[4],o[5]),val=o[6],score=o[7],secs=round(time.time()-t,1),cpu=round(time.process_time()-c0,1))
    p.go(base); return R[0],R[1],info,S
def replay(p,I): [p.run(n,b) for b,n in I]
def showS(S,M,R=()):
    seen={((y-16)//16,(x-8)//16) for x,y,v in S}; R=set(R)
    for j in range(M.shape[0]): print("".join("o" if (j,i) in seen and M[j,i] not in SOLID else "*" if (j,i) in R else ".123456789abcdef"[M[j,i]] for i in range(M.shape[1])))
