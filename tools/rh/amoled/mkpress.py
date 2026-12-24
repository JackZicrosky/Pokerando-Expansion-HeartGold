# test tool: the battle buttons' pressed stages the owner has no picture of (synth/, read by learn.py), from the owner's
# 66 (the menu), 67 (FIGHT pressed), 68 (BAG pressed). The game shows each press in two stages, each with its own tiles:
# white (67, 68), then the button's light colour with the inside and line entries swapped. Second stage: the very same
# look as the first. POKeMON and RUN: the look of the owner's BAG press, the line in the button's own light colour
import sys,shutil,collections
sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R
from PIL import Image
U='D:/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/UI screenshots'
o=lambda s,n:Image.open(U+s+'/'+n).convert('RGB'); q5=lambda p:tuple(v>>3 for v in p); e8=lambda c:tuple(v<<3 for v in c)
N={k:n for k,n in ((66,'66_battle_command_menu.png'),(67,'67_battle_fight_pressed.png'),(68,'68_battle_bag_pressed.png'))}
D={k:o('',n) for k,n in N.items()}; A={k:o(' - AMOLED',n) for k,n in N.items()}
BOX={'fi':(16,224,240,322),'ba':(0,332,80,384),'po':(176,332,256,384),'ru':(88,340,168,384)}
def cap(b,k):
    im=Image.open('capsd/def_pq_%s%02d.png'%(b,k)).convert('RGB'); v=open('capsd/def_pq_%s%02d.vram2'%(b,k),'rb').read(); return im,R.screens(v,im)[0]
def idx(s,x,y):
    p=s[y//192][y%192][x]; return p and (p['kind'],p['idx'])
OUT={}
# the owner's colour of each entry in the BAG press (white stage)
im,s=cap('ba',6); role=collections.defaultdict(collections.Counter); x0,y0,x1,y1=BOX['ba']; miss=0
for y in range(y0,y1):
    for x in range(x0,x1):
        if q5(im.getpixel((x,y)))!=q5(D[68].getpixel((x,y))): miss+=1; continue
        role[idx(s,x,y)][A[68].getpixel((x,y))]+=1
print('bag: other than the owner\'s Default',miss); 
for i,c in sorted(role.items(),key=str): print('  ',i,[(q5(k),n) for k,n in c.most_common(4)])
# FIGHT's: from 67
im,s=cap('fi',6); x0,y0,x1,y1=BOX['fi']
for y in range(y0,y1):
    for x in range(x0,x1):
        if q5(im.getpixel((x,y)))==q5(D[67].getpixel((x,y))): role[idx(s,x,y)][A[67].getpixel((x,y))]+=1
LINE={'fi':(16,11,11),'ba':(31,26,15),'po':(17,28,15),'ru':(15,26,31)}; ROW={'fi':528,'ba':544,'po':560,'ru':576}
print([(i,[(q5(k),n) for k,n in c.most_common(3)]) for i,c in sorted(role.items(),key=str) if i and i[0]=='obj'])
TEXT={855:852,856:853,858:852,859:853,849:852,850:853}        # (the labels' white and shadow, each its own row)
for b,name,base,k in (('fi','67b_battle_fight_pressed2.png',67,8),('ba','68b_battle_bag_pressed2.png',68,8),('po','68c_battle_pokemon_pressed.png',66,6),('po','68d_battle_pokemon_pressed2.png',66,8),('ru','68e_battle_run_pressed.png',66,6),('ru','68f_battle_run_pressed2.png',66,8)):
    im,s=cap(b,k); d,a=D[base].copy(),A[base].copy(); x0,y0,x1,y1=BOX[b]; un=collections.Counter(); r=ROW[b]
    for y in range(y0,y1):
        for x in range(x0,x1):
            dp=im.getpixel((x,y)); w=idx(s,x,y); c=None
            if w[0]=='obj' and w[1]>=960: c=dp                       # (the Pokemon icon: its own colours)
            elif w[0]=='bg' and r<=w[1]<r+16:
                e=w[1]-r; c=e8(LINE[b]) if e==(3 if k==8 and b=='fi' else 5 if k==8 else 2 if b=='fi' else 3) else (0,0,0)
            elif w[0]=='bg' and D[base].getpixel((x,y))==dp: c=A[base].getpixel((x,y))
            elif w[0]=='bg' and D[66].getpixel((x,y))==dp: c=A[66].getpixel((x,y))
            else:
                m=role.get((w[0],TEXT.get(w[1],w[1]))); c=m.most_common(1)[0][0] if m else None
            if c is None: un[w,q5(dp)]+=1; dp=tuple(255-v for v in dp); c=A[66].getpixel((x,y))
            d.putpixel((x,y),dp); a.putpixel((x,y),c)
    print(name,'unsolved',dict(un))
    d.save('synth/Default/'+name); a.save('synth/AMOLED/'+name); OUT[name]=a
S='C:/Users/Zicro/AppData/Local/Temp/claude/d44ea3a2aedf9736/9c5d6aa8-7796-4afc-a50d-e09085c0bb0b/scratchpad/'
z=Image.new('RGB',(3*516,2*388))
for q,(n,a) in enumerate(OUT.items()): z.paste(a.crop((0,192,256,384)).resize((512,384),0),(q%3*516,q//3*388))
z.save(S+'gi.png')
