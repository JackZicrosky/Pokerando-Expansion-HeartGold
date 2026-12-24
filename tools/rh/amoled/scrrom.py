# scrrom.py SRC DST CMDHEX : a throwaway copy of the test ROM in which every common script (PC, nurse...) runs the given command bytes
import sys,struct
r=bytearray(open(sys.argv[1],'rb').read()); fnt,fat=struct.unpack_from('<I',r,0x40)[0],struct.unpack_from('<I',r,0x48)[0]
def ls(d):
    o,first,_=struct.unpack_from('<IHH',r,fnt+(d&0xFFF)*8); p=fnt+o; out={}; f=first
    while r[p]:
        n=r[p]; nm=r[p+1:p+1+(n&127)].decode('latin1'); p+=1+(n&127)
        if n&128: out[nm]=struct.unpack_from('<H',r,p)[0]; p+=2
        else: out[nm]=f; f+=1
    return out
d=ls(0xF000)
for x in ('a','0','1'): d=ls(d[x])
s,e=struct.unpack_from('<II',r,fat+8*d['2']); assert r[s:s+4]==b'NARC'
o=s+struct.unpack_from('<H',r,s+12)[0]; m0=struct.unpack_from('<II',r,o+12+8*3); o+=struct.unpack_from('<I',r,o+4)[0]; o+=struct.unpack_from('<I',r,o+4)[0]
b=o+8+m0[0]; k=b; H=[]
while struct.unpack_from('<H',r,k)[0]!=0xFD13: H.append(k); k+=4
body=k+2; w=lambda *a: struct.pack('<%dH'%len(a),*a)
c=w(96)+w(174,6,1,0,0)+w(175)+bytes.fromhex(sys.argv[3])+w(150)+w(174,6,1,1,0)+w(175)+w(97)+w(2)
assert body+len(c)<o+8+m0[1]
r[body:body+len(c)]=c
for k in H: struct.pack_into('<i',r,k,body-(k+4))
open(sys.argv[2],'wb').write(r); print(len(H),'entries')
