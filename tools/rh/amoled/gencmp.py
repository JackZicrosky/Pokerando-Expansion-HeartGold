# gencmp.py OLD NEW : palettes whose AMOLED colours differ between two generator versions
import sys,io,contextlib,collections
def run(p):
    s=open(p,encoding='utf-8').read(); assert "open(OUT, 'wb').write(" in s
    i=s.index("open(OUT, 'wb').write("); j=s.index('\n',i); s=s[:i]+'globals().update(L_=loaded,P_=pals); return'+s[j:]
    G={'__name__':'x','__file__':'tools/rh/gen_rh_amoled.py'}; exec(compile(s,p,'exec'),G)
    o=io.StringIO()
    with contextlib.redirect_stdout(o): G['main']()
    return G['L_'],G['P_']
a,_=run(sys.argv[1]); b,_=run(sys.argv[2]); d=collections.defaultdict(list)
for k in sorted(set(a)|set(b),key=str):
    x,y=a.get(k),b.get(k)
    if x!=y: d[k[0]].append((k[1],k[2],sum(p!=q for p,q in zip(x,y)) if x and y else 'new' if y else 'gone'))
for n in sorted(d): print(n,len(d[n]),d[n][:6])
