# rate.py : the game's update rate in every recording, AMOLED against Default (main loops run in the frames both have)
import json,glob,os
rows=[]; n=0; miss=0
for p in sorted(glob.glob('rec/am_*/index.json')):
    d=p.replace('am_','def_',1)
    if not os.path.exists(d): continue
    a=json.load(open(p)); b=json.load(open(d))
    if 'loops' not in a or 'loops' not in b: miss+=1; continue
    m=min(len(a['loops']),len(b['loops'])); x=sum(a['loops'][:m]); y=sum(b['loops'][:m]); n+=1
    if x<y-max(1,y*0.03): rows.append((x/y if y else 1,p[7:-11],m,y,x))
print(n,'recordings compared,',miss,'without a count,',len(rows),'slower in AMOLED')
for r in sorted(rows): print('%.2f %-28s frames %d Default %d AMOLED %d'%r)
