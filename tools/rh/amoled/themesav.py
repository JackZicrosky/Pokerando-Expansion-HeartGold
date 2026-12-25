# themesav.py IN OUT THEME : a test save with the UI theme byte set (0 Default, 1 Randomizer, 2 AMOLED) in both slots, checksums redone
import sys,struct
def crc(d):
    c=0xFFFF
    for x in d:
        c^=x<<8
        for _ in range(8): c=((c<<1)^0x1021 if c&0x8000 else c<<1)&0xFFFF
    return c
s=bytearray(open(sys.argv[1],'rb').read()); K=struct.pack('<I',0x52480001); n=0
for b in (0,0x40000):
    f=b+0x10080; size=struct.unpack_from('<I',s,f+4)[0]; assert size==0x10090 and s[f+8:f+12]==struct.pack('<I',0x20060623)
    old=struct.unpack_from('<H',s,f+14)[0]
    L=[l for l in (size-16,size-2,size-4,size) if crc(s[b:b+l])==old]; print(hex(b),'crc',hex(old),'length',[hex(l) for l in L]); assert L
    i=s.find(K,b,f); assert i>=0; s[i+213]=int(sys.argv[3]); n+=1
    struct.pack_into('<H',s,f+14,crc(s[b:b+L[0]]))
open(sys.argv[2],'wb').write(s); print('slots',n)
