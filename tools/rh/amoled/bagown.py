# bagown.py : tbM.sh's pockets (two orders) against the owner's pictures, the whole lower screen
from frm import *
for i,n in N.items():
    od=qo(B.replace(' - AMOLED','')+n); oa=qo(B+n); r=[]
    for c in(f'n1_{i}',f'n2_{i}'):
        q=lambda m:np.asarray(Image.open(f'caps/{m}_{c}.png').convert('RGB')).astype(int)>>3
        w=((q('def')==od).all(2)&(q('am')!=oa).any(2))[192:]; ys,xs=np.nonzero(w); r.append((int(w.sum()),(int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1) if len(xs) else ''))
    print(n,r)
