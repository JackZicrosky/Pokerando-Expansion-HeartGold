# palfind.py CAP ROW : palette files (any archive) having the 16 colours of palette row ROW (0-63) of a Default capture
import struct,sys,glob,os
b=open('caps/%s.vram2'%sys.argv[1],'rb').read(); r=int(sys.argv[2]); q=[x&0x7fff for x in struct.unpack_from('<16H',b,0xE0+32*r)]; print(' '.join('%04x'%x for x in q))
nz=[i for i in range(1,16) if q[i]]
for p in glob.glob('../../base/root/a/*/*/*')+glob.glob('../../base/root/**/*.narc',recursive=True):
    d=open(p,'rb').read()
    if d[:4]!=b'NARC': continue
    try:
        n=struct.unpack_from('<H',d,0x18)[0]; g=d.find(b'GMIF')+8
        for i in range(n):
            a,e=struct.unpack_from('<2I',d,0x1c+8*i); x=d[g+a:g+e]
            if x[:4]!=b'RLCN': continue
            c=struct.unpack_from('<%dH'%((len(x)-0x28)//2),x,0x28)
            for s in range(0,len(c)-15,16):
                m=sum((c[s+k]&0x7fff)==q[k] for k in nz)
                if m>=max(3,len(nz)*0.75): print(p[13:],i,'row',s//16,m,len(nz))
    except Exception as ex: pass
