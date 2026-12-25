# dbl.py DIR : HP box text in a recording: per frame, white text pixels in each box's area; prints runs that change
import json,sys
from PIL import Image
d=sys.argv[1]; ix=json.load(open('rec/%s/index.json'%d))['frames']
R={'foeA':(4,6,100,20),'foeB':(0,34,96,50),'ownA':(140,92,240,108),'ownB':(145,121,245,137)}; last=None
for f,n in enumerate(ix):
    im=Image.open('rec/%s/%s'%(d,n)).convert('RGB')
    v=tuple(sum(p==(248,248,248) or p==(255,255,255) for p in im.crop(r).getdata()) for r in R.values())
    if v!=last: print(f,v,end=' | '); last=v
print(len(ix))
