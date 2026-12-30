# a player for the whole game: every state is reached with buttons only and knows how (chain of inputs from power-on)
import sys,zlib,time,pickle,random,heapq; sys.path[:0]=["core","test","tools"]; from gb import *; import ctypes,os
L.gb_god(int(os.environ.get("GOD","1")))      # played with God mode on; GOD=0 plays with damage
ROM="roms/gq1.gb"
W=lambda g,a:g.rd(a)|g.rd(a+1)<<8
class Node:
    __slots__=("snap","up","inp","info")
    def __init__(s,snap,up,inp,info=None): s.snap,s.up,s.inp,s.info=snap,up,inp,info
def chain(n):
    r=[]
    while n: r.append(n.inp); n=n.up
    return [i for p in r[::-1] for i in p]
class P:
    def __init__(s,rom=ROM,model=0): s.g=GB(rom,model); s.g.brk(-1); s.inp=[]; s.up=None
    def run(s,n,b=""):
        if n<=0: return
        s.g.run(n,b)
        if s.inp and s.inp[-1][0]==b: s.inp[-1]=(b,s.inp[-1][1]+n)
        else: s.inp.append((b,n))
    def node(s,info=None): n=Node(zlib.compress(s.g.save(),1),s.up,tuple(s.inp),info); s.up=n; s.inp=[]; return n
    def go(s,n): s.g.load(zlib.decompress(n.snap)); s.up=n; s.inp=[]
    def ram(s,a,n): return ctypes.string_at(L.gb_wram(s.g.p)+a-0xc000,n)
    @property
    def xy(s): return W(s.g,0xc206),W(s.g,0xc203)
    @property
    def place(s): r=s.g.rd; return (r(0xdf01)&3,r(0xdf03) if r(0xdf01)&1 else r(0xdf02),r(0xdf06),r(0xdf08))
    def flags(s): r=s.g.rd; return s.ram(0xda00,256)+bytes(r(0xdf00+i) for i in(0xe,0x13,0x14,0x16,0x19,0x1a,0x2e,0x30,0x31,0x37))
    def win(s): i=s.g.io(); return bool(i[0x40]&0x20) and i[0x4a]<140 and s.g.rd(0xdf01)&1
    def stat(s): r=s.g.rd; return "place %s xy %s life %d lives %d vials %d talis %d jump %d wing %d max %d arms %d items %02x"%(s.place,s.xy,r(0xdf15),r(0xdf17),r(0xdf18),r(0xdf19),r(0xdf13),r(0xdf14),r(0xdf0e),r(0xdf16),r(0xdf1a))
def new():
    p=P(); p.run(700); p.run(5,"start"); p.run(200); p.run(5,"start"); p.run(150); return p
