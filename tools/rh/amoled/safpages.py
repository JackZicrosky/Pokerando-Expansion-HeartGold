# safpages.py : after signrows.py - the Safari Zone's and the Pal Park's battle menus: the owner's FIGHT menu pages (66 .. 68f) without the four
# panels behind the buttons (their layer, sub BG1, is off there; the button map is the same, the Pal Park's has only BALL and RUN)
import json,struct,glob,copy,sys
sys.path.insert(0,'../../tools/rh/amoled'); import sigpy
J=json.load(open('screens.json')); OUT={}
C5=lambda r,g,b:r|g<<5|b<<10
# (the Bug Contest's ball count: white with grey shadow on the dark strip; its net: the game's own colours)
BUG={872:C5(31,31,31),873:C5(9,9,9),881:C5(7,7,7),882:C5(17,17,17)}
for k,p in J.items():
    if k[:2] in ('66','67','68') and 'battle' in k:
        for l in ('ipatch','own_ipatch'):
            if l in p: p[l]=sorted([e for e in p[l] if e[0] not in BUG]+[[i,c] for i,c in BUG.items()])
FAM=[k for k in J if k[:2] in ('66','67','68') and 'battle' in k and k[0]!='x']
cap={}
for p in glob.glob('caps_src/id_*.vram2'):
    try: s=json.load(open(p[:-6]+'.json'))['sig']
    except Exception: continue
    for k in FAM:
        if s==J[k]['sig']:
            b=open(p,'rb').read()
            if sigpy.sig(b,'vram2',False)==s: cap[k]=b
def base(b,bg): return 0xE0+0x1000+0x80000+(struct.unpack_from('<H',b,0x78+2*bg)[0]>>8&31)*0x800
def nobg1(b,m=None):
    b=bytearray(b); d=struct.unpack_from('<I',b,0x70)[0]&~0x200; struct.pack_into('<I',b,0x70,d)
    if m: b[base(b,0):base(b,0)+0x600]=m
    return bytes(b)
saf=open('caps_src/id_izy1.vram2','rb').read(); pal=open('caps_src/id_izq1.vram2','rb').read()
f66=cap['66_battle_command_menu.png']; g=lambda b,bg:b[base(b,bg):base(b,bg)+0x600]
print('safari as computed',sigpy.sig(nobg1(f66),'vram2',False),'real',sigpy.sig(saf,'vram2',False)); print('missing',[k for k in FAM if k not in cap])
def mk(k,tag,b):
    p=copy.deepcopy(J[k]); s=sigpy.sig(b,'vram2',False); n='x_%s_%s'%(tag,k)
    lo,hi=0x06206800,0x06207000
    p['vpatch']=[e for e in p['vpatch'] if not lo<=e[0]<hi]
    # (the overlay sprites and their tiles: those at the panels' corners and on the arc in front of them go; the Pal Park has no
    # buttons left and right)
    ov=[e for e in p['objcopy'] if not e[0]>>15&1]; keep=[]; tl=set()
    for e in ov:
        x,y=e[1]&511,e[0]>>16&255
        if y<24 or 128<=y<144 or (tag=='pal' and y>=160 and (x<80 or x>=176)): continue
        keep.append(e); tl.add(e[1]>>9&1023)
    st=32 if 0x10&struct.unpack_from('<I',b,0x70)[0]==0 else 32<<(struct.unpack_from('<I',b,0x70)[0]>>20&3)
    p['objcopy']=[e for e in p['objcopy'] if e[0]>>15&1 and (e[0]>>16)*4//st in tl]+keep
    p['sig']=s; p.pop('fuzzy',None); p.pop('states',None); c,r=sigpy.fuzzy(b,'vram2'); OUT[n]=(p,c,r); print(n,s)
for k in FAM:
    if k not in cap: continue
    mk(k,'saf',nobg1(cap[k]))
    if any(t in k for t in ('66','fight','run')):
        a,q=g(f66,0),g(cap[k],0); m=bytearray(g(pal,0))
        for i in range(0,0x600,2):
            if a[i:i+2]!=q[i:i+2]: m[i:i+2]=q[i:i+2]
        mk(k,'pal',nobg1(cap[k],bytes(m)))
if len(sys.argv)>1:
    for n,(p,c,r) in OUT.items(): p['fuzzy']=[c]+list(r) if isinstance(J['66_battle_command_menu.png']['fuzzy'],list) else None; J[n]=p
    json.dump(J,open('screens.json','w')); print(len(J),'pages')
