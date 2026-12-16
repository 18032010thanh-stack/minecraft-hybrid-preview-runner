import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from render import Production,SHOTS
for shot,start,end,_,_ in SHOTS:
 p=Production(shot)
 for i in [start,(start+end)//2,end]:p.update(i)
 print('BUILD_OK',shot,flush=True)
