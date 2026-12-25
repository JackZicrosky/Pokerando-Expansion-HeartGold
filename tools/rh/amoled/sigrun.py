# sigrun.py LOG.. : cap.py `sigs:` output as runs of fingerprint(page)/page shown
import json,re,sys
J=json.load(open('screens.json')); N={}
for k,p in J.items():
    for s in [p['sig']]+p.get('states',[]): N['%08x'%s]=k[:8]
for f in sys.argv[1:]:
    print(f)
    for l in open(f,encoding='utf-8',errors='replace'):
        m=re.search('sigs ((?:[0-9a-f/]+ ?)+)$',l)
        if m:
            o=[]
            for t in m.group(1).split():
                a,b=t.split('/'); t=a+'('+N.get(a,'-')+')/'+N.get(b,b)
                if o and o[-1][0]==t: o[-1][1]+=1
                else: o.append([t,1])
            print('  '+' | '.join('%s x%d'%tuple(x) for x in o))
