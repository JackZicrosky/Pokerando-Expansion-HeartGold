# lowd.py DIR [MIN] : every change of the lower screen of MIN+ pixels: frame, pixels, rows
import json,sys
from PIL import Image,ImageChops
for d in sys.argv[2:]:
    ix=json.load(open('rec/%s/index.json'%d))['frames']; p=None; L=[]
    for f,n in enumerate(ix):
        im=Image.open('rec/%s/%s'%(d,n)).convert('RGB').crop((0,192,256,384))
        if p is not None:
            D=ImageChops.difference(im,p).convert('L').point(lambda v:255 if v else 0); bb=D.getbbox()
            c=sum(1 for v in D.getdata() if v)
            if c>=int(sys.argv[1]): L.append((f,c,bb))
        p=im
    print(d,len(ix),L[:24])
