import sys; sys.path[:0]=["tools"]; from gqmap import *
def attr(town,n,sub=0):         # one nibble for each block of 16x16 dots, from the game's own table (0:3cc8)
    h=header(town,n,sub); s=h[0]; b=5 if s in(0,8) else 4 if s<8 else 3
    A,B,C,D=[bk(b,w16(t+2*s)) for t in(0x3c80,0x3c98,0x3cb0,0x3cc8)]
    if town: ox,oy,Wd,H=0,0,8,8
    else:
        cam=R[(0x431 if sub else 0x3eb)+2*n:][:2]
        wx=(h[1]&7)*256+(h[2]&7)*32+(h[2]>>6&1)*16-176-(h[12]*256+cam[0]); wy=(h[1]>>3&7)*256+(h[2]>>3&7)*32+(h[2]>>7&1)*16+32-(h[13]*256+cam[1])
        ox,oy=((wx+128)>>8)&7,((wy+128)>>8)&7; Wd,H=min(h[10]+1,8),min(h[11]+1,8)
    M=np.zeros((H*16,Wd*16),int)
    for sy in range(H):
        for sx in range(Wd):
            a=R[A+(((oy+sy)&7)*8+((ox+sx)&7))]; q=bk(b,w16(B+a*2))
            for y in range(8):
                for x in range(8):
                    m=R[q+y*8+x]; u,v=R[D+m*2],R[D+m*2+1]; Y,X=sy*16+y*2,sx*16+x*2; M[Y,X]=u>>4; M[Y,X+1]=u&15; M[Y+1,X]=v>>4; M[Y+1,X+1]=v&15
    return M
if __name__=="__main__":
    M=attr(0,int(sys.argv[1],16),int(sys.argv[2]))
    for r in M: print("".join(".123456789abcdef"[v] for v in r))
