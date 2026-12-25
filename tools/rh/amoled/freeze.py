# freeze.py: copies every capture the page generators read into caps_src/ (test recordings overwrite caps/: the marker panel's page lost its edits so)
import os,shutil,sys,runpy,builtins
src={f:open(f,encoding='utf-8',newline='').read() for f in('safpages.py','presspages.py')}
for f,s in src.items(): open(f,'w',encoding='utf-8',newline='').write(s.replace("'caps_src/","'caps/"))
used=set(); miss=set(); ro=builtins.open
def lo(f,*a,**k):
    g=str(f).replace('\\','/')
    if g.startswith('caps/'): (used if os.path.exists(g) else miss).add(g)
    return ro(f,*a,**k)
try:
    shutil.copy('scr_b4saf.json','screens.json'); sys.path.insert(0,'.'); builtins.open=lo
    for f,a in(('safpages.py','go'),('presspages.py','write')): sys.argv=[f,a]; runpy.run_path(f,run_name='__main__')
finally:
    builtins.open=ro
    for f,s in src.items(): open(f,'w',encoding='utf-8',newline='').write(s)
os.makedirs('caps_src',exist_ok=True); n=0
for f in used: shutil.copy2(f,'caps_src/'+os.path.basename(f)); n+=os.path.getsize(f)
print('FROZEN',len(used),n>>20,'MB missing',len(miss),sorted(miss)[:5])
