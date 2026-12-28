# stillscan.py [NAMEPART] : 8x8 blocks that never change in a Default recording but do in the AMOLED one (labels going dark while a screen
# loads, a colour of the last screen for a frame). Prints the block count, box, first frame and how many frames differ from the settled one
import json,glob,os,sys; import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
part=sys.argv[1] if len(sys.argv)>1 else 'day_'
def load(d):
    F=json.load(open(d+'/index.json'))['frames']; c={}
    for f in F:
        if f not in c: c[f]=np.asarray(Image.open(f'{d}/{f}').convert('RGB')).astype(np.int16)
    return F,c
def blk(m): return m.reshape(48,8,32,8).any(axis=(1,3))
def one(a):
    try:
        F,c=load(a.replace('am_','def_',1)); r=c[F[0]]; ch=np.zeros((48,32),bool)
        for f in c.values(): ch|=blk((np.abs(f-r).max(2)>0))
        G,g=load(a); e=g[G[-1]]; b={k:blk(np.abs(v-e).max(2)>12)&~ch for k,v in g.items()}
        t=np.zeros((48,32),bool); bad=[]
        for i,f in enumerate(G):
            if b[f].any(): bad.append(i); t|=b[f]
        if not bad: return None
        y,x=np.nonzero(t); return a[7:],int(t.sum()),(int(x.min())*8,int(y.min())*8,int(x.max())*8+8,int(y.max())*8+8),bad[0],bad[-1],len(bad),len(G)
    except Exception as z: return a[7:],0,repr(z)[:80],0,0,0,0
if __name__=='__main__':
    L=sorted(a.replace('\\','/') for a in glob.glob(f'rec/am_{part}*') if os.path.exists(a.replace('am_','def_',1)+'/index.json'))
    with ProcessPoolExecutor(6) as p: R=[r for r in p.map(one,L,chunksize=4) if r]
    print(len(L),'recordings',len(R),'with still blocks that change in AMOLED')
    for r in sorted(R,key=lambda r:-r[1]): print(*r)
