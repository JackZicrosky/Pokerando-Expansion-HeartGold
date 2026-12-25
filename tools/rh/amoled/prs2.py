# prs2.py STEM.. : like prs.py for the item screens (their maps' second half is shown): cells changed per layer, their entries and colours
import sys
from prs import *
def cells2(b,bg):
    c=w(b,0x78+2*bg); m=0x810E0+(c>>8&31)*0x800+0x800; ch=0x810E0+(c>>2&15)*0x4000
    return [(w(b,m+2*i)&1023,w(b,m+2*i)>>12) for i in range(768)],ch
if __name__=='__main__':
  for n in sys.argv[1:]:
    d0=open('caps/def_%s0.vram2'%n,'rb').read(); seen=set(); print('==',n,[hex(w(d0,0x78+2*q)) for q in range(4)],hex(w(d0,0x70)))
    for f in '456789':
        try: d=open('caps/def_%s%s.vram2'%(n,f),'rb').read(); a=open('caps/am_%s%s.vram2'%(n,f),'rb').read()
        except OSError: continue
        for bg in range(4):
            A,ca=cells2(d0,bg); C,cc=cells2(d,bg); ch=[q for q in range(768) if A[q]!=C[q]]; key=(bg,tuple(C[q] for q in ch))
            if not ch or key in seen: continue
            seen.add(key); idle={}; H={}
            for t,r in set(A): idle.setdefault(r,set()).update(tile(d0,ca,t))
            for q in ch:
                for e in tile(d,cc,C[q][0]): H[C[q][1],e]=H.get((C[q][1],e),0)+1
            print(f,'bg',bg,len(ch),'cells y%d-%d'%(min(ch)//32,max(ch)//32),'new',len({C[q] for q in ch}-set(A)))
            for (r,e),c in sorted(H.items(),key=lambda z:(z[0][0],-z[1])):
                if e: print('   row',r,'e',e,'px',c,'def',rgb(d,512+r*16+e),'am',rgb(a,512+r*16+e),'IDLE' if e in idle.get(r,()) else '')
