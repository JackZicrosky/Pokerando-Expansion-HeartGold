# writes tb33.sh: every pressable button of the battle's lower screens: base + frames 4..8 after the touch, in def (with VRAM), id, am
H=open('tb25.sh').read().split('W="goto')[0]
W='goto:554,331 steps:12'
P='$V6 '+W+' W1100 '
PM=P+'T215,170 W240 T190,40 W140 '
J={ 'pt':(P+'T215,170 W240',[(60,40),(190,130),(230,178)]),        # the party (64)
    'pm':(P+'T215,170 W240 T190,40 W140',[(128,90),(40,178),(140,178),(230,178)]),   # its menu (65)
    'iu':(P+'T40,170 W240 T60,50 W140 T50,20 W200',[(80,178),(240,178)]),   # an item (70)
    'su':(PM+'T40,178 W300',[(30,178),(75,178),(128,178),(170,178),(230,178),(60,60)]),        # summary (71)
    'cm':(PM+'T140,178 W300',[(60,50),(190,50),(60,100),(230,178),(40,178),(100,178)]),   # check moves (72)
    'mv':(P+'T128,90 W90',[(60,60),(190,60),(60,120),(190,120),(128,178)]),    # the moves (61)
    'bi':(P+'T40,170 W240 T60,50 W140',[(50,20),(20,178),(55,178),(240,178)]) }  # the item list (63)
out=[H,'N=0; j() { N=$((N+1)); while [ $(jobs -rp | wc -l) -ge 11 ]; do sleep 1; done; "$@"; }\n']
import os; k=0
for n,(pre,pts) in J.items():
    for b,(x,y) in enumerate(pts):
        for m in ('def','id','am'):
            t={'def':'z','id':'i','am':'z'}[m]; k+=1
            c=' '.join('W1 cap:%s%s%d%d'%(t,n,b,f) for f in range(4,10))
            out.append('j r %s %s%d %s cap:%s%s%d0 tdown:%d,%d W3 %s trel\n'%(m,n,b,pre.replace('T215','T215'),t,n,b,x,y,c))
out.append('wait\n'); open('tb33.sh','w',newline='\n').write('export CAPOUT=1\n'+''.join(out)); print(k,'captures')
