# rowchk.py HOURS : palette rows the game has the same twice (a row per kind / pocket / button) that AMOLED colours differently: one
# was set for a picture, its twins were forgotten (the battle bag's other lists had cream edges, 2026-12-25)
import sys,glob,os,time,struct,collections
h=float(sys.argv[1]); C=collections.defaultdict(list); n=0
for f in glob.glob('caps/am_*.vram2'):
    g=f.replace('am_','def_',1)
    if time.time()-os.path.getmtime(f)>h*3600 or not os.path.exists(g): continue
    a,d=[open(x,'rb').read(0x8e0) for x in(f,g)]; n+=1
    if len(a)<0x8e0 or len(d)<0x8e0: continue
    A,D=struct.unpack_from('<1024H',a,0xe0),struct.unpack_from('<1024H',d,0xe0)
    for bank in range(4):
        R=[(tuple(c&0x7fff for c in D[256*bank+16*r+1:256*bank+16*r+16]),tuple(c&0x7fff for c in A[256*bank+16*r+1:256*bank+16*r+16])) for r in range(16)]
        for i in range(16):
            for j in range(i+1,16):
                if len(set(R[i][0]))<6: continue
                same=sum(x==y for x,y in zip(R[i][0],R[j][0])); lum=lambda c:(c&31)+(c>>5&31)+(c>>10)
                bad=[k+1 for k in range(15) if R[i][0][k]==R[j][0][k] and abs(lum(R[i][1][k])-lum(R[j][1][k]))>=24]
                if same>=12 and bad: C[(bank,i,j,tuple(bad))].append(os.path.basename(f)[3:-6])
print(n,'pairs')
for k,v in sorted(C.items(),key=lambda t:-len(t[1])): print(('main BG','main OBJ','sub BG','sub OBJ')[k[0]],'rows',k[1],k[2],'entries',list(k[3]),len(v),v[:5])
