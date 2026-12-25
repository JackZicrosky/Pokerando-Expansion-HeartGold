# whitescan.py [HOURS] [NAMEPART] : AMOLED recordings made in the last HOURS: frames whose lower screen has far more light grey pixels
# (white boxes, light panels) than 12 frames before AND 12 frames after
import json,os,sys,glob,time
from PIL import Image
import numpy as np
H=float(sys.argv[1]) if len(sys.argv)>1 else 24; part=sys.argv[2] if len(sys.argv)>2 else ''
K=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1)
hash_=lambda d:sum(map(ord,d))
def light(d,f):
    a=np.asarray(Image.open(f'rec/{d}/{f}').convert('RGB').crop((0,192,256,384))).astype(int)
    return int(((a.min(2)>100)&(a.max(2)-a.min(2)<40)).sum())
for p in sorted(glob.glob('rec/am_*/index.json')):
    d=p.replace('\\','/').split('/')[1]
    if time.time()-os.path.getmtime(p)>H*3600 or part not in d or K[0]*1 and hash_(d)%K[1]!=K[0]-1: continue
    ix=json.load(open(p))['frames']; c={f:light(d,f) for f in set(ix)}; v=[c[f] for f in ix]; bad=[]
    for i,x in enumerate(v):
        a=v[max(0,i-12)]; b=v[min(len(v)-1,i+12)]
        if x>max(a,b)+600: bad.append(i)
    if bad: print(d,bad[0],bad[-1],len(bad),'of',len(v),'max',max(v[i] for i in bad))
