# leftview.py OUT NAME : leftover wrong pixels of one picture: Default / owner / ours / wrong, lower screen, 2x; bounding boxes and colour pairs
import re,sys,collections
OUT=sys.argv[1]; NAME=sys.argv[2]; sys.argv=['left4.py',NAME]
s=open('left4.py',encoding='utf-8').read().replace("exec(compile(s,'left','exec'))","")
exec(s)
s=s.replace("L=[(x,y) for y in range(384)","G.update(d=od,o=oa,a=am,w=wrong); L=[(x,y) for y in range(384)")
s="G={}\n"+s
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(compile(s,'left','exec'))
from PIL import Image
if not G: print('exact'); sys.exit()
t5=lambda p: tuple(v>>3 for v in p)
L=[(x,y) for y in range(384) for x in range(256) if G['w'].getpixel((x,y))]
print(len(L),'x',min(p[0] for p in L),max(p[0] for p in L),'y',min(p[1] for p in L),max(p[1] for p in L))
print(collections.Counter((t5(G['d'].getpixel(p)),t5(G['o'].getpixel(p)),t5(G['a'].getpixel(p))) for p in L).most_common(8))
o=Image.new("RGB",(2080,780),(80,0,80))
for i,k in enumerate("doaw"): o.paste(G[k].convert("RGB").resize((512,768),0),(520*i,8))
o.save(OUT)
