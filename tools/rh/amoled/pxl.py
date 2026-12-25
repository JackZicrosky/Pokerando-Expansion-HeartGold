# pxl.py CAP x y .. : the lower screen's pixels (0..191) in captures id_CAP/am_CAP: both engines' layers with cell, tile, value, palette entry, colour
import struct,sys
from px import at
from PIL import Image
n=sys.argv[1]
for m in('am','id'):
    b=open(f'caps/{m}_{n}.vram2','rb').read(); pal=struct.unpack_from('<1024H',b,0xE0); im=Image.open(f'caps/{m}_{n}.png').convert('RGB')
    for k in range(2,len(sys.argv),2):
        x,y=int(sys.argv[k]),int(sys.argv[k+1]); print(m,(x,y),'shown',tuple(v>>3 for v in im.getpixel((x,192+y))))
        for eng in(0,1): print('   ','sub ' if eng else 'main',[(g,q[1],hex(q[2]),hex(q[3]),q[4],q[5],(512 if eng else 0)+(q[2]>>12)*16+q[5],hex(pal[(512 if eng else 0)+(q[2]>>12)*16+q[5]])) for g in range(4) for q in [at(b,eng,g,x,y)] if q and q[5]])
