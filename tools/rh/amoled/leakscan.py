# leakscan.py HOURS : light, colourless areas of the LOWER screen (cream, white, pale grey) that AMOLED shows exactly as Default does,
# letters and icons left out (only runs of 6+ equal pixels with 2+ rows or 24+ long lines count)
import sys,glob,os,time,numpy as np,collections
from PIL import Image
h=float(sys.argv[1]); out=[]; n=0
for f in glob.glob('caps/am_*.png'):
    g=f.replace('am_','def_',1)
    if time.time()-os.path.getmtime(f)>h*3600 or not os.path.exists(g): continue
    a,d=[np.asarray(Image.open(x).convert('RGB')).astype(int)[192:] for x in(f,g)]; n+=1
    if a.shape!=d.shape or a.shape[0]!=192: continue
    L=(a.min(2)>=176)&(np.abs(a-d).max(2)<=8)
    run=np.zeros_like(L)
    for y,x0 in zip(*np.nonzero(L)):
        if x0 and L[y,x0-1]: continue
        e=x0
        while e<256 and L[y,e] : e+=1
        if e-x0>=10: run[y,x0:e]=1
    k=int(run.sum())
    if k>=20:
        ys,xs=np.nonzero(run); out.append((k,os.path.basename(f)[3:-4],(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))))
print(n,'pairs',len(out),'with leftovers')
for o in sorted(out,reverse=True)[:60]: print(*o)
