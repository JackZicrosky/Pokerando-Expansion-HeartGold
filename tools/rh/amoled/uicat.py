# uicat.py : every tile map (NSCR) of the game's archives drawn from the files: Default / AMOLED side by side, per archive
import sys,struct,json,os,io,contextlib,collections; from PIL import Image,ImageDraw
src=open('tools/rh/gen_rh_amoled.py',encoding='utf-8').read(); G={'__name__':'x','__file__':'tools/rh/gen_rh_amoled.py'}
src=src.replace("open(OUT, 'wb').write(out)","globals().update(L_=loaded,P_=pals,F_=fill_archives); return")
exec(compile(src,'g','exec'),G)
with contextlib.redirect_stdout(io.StringIO()): G['main']()
L,P,F=G['L_'],G['P_'],G['F_']; mem=G['members']; ROOT=G['ROOT']; lz=G['lz']
def raw(d):
    d=bytes(d)
    if d[:1]==b'\x10' and len(d)>8:
        try: d=bytes(lz(d))
        except Exception: pass
    return d
def nscr(d):
    w,h,_,n=struct.unpack_from('<HHII',d,0x18); return w,h,struct.unpack_from('<%dH'%(min(n,len(d)-0x24)//2),d,0x24)
def ncgr(d):
    bpp=struct.unpack_from('<I',d,0x1C)[0]; n=struct.unpack_from('<I',d,0x28)[0]; return 4 if bpp==3 else 8,d[0x30:0x30+n]
out=sys.argv[1]; res=[]; RG=eval(sys.argv[2])
for n in RG:
    p=G['narc_path'](n)
    if not os.path.exists(p): continue
    try: M=[raw(d) for d in mem(p)]
    except Exception: continue
    S=[i for i,d in enumerate(M) if d[:4]==b'RCSN']; C=[i for i,d in enumerate(M) if d[:4]==b'RGCN']; A=[i for i in range(len(M)) if (n,i) in P]
    if not S or not C or not A or len(M)>2000: 
        if A and n not in F and n not in G['ART']: res.append((n,len(M),'no maps',len(A)))
        continue
    cells=[]
    for s in S[:60]:
        try: w,h,m=nscr(M[s])
        except Exception: continue
        W,H=min(w//8,32),min(h//8,32 if h<256 else 24)
        need=max(e&1023 for e in m); rows={e>>12 for e in m if e&1023}
        best=None
        for c in C:
            b,t=ncgr(M[c]); cnt=len(t)//(32 if b==4 else 64)
            if cnt>need: 
                k=(abs(c-s),c); best=min(best,(k,c)) if best else (k,c)
        if not best: continue
        c=best[1]; b,t=ncgr(M[c])
        q=[(sum(1 for r in rows if r*16+15<len(P[n,a]) and any(P[n,a][r*16+1:r*16+16])),-abs(a-s),a) for a in A]
        a=max(q)[2]
        im=[]
        for pal in (P[n,a],L.get((n,a,None),P[n,a])):
            I=Image.new('RGB',(256,192)); px=I.load()
            for ty in range(min(H,24)):
                for tx in range(W):
                    if ty*(w//8)+tx>=len(m): continue
                    e=m[ty*(w//8)+tx]; T=e&1023; o=T*(32 if b==4 else 64)
                    if o+32>len(t): continue
                    for y in range(8):
                        yy=7-y if e&0x800 else y
                        for x in range(8):
                            xx=7-x if e&0x400 else x
                            if b==4: v=t[o+yy*4+xx//2]>>(xx&1)*4&15; v=(e>>12)*16+v if v else 0
                            else: v=t[o+yy*8+xx]
                            v=pal[v] if v<len(pal) else 0; px[tx*8+x,ty*8+y]=((v&31)<<3,(v>>5&31)<<3,(v>>10&31)<<3)
            im.append(I.resize((128,96)))
        cells.append((s,c,a,im))
    if cells:
        K=8; O=Image.new('RGB',(K*262,(len(cells)+K-1)//K*110+14),(80,0,80)); D=ImageDraw.Draw(O); D.text((2,1),'archive %d %s'%(n,'filled' if n in F else 'ART' if n in G['ART'] else 'NOT FILLED'),(255,255,0))
        for i,(s,c,a,im) in enumerate(cells):
            x,y=i%K*262,14+i//K*110; D.text((x,y),'s%d c%d p%d'%(s,c,a),(255,255,0)); O.paste(im[0],(x,y+11)); O.paste(im[1],(x+130,y+11))
        O.save(out+'/cat_%03d.png'%n); res.append((n,len(M),'maps %d'%len(cells),len(A),'filled' if n in F else 'ART' if n in G['ART'] else 'NOT'))
for r in res: print(*r)
