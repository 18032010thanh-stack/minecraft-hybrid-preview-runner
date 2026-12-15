import json,math
from src.ep17 import qa,N_FRAMES,evaluate_frame
from src.ep17_geometry import shapes
q=qa();count=0
for n in range(0,N_FRAMES,20):
    g=shapes(evaluate_frame(n));assert len(g)>200,(n,len(g))
    for p,c,z in g:
        assert len(p)>=3 and math.isfinite(z)
        assert all(-1e-6<=x<=1080+1e-6 and -1e-6<=y<=1920+1e-6 for x,y in p),(n,p)
        assert all(0<=x<=255 for x in c)
    count+=len(g)
q['geometry_samples']=len(range(0,N_FRAMES,20));q['polygons_checked']=count
print(json.dumps(q,indent=2))
