# left4.py's strict proof, the pictures in 5 processes; the output in the same order. parleft.py [NAME..]
import subprocess, sys, json, re, os
from concurrent.futures import ThreadPoolExecutor
src = open('proof3.py', encoding='utf-8').read()
names = sys.argv[1:] or sorted(json.load(open('matches.json')))
def one(n):
    r = subprocess.run([sys.executable, os.environ.get('TOOL', 'left4.py'), n], capture_output=True, text=True, creationflags=0x4000)   # (below normal priority)
    return n, r.returncode, r.stdout, r.stderr
ok = 0; bad = []
with ThreadPoolExecutor(5) as ex:
    for n, rc, o, e in ex.map(one, names):
        m = re.search(r'proven (\d+) of (\d+)', o)
        if rc or not m: print('FAILED', n, e[-300:]); bad.append(n); continue
        print(o.replace(m.group(0), '').strip()); ok += int(m.group(1))
        if m.group(1) == '0': bad.append(n)
print('proven %d of %d' % (ok, len(names))); print('not proven:', bad)
