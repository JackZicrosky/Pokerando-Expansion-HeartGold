# bagcmp.py : tbM.sh's pockets, their page counter against the owner's pictures
from PIL import Image,ImageChops
B='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots - AMOLED/'
o1=lambda v: v>>3 if v%8==0 else min(31,round(v*31/255))
N=['44_bag_items','45_bag_medicine','46_bag_balls','47_bag_tms','48_bag_berries','49_bag_mail','50_bag_battle_items','51_bag_key_items']
bx=(90,192+165,125,192+186)
for i,n in enumerate(N):
    O=Image.open(B+n+'.png').convert('RGB').point(lambda v:o1(v)<<3); r=[]
    for c in (f'n1_{i}',f'n2_{i}'):
        A=Image.open(f'caps/am_{c}.png').convert('RGB').point(lambda v:v>>3<<3)
        r.append(ImageChops.difference(A.crop(bx),O.crop(bx)).convert('L').point(lambda v:255 if v else 0).histogram()[255])
    print(n,r)
