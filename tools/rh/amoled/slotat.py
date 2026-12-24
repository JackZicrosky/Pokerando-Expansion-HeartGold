# slotat.py NAME x0,y0,x1,y1 : palette sources of a region of an id capture (narc file entry: count, am colour)
import sys,json,collections; from PIL import Image
n=sys.argv[1]; j=json.load(open('caps/id_%s.json'%n)); p=Image.open('caps/id_%s.png'%n).convert('RGB').load(); a=Image.open('caps/am_%s.png'%n).convert('RGB').load(); d=Image.open('caps/def_%s.png'%n).convert('RGB').load()
for r in sys.argv[2:]:
    x0,y0,x1,y1=map(int,r.split(',')); C=collections.Counter()
    for y in range(y0,y1):
        for x in range(x0,x1):
            q=[v>>3 for v in p[x,y]]; q=q[0]|q[1]<<5|q[2]<<10; s=q>>8
            k=(j['narc'][s],j['file'][s]&0xFFF,j['ctx'][s],j['first'][s]+(q&255)) if s<j['count'] and 'first' in j else (j['narc'][s],j['file'][s]&0xFFF,j['ctx'][s],q&255) if s<j['count'] else ('?',hex(q),0,0)
            C[k+('.'.join(str(v>>3) for v in d[x,y]),'.'.join(str(v>>3) for v in a[x,y]))]+=1
    print(r,*['%s/%s@%s e%s %s>%s x%d;'%(k+(c,)) for k,c in C.most_common(9)])
