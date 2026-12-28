# srgen.py : the results list's own data (dexres.json, for dexres.py) from the captures sq_* (srs3.sh)
import collections; from srq import *; import sigpy
O={}; c5=lambda r,g,b:r|g<<5|b<<10
J=json.load(open('screens.json'))['28_pokedex_list.png']; have={(a,n) for a,n,f,t in J['vpatch']}
print('28 vpatch ranges',collections.Counter(hex(e[0]>>20) for e in J['vpatch']))
for tag,n in(('form','r'),('info','p')):
    b,P,D,b2,P2,A2=load(n)[:6]; bi=load(n)[6]; vp={}; ip={25:22197,2:32767}
    # the QUIT button's label (its tiles are others than on the list): white, as SEARCH / CRY / DETAILS
    for y in range(352,379):
        for x in range(196,252):
            p=P[1][y-192][x]
            if p and p['kind']=='bg' and p['idx']==3 and (p['vram'],p['half']) not in have: vp[p['vram'],p['half']]=[p['vram'],p['half'],3,4]
    if tag=='form':
        sb,sP,sD,sb2,sP2,sA=load('s')[:6]
        ip.update({548:0,547:c5(23,23,23),555:c5(9,9,9),556:c5(1,1,1),557:0,558:c5(1,1,1),559:c5(3,3,3),552:c5(7,7,7),554:c5(4,4,4),514:c5(7,7,7)})
        cnt=collections.defaultdict(collections.Counter)
        for y in range(192):
            for x in range(256):
                p=P[0][y][x]
                if p is None or p['layer']!=2: continue
                k=(p['vram'],p['half'])
                if p['idx']==546: vp[k]=[*k,2,4]
                if y<152 and p['idx'] in(555,558): cnt[k][p['idx'],tuple(map(int,sA[y+192,x]))]+=1
        for k,v in cnt.items():
            (i,c),_=v.most_common(1)[0]
            if i==555 and c==(23,23,23): vp[k]=[*k,11,3]
            if i==558 and c==(7,7,7): vp[k]=[*k,14,8]
            if len(v)>1: print('two colours',hex(k[0]),dict(v))
    F=sigpy.fuzzy(bi,'vram2'); O[tag]={'sig':json.load(open(f'caps/id_sq_{n}.json'))['sig'],'fuzzy':[F[0]]+F[1],'ipatch':ip,'vpatch':list(vp.values()),'states':[],'fuzzy_more':[]}
    if tag=='info':
        for m in('p2','p3'):
            F=sigpy.fuzzy(load(m)[6],'vram2'); O[tag]['states'].append(json.load(open(f'caps/id_sq_{m}.json'))['sig']); O[tag]['fuzzy_more'].append([F[0]]+F[1])
    print(tag,len(vp),len(ip))
json.dump(O,open('dexres.json','w'))
# the list's tile patches that only show in its red INFO / START tab (left, not there in the results): dropped
seen=collections.defaultdict(set)
for n in('li','q','r','p','p2','p3','b'):
    P=load(n)[1]
    for y in range(192):
        for x in range(256):
            p=P[1][y][x]
            if p and p['kind']=='bg': seen[p['vram']>>5].add(n if n not in('li','q') else ('tab' if x<24 else 'list'))
drop=sorted(t for t,v in seen.items() if v=={'tab'}); O=json.load(open('dexres.json')); O['drop']=drop; json.dump(O,open('dexres.json','w'))
print('tab tiles',len(drop),'patches',sum(e[0]>>5 in set(drop) for e in J['vpatch']),'of',len(J['vpatch']),'words',len({e[0]>>1 for e in J['vpatch'] if e[0]>>5 in set(drop)}))
