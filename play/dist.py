from st import *
import numpy as np
from att import attr
SOLID={1}; BAD={7,8,9,10,11,12}
def field(n,sub,goal,wall=60,bad=25,soft=(),air=1.5,fence=(),water=False,wrap=0):      # way left to the goal from every block, from the game's own marks
    M=attr(0,n,sub); M=M[:,:wrap] if wrap else M; h,w=M.shape; cost=np.ones((h,w)); 
    for v in SOLID: cost[M==v]=wall
    for v in BAD: cost[M==v]=2 if water and v==8 else bad
    sol=np.isin(M,list(SOLID)); dist=np.full((h,w),99.)      # blocks to the nearest wall at the side or floor below: he climbs, he does not fly up
    for k in range(9):
        for dy,dx in((0,k),(0,-k),(k,0)):
            z=np.zeros((h,w),bool); ys=slice(0,h-dy); 
            if dx>=0: z[ys,:w-dx]=sol[dy:,dx:]
            else: z[ys,-dx:]=sol[dy:,:w+dx]
            dist[z]=np.minimum(dist[z],k)
    cost=cost+air*np.clip(dist-2,0,6)
    cost[M==13]=6       # blocks the second shot breaks
    for r0,r1,c0,c1 in fence: cost[r0:r1,c0:c1]=np.maximum(cost[r0:r1,c0:c1],400)      # not the way (open sky)
    e=((goal[1]-16)//16,(goal[0]-8)//16); D=np.full((h,w),1e9); D[e]=0; Q=[(0,e)]
    while Q:
        d,p=heapq.heappop(Q)
        if d>D[p]: continue
        for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
            q=(p[0]+dy,(p[1]+dx)%w if wrap else p[1]+dx)
            if 0<=q[0]<h and 0<=q[1]<w and d+cost[q]<D[q]: D[q]=d+cost[q]; heapq.heappush(Q,(D[q],q))
    def rate(x,y):
        if wrap: x%=16*wrap
        a=min(h-1,max(0,(y-16)//16)); b=min(w-1,max(0,(x-8)//16)); return -16*float(D[a,b])
    return rate,M,D
def way(D,M,s):
    y,x=s; R=[(y,x)]
    while D[y,x]>0 and len(R)<4000: y,x=min(((y+a,x+b) for a,b in((0,1),(1,0),(0,-1),(-1,0)) if 0<=y+a<M.shape[0] and 0<=x+b<M.shape[1]),key=lambda q:D[q]); R.append((y,x))
    return R
def show(A,M,R=()):
    seen={((k[1]*16+8-16)//16,(k[0]*16)//16) for k in A}; R=set(R)
    for j in range(M.shape[0]): print("".join("o" if (j,i) in seen and M[j,i] not in SOLID else "*" if (j,i) in R else ".123456789abcdef"[M[j,i]] for i in range(M.shape[1])))
