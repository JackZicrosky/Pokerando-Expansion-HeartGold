# conschk.py HOURS : where Default shows the same picture (upper or lower screen) in two captures, AMOLED must too. Uses the
# caps/def_N + caps/am_N pairs whose AMOLED half is newer than HOURS. Prints each Default picture that has more than one AMOLED one.
import os,sys,time,hashlib,collections
from PIL import Image,ImageChops
T=time.time()-float(sys.argv[1])*3600; am={}; de=set()
for e in os.scandir('caps'):
    n=e.name
    if n.endswith('.png'):
        if n.startswith('am_') and e.stat().st_mtime>T: am[n[3:-4]]=1
        elif n.startswith('def_'): de.add(n[4:-4])
N=sorted(set(am)&de); print(len(N),'pairs'); G=collections.defaultdict(lambda: collections.defaultdict(list))
def half(p,k): return Image.open(p).convert('RGB').crop((0,192*k,256,192*k+192))
for n in N:
    for k in (0,1):
        d=half(f'caps/def_{n}.png',k); 
        if len(d.getcolors(65536))<4: continue
        a=half(f'caps/am_{n}.png',k); G[k,hashlib.md5(d.tobytes()).hexdigest()][hashlib.md5(a.tobytes()).hexdigest()].append(n)
for (k,h),v in sorted(G.items(),key=lambda x:min(min(y) for y in x[1].values())):
    if len(v)>1:
        L=sorted(v.values(),key=len,reverse=True); a=half(f'caps/am_{L[0][0]}.png',k)
        for o in L[1:]:
            r=ImageChops.difference(a,half(f'caps/am_{o[0]}.png',k)).convert('L').point(lambda v:255 if v else 0)
            print('lower' if k else 'upper',L[0][:3],len(L[0]),'vs',o[:4],len(o),'px',r.histogram()[255],'box',r.getbbox())
