# per pixel of the battle menu in 3 places: how far our colour moves from place to place against how far Default's does
import sys,collections; sys.path.insert(0,'.')
import dsrender as R
from PIL import Image
P=(250,254,259); q=lambda p:tuple(v>>3 for v in p)
for K in sys.argv[1:]:
    s=R.render(open('caps/am_pl250%s.vram2'%K,'rb').read())[1]
    I={(m,p):Image.open('caps/%s_pl%d%s.png'%(m,p,K)).convert('RGB').crop((0,192,256,384)) for m in ('am','def') for p in P}
    C=collections.defaultdict(list)
    for y in range(192):
        for x in range(256):
            a=[q(I['am',p].getpixel((x,y))) for p in P]; d=[q(I['def',p].getpixel((x,y))) for p in P]
            mv=lambda c:tuple(c[k][j]-c[0][j] for k in (1,2) for j in range(3))
            e=max(abs(u-v) for u,v in zip(mv(a),mv(d)))
            if e>2 and (len(set(a))>1 or len(set(d))>1):
                p=s[y][x]; C[p and (p['kind'],p['layer'],p['idx'])].append((x,y,a,d))
    print(K,sum(map(len,C.values())))
    for i,v in sorted(C.items(),key=lambda e:-len(e[1]))[:22]: print('  ',i,len(v),'at',v[0][:2],'ours',v[0][2],'Default',v[0][3])
