# src2.py ID DEF AM X0,Y0,X1,Y1 .. : per region: file/entry  Default colour > AMOLED colour, pixels (captures id_ID, def_DEF, am_AM of one screen)
import sys,json,collections; from PIL import Image
i,d,a=sys.argv[1:4]; j=json.load(open('caps/id_%s.json'%i)); P=[Image.open('caps/%s.png'%n).convert('RGB').load() for n in ('id_'+i,'def_'+d,'am_'+a)]
f=lambda c:'.'.join(str(v>>3) for v in c)
for r in sys.argv[4:]:
    x0,y0,x1,y1=map(int,r.split(',')); C=collections.Counter()
    for y in range(y0,y1):
        for x in range(x0,x1):
            q=[v>>3 for v in P[0][x,y]]; q=q[0]|q[1]<<5|q[2]<<10; s=q>>8
            k=(j['narc'][s],j['file'][s]&0xFFF,(j['first'][s] if 'first' in j else 0)+(q&255)) if s<j['count'] else ('?',hex(q),0)
            C['%s/%s e%s(r%d.%d)'%(k+(k[2]>>4,k[2]&15)),f(P[1][x,y]),f(P[2][x,y])]+=1
    print(r,*['%s %s>%s x%d;'%(k+(c,)) for k,c in C.most_common(14)])
