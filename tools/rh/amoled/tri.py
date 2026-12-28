# tri.py OUT NAME:FRAMES.. : frames of recordings, Default above AMOLED
import sys,json; from PIL import Image,ImageDraw
L=[]
for a in sys.argv[2:]:
    n,f=a.split(':'); L+=[(n,int(k)) for k in f.split(',')]
o=Image.new('RGB',(len(L)*258,2*398))
for i,(n,k) in enumerate(L):
    for j,m in enumerate(('def','am')):
        F=json.load(open(f'rec/{m}_{n}/index.json'))['frames']; o.paste(Image.open(f'rec/{m}_{n}/{F[k]}').convert('RGB'),(i*258,j*398+12))
    ImageDraw.Draw(o).text((i*258,0),f'{n[-24:]} {k}',fill=(255,255,0))
o.save(sys.argv[1]); print(o.size)
