# px.py CAP ENG X Y ... : per layer, the cell, tile address and pixel value at a screen position (ENG main/sub; 4bpp/8bpp text layers)
import struct,sys
def at(b,eng,bg,x,y):
    r=0x70*eng; d=struct.unpack_from('<I',b,r)[0]; c=struct.unpack_from('<H',b,r+8+2*bg)[0]
    if not d>>(8+bg)&1: return None
    off=(0 if eng else (d>>27&7)*0x10000); ch=(0 if eng else (d>>24&7)*0x10000)+(c>>2&15)*0x4000; V=0x810E0 if eng else 0x10E0
    sx,sy=struct.unpack_from('<2H',b,r+0x10+4*bg); w=512 if c>>14&1 else 256; h=512 if c>>15&1 else 256; X=(x+sx)%w; Y=(y+sy)%h
    s=(X>>8)+((Y>>8)*(2 if w==512 else 1)); m=off+(c>>8&31)*0x800+s*0x800+2*(32*((Y&255)>>3)+((X&255)>>3))
    e=struct.unpack_from('<H',b,V+m)[0]; u,v=X&7,Y&7
    if e&0x400:u=7-u
    if e&0x800:v=7-v
    a=ch+(e&1023)*32+4*v+(u>>1); return bg,c&3,e,(0x06200000 if eng else 0x06000000)+a,u&1,b[V+a]>>4*(u&1)&15,(0x06200000 if eng else 0x06000000)+m
if __name__=='__main__':
    b=open('caps/%s.vram2'%sys.argv[1],'rb').read(); eng=int(sys.argv[2]=='sub')
    for k in range(3,len(sys.argv),2):
        x,y=int(sys.argv[k]),int(sys.argv[k+1]); print((x,y),[(q[0],q[1],hex(q[2]),hex(q[3]),q[4],q[5]) for q in (at(b,eng,g,x,y) for g in range(4)) if q])
