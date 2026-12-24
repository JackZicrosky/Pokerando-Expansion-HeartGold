# scrpal.py NAME.. : palette rows a captured screen shows (id capture), split into background layers / sprites, with Default and AMOLED colours
import sys,json,collections; sys.path.insert(0,'../../tools/rh/amoled'); import dsrender as R; from PIL import Image
for n in sys.argv[1:]:
    j=json.load(open('caps/id_%s.json'%n)); I=Image.open('caps/id_%s.png'%n).convert('RGB')
    S=R.screens(open('caps/id_%s.vram2'%n,'rb').read(),I)[0]; p=I.load()
    P=[Image.open('caps/%s_%s.png'%(m,n)).convert('RGB').load() for m in('def','am')]
    C=collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); same=0
    for y in range(384):
        for x in range(256):
            q=[v>>3 for v in p[x,y]]; q=q[0]|q[1]<<5|q[2]<<10; s=q>>8
            if s>=j['count']: k=('?',0,0); e=q
            else: e=(j['first'][s] if 'first' in j else 0)+(q&255); k=(j['narc'][s],j['file'][s]&0xFFF,e>>4)
            try: kind=S[y//192][y%192][x]['kind']
            except Exception: kind='-'
            C[k+(kind,y//192)][e&15][tuple(tuple(v>>3 for v in Q[x,y]) for Q in P)]+=1
    print('==',n)
    for k,c in sorted(C.items(),key=lambda t:-sum(sum(v.values()) for v in t[1].values())):
        t=sum(sum(v.values()) for v in c.values())
        if t<30: continue
        print('  %s f%s r%s %s %s %d:'%(k[0],k[1],k[2],k[3],'top' if k[4]==0 else 'bot',t),' '.join('%d:%s>%s'%((e,)+tuple('.'.join(map(str,z)) for z in v.most_common(1)[0][0])) for e,v in sorted(c.items(),key=lambda z:-sum(z[1].values()))[:9]))
