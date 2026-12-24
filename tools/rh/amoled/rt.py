# rt.py: rt.sh's visits of one screen against each other: pixels that differ between two AMOLED visits, the same in Default
import glob,re,collections,sys; from PIL import Image
S='C:/Users/Zicro/AppData/Local/Temp/claude/d44ea3a2aedf9736/9c5d6aa8-7796-4afc-a50d-e09085c0bb0b/scratchpad/'
G=collections.defaultdict(list)
for p in sorted(glob.glob('caps/am_rt*_*.png')):
    m=re.match(r'.*am_rt([bf])(\d)_(\d+)_(\w+)\.png',p.replace('\\','/'))
    if m: G[m[1],m[4]].append(p)
from PIL import ImageChops
im=lambda p: Image.open(p).convert('RGB')
def dm(a,b):
    x=ImageChops.difference(a,b).split(); x=ImageChops.lighter(ImageChops.lighter(x[0],x[1]),x[2]); return x.point(lambda v: 255 if v else 0)
def px(m): return m.histogram()[255]
bad=0
for k,L in sorted(G.items()):
    A=[im(p) for p in L]; D=[im(p.replace('am_rt','def_rt')) for p in L]
    for i in range(1,len(L)):
        best=None
        for j in range(i):          # (against every earlier visit: the animations' phases)
            dq=dm(D[i],D[j]); q=ImageChops.multiply(dm(A[i],A[j]),ImageChops.invert(dq))
            if best is None or px(q)<px(best[0]): best=(q,j,px(dq))
        q,j,dd=best
        if px(q):
            bad+=1; bb=q.getbbox(); at=next((x,y) for y in range(bb[1],bb[3]) for x in range(bb[0],bb[2]) if q.getpixel((x,y)))
            print('%-8s %-24s vs %-24s %5d px (Default differs %d) box %d,%d-%d,%d  %s -> %s'%(k[1],L[i][8:-4],L[j][8:-4],px(q),dd,*bb,A[j].getpixel(at),A[i].getpixel(at)))
print('visits that differ:',bad,'of',sum(len(v) for v in G.values()))
