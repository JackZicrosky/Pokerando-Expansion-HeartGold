# lows.py OUT DIR [DIR..] : the lower screen of every distinct frame in order (frame number), 8 a row
import json,sys
from PIL import Image,ImageDraw
T=[]
for d in sys.argv[2:]:
    ix=json.load(open('rec/%s/index.json'%d))['frames']; p=None; c=0
    for f,n in enumerate(ix):
        im=Image.open('rec/%s/%s'%(d,n)).convert('RGB').crop((0,192,256,384)); b=im.tobytes()
        if b!=p: T.append((d[3:6]+str(f),im)); c+=1
        p=b
    print(d,len(ix),c)
T=T[:64]; o=Image.new('RGB',(8*194,(len(T)+7)//8*158),(80,0,80)); D=ImageDraw.Draw(o)
for i,(t,im) in enumerate(T): o.paste(im.resize((192,144)),(i%8*194,i//8*158+12)); D.text((i%8*194,i//8*158),t,(255,255,0))
o.save(sys.argv[1])
