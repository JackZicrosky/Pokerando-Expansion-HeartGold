# darkscan.py [HOURS] [NAMEPART] [K N] : AMOLED recordings: a black stretch (both screens) that something lights up in the middle of, without
# a fade: black -> lit in one frame -> black or dark again within 60 frames (tiles or texts of a screen being left or loaded)
import json,os,sys,glob,time
from PIL import Image
import numpy as np
H=float(sys.argv[1]) if len(sys.argv)>1 else 24; part=sys.argv[2] if len(sys.argv)>2 else ''; K=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1)
def lit(d,f):
    a=np.asarray(Image.open(f'rec/{d}/{f}').convert('RGB')).astype(int).max(2)
    return int((a>60).sum())
for p in sorted(glob.glob('rec/am_*/index.json')):
    d=p.replace('\\','/').split('/')[1]
    if time.time()-os.path.getmtime(p)>H*3600 or part not in d or K[0] and sum(map(ord,d))%K[1]!=K[0]-1: continue
    try: ix=json.load(open(p))['frames']; c={f:lit(d,f) for f in set(ix)}
    except Exception: print('unreadable',d); continue
    v=[c[f] for f in ix]; i=1
    while i<len(v):
        if v[i-1]<20 and v[i]>300:
            j=i
            while j<len(v) and v[j]>=20 and j-i<60: j+=1
            if j<len(v) and v[j]<20: print(d,i,j-1,'max',max(v[i:j]))
            elif min(v[i:j])*3<max(v[i:min(j,i+40)]) and min(v[i:j])<v[i]//2: print(d,i,'dip','max',max(v[i:j]))
            i=j
        i+=1
