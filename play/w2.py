from tr import *
import sys
def leg(a,b,todo):
    p=load(a)
    try: r=todo(p); print("->",r,p.stat(),cell(p)); 
    except BaseException as e: import traceback; traceback.print_exc(); print("!!",repr(e),p.stat())
    finally: save(p,b); pic(p,"end"); sheet(FILM[-42:],"out/S/%s.png"%b,7)
if __name__=="__main__": leg("n5","n6",lambda p:(p.run(200),travel(p,(59,6)))[1])
