# loops.py PREFIX : main loops per frame and the longest gap between two (a screen's loading) in recordings rec/*PREFIX*
import json,glob,sys,re
for p in sorted(glob.glob(f'rec/*{sys.argv[1]}*/index.json')):
    l=''.join(str(min(x,9)) for x in (json.load(open(p)).get('loops') or []))[:60]; g=max((len(x) for x in re.findall('0+',l)),default=0); print('%-22s gap %2d  %s'%(p[4:-11],g+1,l))
