# the proof's leftover wrong pixels with their colours: vanilla picture / owner / this build
import re,sys
s=open('proof3.py',encoding='utf-8').read()
a="    good = ns == 0 and nw == 0\n"
assert s.count(a)==1
s=s.replace(a,a+"""    if nw:
        t5=lambda p: tuple(v>>3 for v in p)
        L=[(x,y) for y in range(384) for x in range(256) if wrong.getpixel((x,y))]
        print('  LEFT',name[:22],len(L),[(p,t5(od.getpixel(p)),t5(oa.getpixel(p)),t5(am.getpixel(p))) for p in L])
""")
a='best = (score, sit, wrong, aget(i), cap)'
assert s.count(a)==1
s=s.replace(a,a+'; BI[cap]=(i,j)').replace('ok = 0\n','ok = 0\nBI={}\n',1).replace("        print('  LEFT'","        print('  FRAME',cap,BI.get(cap)); print('  LEFT'")
exec(compile(s,'left','exec'))
